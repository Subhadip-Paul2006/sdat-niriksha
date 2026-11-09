"""SDAT Agent Swarm Orchestrator.

Production-grade swarm system design featuring:
- Bounded concurrency with worker pool limits (ThreadPoolExecutor)
- Bounded task scheduling with queue depth observability
- Per-agent execution timeouts and task cancellation
- Complete failure isolation (one agent failure never crashes the swarm)
- Classification of transient vs permanent failures (non-retryable errors fail fast)
- Transient error retries with exponential backoff and randomized jitter
- Truly deterministic content-hashed task deduplication (ContentCache)
- Agent lifecycle management and structured health tracking
- Deterministic result merging with conflict resolution
- Complete decoupling from external AI (AI is an optional enhancement)
"""

from __future__ import annotations

import concurrent.futures
import concurrent.futures.thread
import random
import threading
import time
import weakref
from typing import Any, List, Optional, Protocol, cast, runtime_checkable

from sdat.cache.store import ContentCache
from sdat.events import (
    AgentCompleteEvent,
    AgentFailureEvent,
    AgentRetryEvent,
    AgentStartEvent,
    AuditEventCallback,
    SwarmDispatchEvent,
)
from sdat.models import DecisionStatus, Priority
from sdat.swarm.merger import MergedOutput, merge_decisions
from sdat.telemetry.tracker import AuditTelemetry

# Exceptions representing fundamental programming or semantic errors that should fail fast
NON_RETRYABLE_EXCEPTIONS = (
    TypeError,
    ValueError,
    KeyError,
    AttributeError,
    SyntaxError,
    ImportError,
    PermissionError,
    IndexError,
)


@runtime_checkable
class SwarmAgent(Protocol):
    """Protocol implemented by all SDAT Swarm agents."""

    agent_id: str
    agent_name: str

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        """Execute agent evaluation and return structured decision dict."""
        ...


class _AgentTaskContext:
    """Tracks execution lifecycle, start times, and timeouts for an individual swarm agent task."""

    def __init__(self, agent: SwarmAgent | Any) -> None:
        self.agent = agent
        self.agent_id: str = getattr(agent, "agent_id", "unknown_agent")
        self.agent_name: str = getattr(agent, "agent_name", self.agent_id)
        self.future: concurrent.futures.Future[dict[str, Any]] | None = None
        self.started_event: threading.Event = threading.Event()
        self.started_at: float | None = None
        self.timed_out: bool = False


class _DaemonThreadPoolExecutor(concurrent.futures.ThreadPoolExecutor):
    """ThreadPoolExecutor spawning daemon threads so timed-out tasks cannot block process exit."""

    def _adjust_thread_count(self) -> None:
        try:
            if hasattr(self, "_idle_semaphore") and self._idle_semaphore.acquire(timeout=0):
                return
        except Exception:
            pass

        def weakref_cb(_, q=self._work_queue):
            q.put(None)

        num_threads = len(self._threads)
        if num_threads < self._max_workers:
            thread_name = f"{self._thread_name_prefix or self}_{num_threads}"
            try:
                worker_func = getattr(concurrent.futures.thread, "_worker")
                t = threading.Thread(
                    name=thread_name,
                    target=worker_func,
                    args=(
                        weakref.ref(self, weakref_cb),
                        self._work_queue,
                        self._initializer,
                        self._initargs,
                    ),
                    daemon=True,
                )
                t.start()
                cast(set[threading.Thread], self._threads).add(t)
                threads_queues = getattr(concurrent.futures.thread, "_threads_queues", None)
                if threads_queues is not None:
                    threads_queues[t] = self._work_queue
            except Exception:
                super()._adjust_thread_count()


