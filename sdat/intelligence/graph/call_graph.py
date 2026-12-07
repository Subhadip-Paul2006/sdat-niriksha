"""Project-wide call graph representation for SDAT Project Intelligence.

Represents inter-procedural function, method, and class invocation relationships.

Invariants:
1. Re-entrancy & Recursion: cycle detection prevents infinite recursion on recursive calls.
2. Verified Provenance: distinguishes verified internal calls from unresolved and external calls.
3. Path Tracing: bounded forward and backward call path traversal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence

from ..models import CallEdge, SymbolDefinition
from ..resolution.call_resolver import CallResolutionStatus, CallResolver, ResolvedCall


@dataclass(frozen=True, slots=True)
class CallNode:
    """A node in the call graph representing a function, method, or callable entrypoint."""

    identifier: str                     # Fully qualified symbol name (or external target FQN)
    symbol: SymbolDefinition | None     # Associated SymbolDefinition if internal, None if external
    file_path: Path | None
    is_external: bool = False


@dataclass(frozen=True, slots=True)
class CallGraphEdge:
    """A directed edge in the call graph from caller to callee."""

    caller: CallNode
    callee: CallNode
    status: CallResolutionStatus
    call_sites: tuple[CallEdge, ...] = field(default_factory=tuple)
    resolution_path: str = ""


class CallGraph:
    """In-memory directed call graph representing function and method invocations."""

    def __init__(self) -> None:
        self._nodes: dict[str, CallNode] = {}
        # Forward edges: caller_id -> set of callee_id
        self._forward: dict[str, set[str]] = {}
        # Reverse edges: callee_id -> set of caller_id
        self._reverse: dict[str, set[str]] = {}
        # Edges details: (caller_id, callee_id) -> CallGraphEdge
        self._edges: dict[tuple[str, str], CallGraphEdge] = {}

    @property
    def nodes(self) -> Mapping[str, CallNode]:
        return self._nodes

    @property
    def edges(self) -> Mapping[tuple[str, str], CallGraphEdge]:
        return self._edges

    def _get_or_create_node(
        self,
        identifier: str,
        symbol: SymbolDefinition | None = None,
        file_path: Path | None = None,
        is_external: bool = False,
    ) -> CallNode:
        if identifier not in self._nodes:
            self._nodes[identifier] = CallNode(
                identifier=identifier,
                symbol=symbol,
                file_path=file_path or (symbol.file_path if symbol else None),
                is_external=is_external,
            )
        elif symbol is not None and self._nodes[identifier].symbol is None:
            # Enrich existing node with symbol definition
            self._nodes[identifier] = CallNode(
                identifier=identifier,
                symbol=symbol,
                file_path=symbol.file_path,
                is_external=is_external,
            )
        return self._nodes[identifier]

    def add_call(
        self,
        resolved_call: ResolvedCall,
        caller_symbol: SymbolDefinition | None = None,
    ) -> None:
        """Add a resolved call relationship to the graph."""
        call = resolved_call.call
        caller_id = call.caller_fqn

        caller_node = self._get_or_create_node(
            identifier=caller_id,
            symbol=caller_symbol,
            file_path=call.caller_file,
            is_external=False,
        )

        callee_id: str
        is_ext = resolved_call.status == CallResolutionStatus.RESOLVED_EXTERNAL
        if resolved_call.target_fqn:
            callee_id = resolved_call.target_fqn
        elif resolved_call.target_symbol:
            callee_id = resolved_call.target_symbol.fully_qualified_name
        else:
            callee_id = f"<unresolved>:{call.callee_name}"

        callee_node = self._get_or_create_node(
            identifier=callee_id,
            symbol=resolved_call.target_symbol,
            file_path=resolved_call.target_file,
            is_external=is_ext,
        )

        self._forward.setdefault(caller_id, set()).add(callee_id)
        self._reverse.setdefault(callee_id, set()).add(caller_id)

        edge_key = (caller_id, callee_id)
        existing = self._edges.get(edge_key)
        if existing:
            call_sites = existing.call_sites + (call,)
            self._edges[edge_key] = CallGraphEdge(
                caller=caller_node,
                callee=callee_node,
                status=resolved_call.status,
                call_sites=call_sites,
                resolution_path=resolved_call.resolution_path,
            )
        else:
            self._edges[edge_key] = CallGraphEdge(
                caller=caller_node,
                callee=callee_node,
                status=resolved_call.status,
                call_sites=(call,),
                resolution_path=resolved_call.resolution_path,
            )

    def get_callees(self, caller_fqn: str) -> list[CallNode]:
        """Return all direct callee nodes invoked by caller_fqn."""
        target_ids = sorted(self._forward.get(caller_fqn, set()))
        return [self._nodes[t_id] for t_id in target_ids if t_id in self._nodes]

    def get_callers(self, callee_fqn: str) -> list[CallNode]:
        """Return all direct caller nodes that invoke callee_fqn."""
        caller_ids = sorted(self._reverse.get(callee_fqn, set()))
        return [self._nodes[c_id] for c_id in caller_ids if c_id in self._nodes]

    def trace_paths(
        self,
        start_fqn: str,
        max_depth: int = 10,
    ) -> list[tuple[str, ...]]:
        """Trace all bounded call paths starting from start_fqn (handles recursion safely)."""
        if start_fqn not in self._nodes:
            return []

        paths: list[tuple[str, ...]] = []

        def dfs(curr_fqn: str, current_path: tuple[str, ...], depth: int) -> None:
            if depth >= max_depth:
                paths.append(current_path)
                return

            callees = self._forward.get(curr_fqn, set())
            if not callees:
                paths.append(current_path)
                return

            for nxt in sorted(callees):
                if nxt in current_path:
                    # Recursion cycle detected: terminate path
                    paths.append(current_path + (nxt,))
                else:
                    dfs(nxt, current_path + (nxt,), depth + 1)

        dfs(start_fqn, (start_fqn,), 0)
        return paths

    @classmethod
    def build_from_calls(
        cls,
        calls_by_file: Mapping[Path, Sequence[CallEdge]],
        symbols_by_fqn: Mapping[str, SymbolDefinition],
        call_resolver: CallResolver,
    ) -> CallGraph:
        """Construct a complete CallGraph from extracted calls, symbols, and CallResolver."""
        graph = cls()

        # Pre-seed internal symbols
        for fqn, sym in symbols_by_fqn.items():
            graph._get_or_create_node(
                identifier=fqn,
                symbol=sym,
                file_path=sym.file_path,
                is_external=False,
            )

        # Resolve calls
        for fpath, call_list in calls_by_file.items():
            for call in call_list:
                caller_sym = symbols_by_fqn.get(call.caller_fqn)
                resolved = call_resolver.resolve_call(call, enclosing_symbol=caller_sym)
                graph.add_call(resolved, caller_symbol=caller_sym)

        return graph
