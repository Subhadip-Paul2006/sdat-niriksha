# System Design Concept Taxonomy & Domain Classification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish the comprehensive taxonomy, domain breakdown, execution states, and agent bindings for all system-design concepts in SDAT. |
| **Single Responsibility** | Define the canonical hierarchy of Foundation (F-tier) and Domain (D-tier) concepts, cataloging their statuses, categories, and owning agents. |
| **Intended Consumers** | System architects, knowledge pack engineers, specialist agent authors, and autonomous audit coordinators. |
| **Scope** | `concepts/**/*.md`, `concepts/INDEX.yaml`, `sdat/knowledge/registry.py`, and agent concept assignments. |
| **Source References** | `docs/concept-coverage.md`, `concepts/INDEX.yaml`, `sdat/knowledge/registry.py`, `AI_INSTRUCTIONS.md` Rule 31, `AGENTS.md` (§1, §9). |
| **Related Documents** | [`.sdat/instructions/concept-authoring.md`](../instructions/concept-authoring.md), [`.sdat/context/evidence-model.md`](evidence-model.md), [`.sdat/agents/README.md`](../agents/README.md). |

---

## 1. Two-Tier Taxonomy Architecture

SDAT structures system-design concepts into a hierarchical **Two-Tier Taxonomy**:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        SDAT CONCEPT TAXONOMY                           │
│                                                                        │
│ TIER 1: FOUNDATION CONCEPTS (Bedrock / Universal System Design)        │
│ Evaluated by Foundation Agents (F-01 through F-20, F-99)                │
│ Concepts: Caching, Retries, Circuit Breaker, Rate Limiting, Logging,   │
│           Secrets, Auth, Observability, Concurrency, Health Checks     │
├────────────────────────────────────────────────────────────────────────┤
│ TIER 2: DOMAIN CONCEPTS (Workload-Specific Architectural Patterns)     │
│ Activated dynamically based on ProjectProfile classification           │
│ Evaluated by Domain Agents (D-01 through D-24)                         │
│ Domains: Backend Web, Frontend UI, Distributed Systems, Databases,    │
│          DevOps/CI-CD, Streaming/Dataflow, Machine Learning, Web3     │
└────────────────────────────────────────────────────────────────────────┘
```

- **Foundation Tier (Always-On):** Bedrock architectural safeguards that apply universally regardless of whether a system is a backend REST service, event-driven worker, CLI utility, or data pipeline.
- **Domain Tier (Classification-Driven):** Highly specialized concepts activated only when the target repository matches specific workload domains (e.g., GraphQL schema stitching is evaluated only if GraphQL is detected).

---

## 2. Concept Execution Status Classification

Every concept in the SDAT catalog is tracked under an authoritative execution status (`docs/concept-coverage.md`):

| Status | Total Count | Definition & Integrity Guarantee |
| :--- | :---: | :--- |
| **`COMPLETE — VERIFIED`** | 11 | Fully implemented with multi-language scanner rules, evaluator dispatch, and dedicated regression test assertions. |
| **`IMPLEMENTED — VERIFICATION REQUIRED`** | 83 | Executable AST/signal rules and agent dispatch exist, but broader end-to-end integration test coverage is required. |
| **`PARTIAL`** | 18 | Detection logic exists for basic presence (e.g. library imports), but misconfiguration or deep behavioral analysis is pending. |
| **`REGISTERED BUT NOT EXECUTED`** | 22 | Registered in `sdat.knowledge.registry` for forward taxonomy compatibility, but lacks an active agent evaluator or rule dispatch path. |
| **`REQUIRES EXTERNAL EVIDENCE`** | 9 | System design invariant requires live production telemetry, metrics, or execution profiles; static AST evidence is fundamentally insufficient. |
| **`SPECIFICATION ONLY`** | 12 | High-level system design specification and smell catalog exist in `concepts/`, but no automated code scanner rule has been implemented yet. |

---

## 3. Tier 1: Foundation Concept Catalog & Owning Agents

Foundation concepts form the bedrock of system design auditability:

| Agent ID | Agent Name | Canonical Concept ID | Legacy Concept ID | Primary Safeguard Audited |
| :--- | :--- | :--- | :--- | :--- |
| **F-01** | `caching_agent` | `core.caching` | `foundation.caching` | TTL configuration, eviction policy, cache stampede defense, invalidation strategy. |
| **F-02** | `retries_agent` | `core.retries` | `foundation.retries` | Exponential backoff, jitter, maximum retry count capping, idempotent retries. |
| **F-03** | `circuit_breaker_agent` | `core.circuit-breaker` | `foundation.circuit-breaker` | Failure threshold, recovery timeout, fallback execution wrapper. |
| **F-04** | `rate_limiting_agent` | `core.rate-limiting` | `foundation.rate-limiting` | Token bucket, sliding window, 429 status handling, distributed limiter store. |
| **F-05** | `bulkhead_agent` | `core.bulkhead` | `foundation.bulkhead` | Thread pool isolation, connection pool segmentation, resource quotas. |
| **F-06** | `timeout_agent` | `core.timeouts` | `foundation.timeouts` | Explicit read/write/connect timeouts on all network calls. |
| **F-07** | `load_balancing_agent` | `core.load-balancing` | `foundation.load-balancing` | Round-robin, least-connections, health-aware upstream routing. |
| **F-08** | `health_check_agent` | `core.health-checks` | `foundation.health-checks` | Liveness and readiness endpoints, deep dependency pinging. |
| **F-09** | `logging_agent` | `core.structured-logging` | `foundation.logging` | Structured JSON logs, context propagation, log level hygiene. |
| **F-10** | `secrets_agent` | `core.secrets-management` | `foundation.config` | Zero hardcoded API keys, environment variable loading, vault integration. |
| **F-11** | `auth_agent` | `core.authentication` | `foundation.auth` | Secure token verification, password hashing, OAuth2 / JWT expiry. |
| **F-12** | `tracing_agent` | `core.distributed-tracing` | `foundation.tracing` | OpenTelemetry span propagation, trace ID correlation across services. |
| **F-13** | `metrics_agent` | `core.metrics` | `foundation.metrics` | Prometheus/StatsD instrumentation, latency histogram tracking. |
| **F-14** | `concurrency_agent` | `core.concurrency` | `foundation.concurrency` | Thread safety, lock contention, race condition avoidance, deadlocks. |
| **F-15** | `idempotency_agent` | `core.idempotency` | `foundation.idempotency` | Idempotency keys, deduplication tables, safe retry semantics. |
| **F-16** | `backpressure_agent` | `core.backpressure` | `foundation.backpressure` | Reactive streams, queue capacity limits, drop/buffer strategies. |
| **F-17** | `graceful_shutdown_agent`| `core.graceful-shutdown` | `foundation.graceful-shutdown`| SIGTERM handling, connection draining, in-flight task completion. |
| **F-18** | `data_validation_agent` | `core.data-validation` | `foundation.validation` | Request boundary schema validation (Pydantic, Zod, Marshmallow). |
| **F-19** | `error_handling_agent` | `core.error-handling` | `foundation.errors` | Centralized exception middleware, sanitized error payloads (no stack traces). |
| **F-20** | `dead_letter_queue_agent`| `core.dead-letter-queue` | `foundation.dlq` | Poison message isolation, retry queues, max delivery attempts. |
| **F-99** | `general_auditor_agent` | `core.general-architecture` | `foundation.general` | Fallback evaluator for unassigned or cross-cutting foundation concepts. |

---

## 4. Tier 2: Domain Concept Domains & Owning Agents

Domain concepts evaluate architectural disciplines specific to specialized technical workloads:

| Domain | Owning Agent | Key Architectural Concepts Audited |
| :--- | :--- | :--- |
| **Backend Web & APIs** | `D-01 API Design Agent` | REST endpoint design, route versioning, request pagination, async task offloading. |
| **Frontend UI Architecture** | `D-21 DevOps / Frontend` | Component modularity, state management, bundle splitting, DOM rendering strategy. |
| **Databases & Storage** | `D-03 Database Agent` | Connection pooling, query indexing, migration management, transaction isolation levels. |
| **Distributed Systems** | `D-04 Distributed Agent` | Consensus protocols, leader election, distributed locking, event sourcing. |
| **Message Streaming** | `D-05 Streaming Agent` | Kafka/RabbitMQ consumer groups, partition key design, at-least-once delivery. |
| **DevOps & Infrastructure** | `D-21 DevOps Agent` | CI/CD pipeline definitions, Dockerfile multi-stage builds, infrastructure-as-code. |
| **Machine Learning & AI** | `D-18 ML Agent` | Model serving latency, feature store consistency, training pipeline reproducibility. |
| **Web3 & Blockchain** | `D-22 Web3 Agent` | Smart contract reentrancy defenses, gas optimization, oracle integrity. |

---

## 5. Concept Alias Resolution (`sdat/knowledge/registry.py`)

To preserve backward compatibility during the v0.4.0 taxonomy migration while supporting modern domain prefixes, SDAT provides bi-directional alias resolution:

```python
# Bidirectional canonical alias resolution
CANONICAL_ALIASES = {
    "foundation.caching": "core.caching",
    "foundation.retries": "core.retries",
    "foundation.circuit-breaker": "core.circuit-breaker",
    "foundation.rate-limiting": "core.rate-limiting",
    "foundation.logging": "core.structured-logging",
    "foundation.config": "core.secrets-management",
    "foundation.auth": "core.authentication",
}
```

The registry validates that:
- Every legacy ID maps unambiguously to a canonical ID.
- Every registered concept has an owning agent declared in `sdat/swarm/registry.py`.
- No orphan or unresolvable concept IDs exist in the active catalog.