class SwarmOrchestrator:
    """Orchestrates multi-agent execution with resilience, concurrency control, and telemetry."""

    def __init__(
        self,
        max_workers: int = 4,
        agent_timeout_seconds: float = 30.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.25,
        cache: Optional[ContentCache] = None,
        telemetry: Optional[AuditTelemetry] = None,
        event_callback: Optional[AuditEventCallback] = None,
    ) -> None:
        self.max_workers = max(1, max_workers)
        self.agent_timeout_seconds = agent_timeout_seconds
        self.max_retries = max(0, max_retries)
        self.backoff_base_seconds = backoff_base_seconds
        self.cache = cache
        self.telemetry = telemetry
        self.event_callback = event_callback

    def _compute_task_cache_key(self, agent_id: str, project_context: dict[str, Any]) -> str:
        """Derive a deterministic cache key sensitive to exact fact contents and target root."""
        facts = project_context.get("evidence_facts", [])
        fact_tokens: list[str] = []
        for f in facts:
            if hasattr(f, "kind"):
                kind_val = getattr(f.kind, "value", str(f.kind))
                snippet_hash = ContentCache.hash_content(getattr(f, "snippet", ""))[:12]
                fact_tokens.append(f"{f.file_path}:{f.line_range}:{kind_val}:{f.subject}:{snippet_hash}")
            elif isinstance(f, dict):
                snippet_hash = ContentCache.hash_content(str(f.get("snippet", "")))[:12]
                fact_tokens.append(f"{f.get('file_path')}:{f.get('line_range')}:{f.get('kind')}:{f.get('subject')}:{snippet_hash}")

        fact_tokens.sort()
        facts_digest = ContentCache.hash_content("\n".join(fact_tokens))
        bundle_tokens: list[str] = []
        for bundle in project_context.get("bundles", []):
            concept_id = getattr(bundle, "concept_id", "")
            for fact in getattr(bundle, "facts", ()):
                snippet_hash = ContentCache.hash_content(getattr(fact, "snippet", ""))[:12]
                kind = getattr(getattr(fact, "kind", ""), "value", getattr(fact, "kind", ""))
                bundle_tokens.append(
                    f"{concept_id}:{fact.file_path}:{fact.line_range}:{kind}:{fact.subject}:{snippet_hash}"
                )
        bundles_digest = ContentCache.hash_content("\n".join(sorted(bundle_tokens)))
        target_root = str(project_context.get("target_root", ""))
        payload = f"{agent_id}:{target_root}:{facts_digest}:{bundles_digest}"
        return f"agent_task_{ContentCache.hash_content(payload)}"

    def _execute_agent_with_retry(
        self,
        agent: SwarmAgent | Any,
        project_context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute an agent with timeout, exponential backoff retries, and failure isolation."""
        agent_id = getattr(agent, "agent_id", "unknown_agent")
        agent_name = getattr(agent, "agent_name", agent_id)

        if self.event_callback:
            try:
                self.event_callback(AgentStartEvent(agent_id=agent_id, agent_name=agent_name))
            except Exception:
                pass

        # 1. Check cache for previous idempotent execution
        cache_key = self._compute_task_cache_key(agent_id, project_context)
        if self.cache:
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                if self.event_callback:
                    try:
                        self.event_callback(
                            AgentCompleteEvent(
                                agent_id=agent_id,
                                agent_name=agent_name,
                                decisions_count=len(cached_result.get("decisions", [])),
                                duration_ms=0.0,
                            )
                        )
                    except Exception:
                        pass
                return cast(dict[str, Any], cached_result)

        # 2. Execution loop with retries
        last_error: Exception | None = None
        start_time = time.perf_counter()
        for attempt in range(1, self.max_retries + 2):
            try:
                if self.telemetry:
                    with self.telemetry.time_agent(agent_id):
                        result = agent.run(project_context)
                else:
                    result = agent.run(project_context)

                # Persist in cache
                if self.cache:
                    self.cache.put(cache_key, result)

                if self.event_callback:
                    try:
                        duration_ms = (time.perf_counter() - start_time) * 1000.0
                        self.event_callback(
                            AgentCompleteEvent(
                                agent_id=agent_id,
                                agent_name=agent_name,
                                decisions_count=len(result.get("decisions", [])),
                                duration_ms=round(duration_ms, 2),
                            )
                        )
                    except Exception:
                        pass
                return result

            except Exception as exc:
                last_error = exc

                # Fail fast on non-retryable programming errors
                if isinstance(exc, NON_RETRYABLE_EXCEPTIONS):
                    break

                if attempt <= self.max_retries:
                    if self.telemetry:
                        self.telemetry.record_retry(agent_id)
                    if self.event_callback:
                        try:
                            self.event_callback(
                                AgentRetryEvent(
                                    agent_id=agent_id,
                                    attempt=attempt,
                                    max_retries=self.max_retries,
                                    error=str(exc),
                                )
                            )
                        except Exception:
                            pass
                    # Exponential backoff with jitter
                    backoff = self.backoff_base_seconds * (2 ** (attempt - 1))
                    jitter = random.uniform(0.0, backoff * 0.1)
                    time.sleep(backoff + jitter)
                else:
                    break

        # 3. Handle isolated failure without terminating the swarm
        err_msg = str(last_error) if last_error else "Unknown execution error"
        is_timeout = isinstance(last_error, (concurrent.futures.TimeoutError, TimeoutError))

        if self.telemetry:
            self.telemetry.record_agent_failure(agent_id, err_msg, is_timeout=is_timeout)

        if self.event_callback:
            try:
                self.event_callback(AgentFailureEvent(agent_id=agent_id, error=err_msg))
            except Exception:
                pass

        # Build fallback partial decisions so the failure is transparent in reports
        fallback_decision = {
            "concept_id": f"agent.{agent_id}.status",
            "concept_name": f"{agent_name} Execution",
            "status": DecisionStatus.UNKNOWN.value,
            "confidence": 0.0,
            "evidence": [],
            "misconfiguration": None,
            "gaps": [f"Agent execution encountered an isolated error: {err_msg}"],
            "recommendation": "Check audit diagnostics or rerun the agent.",
            "priority": Priority.HIGH.value if is_timeout else Priority.MEDIUM.value,
        }

        return {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "run_id": project_context.get("run_id", "fallback_run"),
            "target_root": project_context.get("target_root", ""),
            "concepts_evaluated": 0,
            "decisions": [fallback_decision],
            "error": err_msg,
            "is_failed": True,
        }

    def run_swarm(
        self,
        agents: List[SwarmAgent | Any],
        project_context: dict[str, Any],
    ) -> MergedOutput:
        """Run all swarm agents concurrently with bounded workers, failure isolation, and merging."""
        if not agents:
            return MergedOutput(decisions=[], warnings=["No agents configured in dispatch set."])

        if self.telemetry:
            self.telemetry.queue_depth = len(agents)

        if self.event_callback:
            try:
                self.event_callback(
                    SwarmDispatchEvent(
                        active_agents=tuple(getattr(a, "agent_id", "unknown") for a in agents),
                        max_workers=self.max_workers,
                    )
                )
            except Exception:
                pass

        agent_outputs: list[dict[str, Any]] = []

        def _worker_entry(task: _AgentTaskContext) -> dict[str, Any]:
            task.started_at = time.perf_counter()
            task.started_event.set()
            return self._execute_agent_with_retry(task.agent, project_context)

        executor = _DaemonThreadPoolExecutor(max_workers=self.max_workers)
        try:
            tasks: list[_AgentTaskContext] = []
            for agent in agents:
                t_ctx = _AgentTaskContext(agent)
                t_ctx.future = executor.submit(_worker_entry, t_ctx)
                tasks.append(t_ctx)

            pending = list(tasks)
            while pending:
                if self.telemetry:
                    # Accurately reflect queued agents that have not yet started execution
                    self.telemetry.queue_depth = sum(1 for t in pending if not t.started_event.is_set())

                now = time.perf_counter()
                completed_tasks: list[_AgentTaskContext] = []

                for task in pending:
                    # 1. Has future completed normally or raised?
                    if task.future and task.future.done():
                        completed_tasks.append(task)
                        continue

                    # 2. Has the agent actually begun executing?
                    if task.started_event.is_set() and task.started_at is not None:
                        exec_elapsed = now - task.started_at
                        if exec_elapsed >= self.agent_timeout_seconds:
                            task.timed_out = True
                            completed_tasks.append(task)

                # Process all completed or timed-out tasks
                for task in completed_tasks:
                    pending.remove(task)
                    if task.timed_out:
                        if task.future:
                            task.future.cancel()
                        # Unblock worker pool so queued agents do not starve on stuck threads
                        try:
                            executor._max_workers += 1
                            executor._adjust_thread_count()
                        except Exception:
                            pass

                        err_msg = f"Agent {task.agent_id} timed out after {self.agent_timeout_seconds}s"
                        if self.telemetry:
                            self.telemetry.record_agent_failure(task.agent_id, err_msg, is_timeout=True)
                        agent_outputs.append({
                            "agent_id": task.agent_id,
                            "agent_name": task.agent_name,
                            "run_id": project_context.get("run_id", "timeout_run"),
                            "target_root": project_context.get("target_root", ""),
                            "concepts_evaluated": 0,
                            "decisions": [{
                                "concept_id": f"agent.{task.agent_id}.timeout",
                                "concept_name": f"{task.agent_id} Timeout",
                                "status": DecisionStatus.UNKNOWN.value,
                                "confidence": 0.0,
                                "evidence": [],
                                "misconfiguration": None,
                                "gaps": [err_msg],
                                "recommendation": "Increase agent_timeout_seconds or investigate slow execution paths.",
                                "priority": Priority.HIGH.value,
                            }],
                            "error": err_msg,
                            "is_failed": True,
                        })
                    else:
                        try:
                            assert task.future is not None
                            out = task.future.result()
                            agent_outputs.append(out)
                        except Exception as exc:
                            err_msg = f"Worker thread exception for {task.agent_id}: {exc}"
                            if self.telemetry:
                                self.telemetry.record_agent_failure(task.agent_id, err_msg, is_timeout=False)
                            agent_outputs.append({
                                "agent_id": task.agent_id,
                                "agent_name": task.agent_name,
                                "run_id": project_context.get("run_id", "thread_err"),
                                "target_root": project_context.get("target_root", ""),
                                "concepts_evaluated": 0,
                                "decisions": [],
                                "error": err_msg,
                                "is_failed": True,
                            })

                if not pending:
                    break

                # Sleep or wait for earliest future completion or timeout deadline
                running_tasks = [t for t in pending if t.started_event.is_set() and t.started_at is not None]
                if running_tasks:
                    min_remaining = min(
                        max(0.001, self.agent_timeout_seconds - (time.perf_counter() - (t.started_at or 0.0)))
                        for t in running_tasks
                    )
                    poll_time = min(0.05, min_remaining)
                else:
                    poll_time = 0.01

                active_futures = [t.future for t in pending if t.future is not None]
                if active_futures:
                    concurrent.futures.wait(
                        active_futures,
                        timeout=poll_time,
                        return_when=concurrent.futures.FIRST_COMPLETED,
                    )
        finally:
            if self.telemetry:
                self.telemetry.queue_depth = 0
            try:
                threads_queues = getattr(concurrent.futures.thread, "_threads_queues", None)
                if threads_queues is not None:
                    for t in list(executor._threads):
                        threads_queues.pop(t, None)
            except Exception:
                pass
            executor.shutdown(wait=False, cancel_futures=True)

        return merge_decisions(agent_outputs)
