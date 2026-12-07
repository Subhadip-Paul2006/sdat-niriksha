"""Project-wide dependency graph representation for SDAT Project Intelligence.

Represents file-to-file and module-to-module dependencies using resolved
imports from ModuleResolver.

Invariants:
1. Circular dependencies are preserved and supported (not forced to a strict DAG).
2. Traversal methods use cycle detection and bounded search depths.
3. Strongly connected components (SCCs) are identified using Tarjan's algorithm.
4. Distinguishes internal and external dependencies without discarding unresolvable items.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence

from ..models import DependencyEdge
from ..resolution.module_resolver import ModuleResolver, ResolvedImport


@dataclass(frozen=True, slots=True)
class DependencyNode:
    """A node in the dependency graph representing a source file or external package."""

    identifier: str                     # File path string for internal, package name for external
    file_path: Path | None              # Resolved Path if internal file, None if external
    is_external: bool = False
    module_name: str | None = None


@dataclass(frozen=True, slots=True)
class DependencyGraphEdge:
    """A directed edge in the dependency graph from dependent to dependency."""

    source: DependencyNode              # The importing file/module
    target: DependencyNode              # The imported file/module
    imported_symbols: tuple[str, ...]   # E.g. ('User', 'get_db')
    raw_dependencies: tuple[DependencyEdge, ...] = field(default_factory=tuple)


class DependencyGraph:
    """In-memory directed dependency graph across all project files and modules."""

    def __init__(self) -> None:
        self._nodes: dict[str, DependencyNode] = {}
        # Forward edges: source_id -> list of target_id
        self._forward: dict[str, set[str]] = {}
        # Reverse edges: target_id -> list of source_id
        self._reverse: dict[str, set[str]] = {}
        # Edge details: (source_id, target_id) -> DependencyGraphEdge
        self._edges: dict[tuple[str, str], DependencyGraphEdge] = {}

    @property
    def nodes(self) -> Mapping[str, DependencyNode]:
        return self._nodes

    @property
    def edges(self) -> Mapping[tuple[str, str], DependencyGraphEdge]:
        return self._edges

    def _get_or_create_node(
        self,
        file_path: Path | None,
        package_name: str | None = None,
        is_external: bool = False,
    ) -> DependencyNode:
        if file_path is not None:
            norm_path = str(file_path.resolve())
            if norm_path not in self._nodes:
                node = DependencyNode(
                    identifier=norm_path,
                    file_path=file_path.resolve(),
                    is_external=False,
                    module_name=file_path.stem,
                )
                self._nodes[norm_path] = node
            return self._nodes[norm_path]
        else:
            pkg = package_name or "<unknown_external>"
            ext_id = f"external:{pkg}"
            if ext_id not in self._nodes:
                node = DependencyNode(
                    identifier=ext_id,
                    file_path=None,
                    is_external=True,
                    module_name=pkg,
                )
                self._nodes[ext_id] = node
            return self._nodes[ext_id]

    def add_dependency(self, resolved_import: ResolvedImport) -> None:
        """Add a resolved import relationship to the graph."""
        dep = resolved_import.dependency
        source_node = self._get_or_create_node(file_path=dep.source_file)

        if resolved_import.is_internal and resolved_import.target_file is not None:
            target_node = self._get_or_create_node(file_path=resolved_import.target_file)
        else:
            lib_name = dep.library_name or dep.imported_symbol.split(".")[0]
            target_node = self._get_or_create_node(
                file_path=None,
                package_name=lib_name,
                is_external=True,
            )

        src_id = source_node.identifier
        tgt_id = target_node.identifier

        self._forward.setdefault(src_id, set()).add(tgt_id)
        self._reverse.setdefault(tgt_id, set()).add(src_id)

        edge_key = (src_id, tgt_id)
        existing_edge = self._edges.get(edge_key)

        sym = resolved_import.target_symbol_fqn or dep.imported_symbol
        if existing_edge:
            symbols = tuple(sorted(set(existing_edge.imported_symbols) | {sym}))
            raw_deps = existing_edge.raw_dependencies + (dep,)
            self._edges[edge_key] = DependencyGraphEdge(
                source=source_node,
                target=target_node,
                imported_symbols=symbols,
                raw_dependencies=raw_deps,
            )
        else:
            self._edges[edge_key] = DependencyGraphEdge(
                source=source_node,
                target=target_node,
                imported_symbols=(sym,),
                raw_dependencies=(dep,),
            )

    def get_upstream_dependencies(
        self,
        file_path: Path | str,
        include_external: bool = False,
    ) -> set[Path]:
        """Return all direct dependencies imported by file_path."""
        norm_key = str(Path(file_path).resolve())
        targets = self._forward.get(norm_key, set())
        results: set[Path] = set()
        for t_id in targets:
            node = self._nodes[t_id]
            if not node.is_external and node.file_path is not None:
                results.add(node.file_path)
            elif include_external and node.is_external:
                # External nodes do not have file_path
                pass
        return results

    def get_downstream_dependents(
        self,
        file_path: Path | str,
    ) -> set[Path]:
        """Return all direct files that import file_path."""
        norm_key = str(Path(file_path).resolve())
        sources = self._reverse.get(norm_key, set())
        results: set[Path] = set()
        for s_id in sources:
            node = self._nodes[s_id]
            if not node.is_external and node.file_path is not None:
                results.add(node.file_path)
        return results

    def get_dependency_impact(
        self,
        changed_file: Path | str,
        max_depth: int = 20,
    ) -> set[Path]:
        """Perform impact analysis: return transitive closure of all files affected by changed_file."""
        start_id = str(Path(changed_file).resolve())
        if start_id not in self._nodes:
            return set()

        impacted: set[Path] = set()
        visited: set[str] = {start_id}
        queue: deque[tuple[str, int]] = deque([(start_id, 0)])

        while queue:
            curr_id, depth = queue.popleft()
            if depth >= max_depth:
                continue

            dependents = self._reverse.get(curr_id, set())
            for dep_id in dependents:
                if dep_id not in visited:
                    visited.add(dep_id)
                    dep_node = self._nodes[dep_id]
                    if not dep_node.is_external and dep_node.file_path is not None:
                        impacted.add(dep_node.file_path)
                    queue.append((dep_id, depth + 1))

        return impacted

    def get_transitive_dependencies(
        self,
        file_path: Path | str,
        max_depth: int = 20,
    ) -> set[Path]:
        """Return transitive closure of all files that file_path depends on."""
        start_id = str(Path(file_path).resolve())
        if start_id not in self._nodes:
            return set()

        deps: set[Path] = set()
        visited: set[str] = {start_id}
        queue: deque[tuple[str, int]] = deque([(start_id, 0)])

        while queue:
            curr_id, depth = queue.popleft()
            if depth >= max_depth:
                continue

            for target_id in self._forward.get(curr_id, set()):
                if target_id not in visited:
                    visited.add(target_id)
                    node = self._nodes[target_id]
                    if not node.is_external and node.file_path is not None:
                        deps.add(node.file_path)
                    queue.append((target_id, depth + 1))

        return deps

    def find_cycles(self) -> list[list[str]]:
        """Identify circular dependency components (strongly connected components with size > 1).

        Uses Tarjan's strongly connected components algorithm.
        """
        index = 0
        indices: dict[str, int] = {}
        lowlinks: dict[str, int] = {}
        on_stack: set[str] = set()
        stack: list[str] = []
        cycles: list[list[str]] = []

        def strongconnect(v: str) -> None:
            nonlocal index
            indices[v] = index
            lowlinks[v] = index
            index += 1
            stack.append(v)
            on_stack.add(v)

            for w in sorted(self._forward.get(v, set())):
                if w not in indices:
                    strongconnect(w)
                    lowlinks[v] = min(lowlinks[v], lowlinks[w])
                elif w in on_stack:
                    lowlinks[v] = min(lowlinks[v], indices[w])

            if lowlinks[v] == indices[v]:
                scc: list[str] = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    scc.append(w)
                    if w == v:
                        break
                if len(scc) > 1:
                    cycles.append(scc)

        for node_id in sorted(self._nodes):
            if node_id not in indices:
                strongconnect(node_id)

        return cycles

    @classmethod
    def build_from_dependencies(
        cls,
        dependencies_by_file: Mapping[Path, Sequence[DependencyEdge]],
        module_resolver: ModuleResolver,
    ) -> DependencyGraph:
        """Construct a complete DependencyGraph from raw dependencies and a ModuleResolver."""
        graph = cls()
        for fpath, deps in dependencies_by_file.items():
            graph._get_or_create_node(file_path=fpath)
            for dep in deps:
                resolved = module_resolver.resolve_import(dep)
                graph.add_dependency(resolved)
        return graph
