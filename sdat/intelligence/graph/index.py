"""Unified queryable ProjectKnowledgeGraph for SDAT Project Intelligence.

Provides a consolidated query interface over symbols, dependencies,
and inter-procedural call relationships.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Sequence

from ..models import CallEdge, DependencyEdge, ExecutionFlowPath, SymbolDefinition, SymbolKind
from ..resolution.call_resolver import CallResolver
from ..resolution.module_resolver import ModuleResolver
from .call_graph import CallGraph, CallNode
from .dependency_graph import DependencyGraph


class ProjectKnowledgeGraph:
    """Unified in-memory query engine for project structure, calls, and dependencies."""

    def __init__(
        self,
        dependency_graph: DependencyGraph,
        call_graph: CallGraph,
        symbols: Sequence[SymbolDefinition] | Mapping[str, SymbolDefinition],
    ) -> None:
        self.dependency_graph = dependency_graph
        self.call_graph = call_graph

        if isinstance(symbols, Mapping):
            self._symbols_by_fqn: dict[str, SymbolDefinition] = dict(symbols)
        else:
            self._symbols_by_fqn = {s.fully_qualified_name: s for s in symbols}

        self._symbols_by_file: dict[Path, list[SymbolDefinition]] = {}
        for s in self._symbols_by_fqn.values():
            self._symbols_by_file.setdefault(s.file_path.resolve(), []).append(s)

    @property
    def total_symbols(self) -> int:
        return len(self._symbols_by_fqn)

    @property
    def total_files(self) -> int:
        return len(self._symbols_by_file)

    def get_symbol(self, fqn: str) -> SymbolDefinition | None:
        """Lookup a SymbolDefinition by its fully qualified name."""
        return self._symbols_by_fqn.get(fqn)

    def get_file_symbols(self, file_path: Path | str) -> list[SymbolDefinition]:
        """Return all SymbolDefinitions declared within a given file."""
        return self._symbols_by_file.get(Path(file_path).resolve(), [])

    def find_references(self, symbol_fqn: str) -> list[CallNode]:
        """Find all caller nodes that invoke symbol_fqn."""
        return self.call_graph.get_callers(symbol_fqn)

    def get_callees(self, caller_fqn: str) -> list[CallNode]:
        """Return all direct callee nodes invoked by caller_fqn."""
        return self.call_graph.get_callees(caller_fqn)

    def get_callers(self, callee_fqn: str) -> list[CallNode]:
        """Return all direct caller nodes that invoke callee_fqn."""
        return self.call_graph.get_callers(callee_fqn)

    def get_file_dependencies(self, file_path: Path | str) -> set[Path]:
        """Return direct source files that file_path imports."""
        return self.dependency_graph.get_upstream_dependencies(file_path)

    def get_file_dependents(self, file_path: Path | str) -> set[Path]:
        """Return direct source files that import file_path."""
        return self.dependency_graph.get_downstream_dependents(file_path)

    def get_related_files(self, file_path: Path | str) -> set[Path]:
        """Return all directly related files (both upstream dependencies and downstream dependents)."""
        up = self.get_file_dependencies(file_path)
        down = self.get_file_dependents(file_path)
        return up | down

    def get_dependency_impact(self, changed_file: Path | str, max_depth: int = 20) -> set[Path]:
        """Return the transitive closure of all files affected by a change in changed_file."""
        return self.dependency_graph.get_dependency_impact(changed_file, max_depth=max_depth)

    def get_entrypoints(self) -> list[SymbolDefinition]:
        """Identify candidate entrypoint symbols (functions/methods with 0 project-internal callers)."""
        candidates: list[SymbolDefinition] = []
        for fqn, sym in self._symbols_by_fqn.items():
            if sym.kind in (SymbolKind.FUNCTION, SymbolKind.METHOD):
                # An entrypoint typically has no internal callers in the project
                callers = self.call_graph.get_callers(fqn)
                internal_callers = [c for c in callers if not c.is_external]
                if not internal_callers:
                    # Also look for conventional entrypoint signatures/decorators
                    candidates.append(sym)
        return candidates

    def trace_flow(
        self,
        entrypoint_fqn: str,
        max_depth: int = 10,
    ) -> list[ExecutionFlowPath]:
        """Trace all execution paths starting from entrypoint_fqn down to leaf callees."""
        raw_paths = self.call_graph.trace_paths(entrypoint_fqn, max_depth=max_depth)
        flow_paths: list[ExecutionFlowPath] = []

        entry_sym = self._symbols_by_fqn.get(entrypoint_fqn)
        entry_type = "function"
        if entry_sym:
            if any("route" in d.lower() or "get" in d.lower() or "post" in d.lower() for d in entry_sym.decorators):
                entry_type = "http_route"
            elif any("click" in d.lower() or "command" in d.lower() for d in entry_sym.decorators):
                entry_type = "cli_command"

        for p in raw_paths:
            touched_files: list[Path] = []
            stores: list[str] = []

            for step_fqn in p:
                node = self.call_graph.nodes.get(step_fqn)
                if node and node.file_path and node.file_path not in touched_files:
                    touched_files.append(node.file_path)
                # Check for standard store interactions
                if any(k in step_fqn.lower() for k in ("db", "redis", "mongo", "postgres", "sql", "session")):
                    stores.append(step_fqn)

            flow_paths.append(
                ExecutionFlowPath(
                    entrypoint_fqn=entrypoint_fqn,
                    entrypoint_type=entry_type,
                    call_stack=p,
                    touched_files=tuple(touched_files),
                    data_stores_accessed=tuple(sorted(set(stores))),
                )
            )

        return flow_paths

    @classmethod
    def build(
        cls,
        target_root: Path | str,
        symbols_by_fqn: Mapping[str, SymbolDefinition],
        dependencies_by_file: Mapping[Path, Sequence[DependencyEdge]],
        calls_by_file: Mapping[Path, Sequence[CallEdge]],
        import_roots: Sequence[Path | str] | None = None,
    ) -> ProjectKnowledgeGraph:
        """Construct a complete, unified ProjectKnowledgeGraph from extracted facts."""
        mod_resolver = ModuleResolver(
            target_root=target_root,
            import_roots=import_roots,
            known_symbols=symbols_by_fqn,
        )

        call_resolver = CallResolver(
            module_resolver=mod_resolver,
            known_symbols=symbols_by_fqn,
            file_dependencies=dependencies_by_file,
        )

        dep_graph = DependencyGraph.build_from_dependencies(
            dependencies_by_file=dependencies_by_file,
            module_resolver=mod_resolver,
        )

        call_graph = CallGraph.build_from_calls(
            calls_by_file=calls_by_file,
            symbols_by_fqn=symbols_by_fqn,
            call_resolver=call_resolver,
        )

        return cls(
            dependency_graph=dep_graph,
            call_graph=call_graph,
            symbols=symbols_by_fqn,
        )
