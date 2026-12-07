"""Cross-file module and symbol import resolver for SDAT Project Intelligence.

Resolves Python imports (absolute, relative, parent-relative, and aliased)
to exact source file paths and defined SymbolDefinitions in target projects.

Invariants:
1. Static analysis only: never imports or executes inspected project code.
2. Safe sandbox boundaries: resolves strictly within target_root and recognized import roots.
3. Circular dependency safety: cycle-breaking detection on re-entrant lookups.
4. Deterministic and offline-first: relies on AST facts and directory layout.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from ..models import DependencyEdge, SymbolDefinition, SymbolKind
from .go_mod import GoModInfo, GoModReplace, GoModRequire, parse_go_mod

_GO_DISCOVERY_EXCLUDES = frozenset(
    {
        "vendor",
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        "dist",
        "build",
        ".sdat_cache",
        ".sdat-cache",
        ".ruff_cache",
        ".pytest_cache",
    }
)


def _is_go_relative_import(import_path: str) -> bool:
    """Return True if a Go import path is relative (`.` / `..` / `./` / `../`)."""
    return import_path in (".", "..") or import_path.startswith(
        ("./", "../", ".\\", "..\\")
    )


def _match_go_replace(
    import_path: str, replaces: tuple[GoModReplace, ...]
) -> GoModReplace | None:
    """Find the longest-prefix go.mod replace rule matching import_path."""
    matches = [
        rep
        for rep in replaces
        if import_path == rep.old_path or import_path.startswith(f"{rep.old_path}/")
    ]
    if not matches:
        return None
    return max(matches, key=lambda r: (len(r.old_path), r.old_version is None))


def _match_go_require(
    import_path: str, requires: tuple[GoModRequire, ...]
) -> GoModRequire | None:
    """Find the longest-prefix go.mod require entry matching import_path."""
    matches = [
        req
        for req in requires
        if import_path == req.module_path
        or import_path.startswith(f"{req.module_path}/")
    ]
    if not matches:
        return None
    return max(matches, key=lambda r: len(r.module_path))


@dataclass(frozen=True, slots=True)
class ResolvedImport:
    """The outcome of resolving a single DependencyEdge."""

    dependency: DependencyEdge
    target_file: Path | None
    target_symbol_fqn: str | None
    target_symbol: SymbolDefinition | None
    is_internal: bool
    is_ambiguous: bool = False
    resolution_note: str = ""


class ModuleResolver:
    """Resolves Python module import statements across multi-file and monorepo projects."""

    def __init__(
        self,
        target_root: Path | str,
        import_roots: Sequence[Path | str] | None = None,
        known_symbols: Sequence[SymbolDefinition] | Mapping[str, SymbolDefinition] | None = None,
        go_mod_info: GoModInfo | None = None,
    ) -> None:
        self.target_root = Path(target_root).resolve()

        # Compute search roots: explicit roots, target_root, and common source dirs (src/, lib/, app/)
        roots: list[Path] = [self.target_root]
        if import_roots:
            for r in import_roots:
                pr = Path(r).resolve()
                if pr not in roots:
                    roots.append(pr)

        for candidate_name in ("src", "lib", "app", "packages"):
            cand = self.target_root / candidate_name
            if cand.is_dir() and cand not in roots:
                roots.append(cand)

        self.import_roots = tuple(roots)

        # Index known symbols by fully qualified name and file path
        if isinstance(known_symbols, Mapping):
            self._symbols_by_fqn: dict[str, SymbolDefinition] = dict(known_symbols)
        elif known_symbols:
            self._symbols_by_fqn = {s.fully_qualified_name: s for s in known_symbols}
        else:
            self._symbols_by_fqn = {}

        self._symbols_by_file: dict[Path, list[SymbolDefinition]] = {}
        for sym in self._symbols_by_fqn.values():
            self._symbols_by_file.setdefault(sym.file_path.resolve(), []).append(sym)

        # Cache of module name to resolved file path
        self._module_path_cache: dict[str, Path | None] = {}

        # Go module discovery & package directory resolution caches
        self._go_pkg_files_cache: dict[tuple[str, Path | None], tuple[Path, ...]] = {}
        self._go_mods_by_dir: dict[Path, GoModInfo] = {}
        self.go_mod_info: GoModInfo | None = go_mod_info

        if go_mod_info is not None:
            if go_mod_info.mod_file is not None:
                try:
                    self._go_mods_by_dir[go_mod_info.mod_file.parent.resolve()] = go_mod_info
                except OSError:
                    self._go_mods_by_dir[self.target_root] = go_mod_info
            else:
                self._go_mods_by_dir[self.target_root] = go_mod_info
        else:
            self._discover_go_mods()

    def register_symbol(self, symbol: SymbolDefinition) -> None:
        """Register a SymbolDefinition into the resolver index."""
        self._symbols_by_fqn[symbol.fully_qualified_name] = symbol
        self._symbols_by_file.setdefault(symbol.file_path.resolve(), []).append(symbol)

    def register_symbols(self, symbols: Sequence[SymbolDefinition]) -> None:
        """Register multiple SymbolDefinitions."""
        for s in symbols:
            self.register_symbol(s)

    def _find_file_for_module(self, module_parts: tuple[str, ...]) -> Path | None:
        """Look for a module file matching module_parts under configured import roots."""
        if not module_parts:
            return None

        cache_key = ".".join(module_parts)
        if cache_key in self._module_path_cache:
            return self._module_path_cache[cache_key]

        rel_path = Path(*module_parts)

        # File extensions supported across Python and TypeScript/JavaScript
        supported_exts = (".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
        index_names = ("__init__.py", "index.ts", "index.tsx", "index.js", "index.jsx")

        for root in self.import_roots:
            # 1. As a direct source file: root / a / b.<ext>
            for ext in supported_exts:
                cand_file = root / f"{rel_path}{ext}"
                if cand_file.is_file():
                    self._module_path_cache[cache_key] = cand_file
                    return cand_file

            # 2. As an index module: root / a / b / index.<ext>
            for idx_name in index_names:
                idx_file = root / rel_path / idx_name
                if idx_file.is_file():
                    self._module_path_cache[cache_key] = idx_file
                    return idx_file

        self._module_path_cache[cache_key] = None
        return None

    def resolve_relative_import(
        self,
        source_file: Path,
        imported_symbol: str,
    ) -> tuple[Path | None, str | None]:
        """Resolve a relative import (e.g. `..utils.helper` or `./service` or `../models/user::User`)."""
        source_path = source_file.resolve()
        current_dir = source_path.parent
        supported_exts = (".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
        index_names = ("__init__.py", "index.ts", "index.tsx", "index.js", "index.jsx")

        # 1. Path-based relative imports (TypeScript / JavaScript style: ./foo, ../bar, or spec::sym)
        if "::" in imported_symbol or "/" in imported_symbol or imported_symbol.startswith(("./", "../")):
            if "::" in imported_symbol:
                mod_spec, sym_name = imported_symbol.split("::", 1)
            else:
                mod_spec = imported_symbol
                sym_name = None

            base_cand = (current_dir / mod_spec).resolve()

            # Direct file match (e.g. explicitly imported with extension)
            if base_cand.is_file():
                return base_cand, sym_name

            # Candidate extensions
            for ext in supported_exts:
                cand_file = Path(f"{base_cand}{ext}")
                if cand_file.is_file():
                    return cand_file, sym_name

            # Index module inside directory
            for idx_name in index_names:
                cand_idx = base_cand / idx_name
                if cand_idx.is_file():
                    return cand_idx, sym_name

            return None, sym_name

        # 2. Dot-separated relative imports (Python style: .foo, ..bar.baz)
        dots_count = 0
        for char in imported_symbol:
            if char == ".":
                dots_count += 1
            else:
                break

        remainder = imported_symbol[dots_count:]
        remainder_parts = tuple(remainder.split(".")) if remainder else ()

        # Python relative import navigation:
        # . is current_dir (dots_count == 1: ascend 0 times)
        # .. is parent (dots_count == 2: ascend 1 time)
        # ... is grandparent (dots_count == 3: ascend 2 times)
        ascend_levels = dots_count - 1
        base_dir = current_dir
        for _ in range(ascend_levels):
            if base_dir == self.target_root or base_dir.parent == base_dir:
                # Do not ascend past target_root
                break
            base_dir = base_dir.parent

        if remainder_parts:
            # 1. Check if the entire remainder resolves to a module file
            rel_file = base_dir / Path(*remainder_parts)
            for ext in supported_exts:
                cand_file = Path(f"{rel_file}{ext}")
                if cand_file.is_file():
                    return cand_file, None

            for idx_name in index_names:
                cand_idx = rel_file / idx_name
                if cand_idx.is_file():
                    return cand_idx, None

            # 2. Check if the last part is a symbol inside module (remainder_parts[:-1])
            if len(remainder_parts) > 1:
                parent_mod = remainder_parts[:-1]
                sym_name = remainder_parts[-1]
                mod_file = base_dir / Path(*parent_mod)
                for ext in supported_exts:
                    cand_file2 = Path(f"{mod_file}{ext}")
                    if cand_file2.is_file():
                        return cand_file2, sym_name

                for idx_name in index_names:
                    cand_idx2 = mod_file / idx_name
                    if cand_idx2.is_file():
                        return cand_idx2, sym_name

            # 3. If single remainder part, it could be a symbol inside base_dir's index file
            for idx_name in index_names:
                base_idx = base_dir / idx_name
                if base_idx.is_file():
                    return base_idx, remainder_parts[0]

        else:
            # Pure dots: e.g. `from . import helper`
            for idx_name in index_names:
                base_idx = base_dir / idx_name
                if base_idx.is_file():
                    return base_idx, None

        return None, None

    def resolve_absolute_import(
        self,
        imported_symbol: str,
    ) -> tuple[Path | None, str | None]:
        """Resolve an absolute import (e.g. `app.services.UserService` or `os.path`)."""
        parts = tuple(imported_symbol.split("."))

        # 1. Try resolving full path as a module
        mod_file = self._find_file_for_module(parts)
        if mod_file is not None:
            return mod_file, None

        # 2. Try peeling off the last segment as a symbol definition
        # e.g. from `my_pkg.users.get_user`, module is `my_pkg.users`, symbol is `get_user`
        if len(parts) > 1:
            mod_parts = parts[:-1]
            symbol_name = parts[-1]
            mod_file = self._find_file_for_module(mod_parts)
            if mod_file is not None:
                return mod_file, symbol_name

        # 3. Try peeling off two segments (e.g. `my_pkg.users.UserService.get_user`)
        if len(parts) > 2:
            mod_parts = parts[:-2]
            symbol_name = f"{parts[-2]}.{parts[-1]}"
            mod_file = self._find_file_for_module(mod_parts)
            if mod_file is not None:
                return mod_file, symbol_name

        return None, None

    def _discover_go_mods(self) -> None:
        """Statically discover and parse go.mod manifests under target_root."""
        if not self.target_root.is_dir():
            return

        root_gomod = self.target_root / "go.mod"
        if root_gomod.is_file():
            parsed = parse_go_mod(root_gomod, target_root=self.target_root)
            if parsed is not None:
                self.go_mod_info = parsed
                mod_dir = parsed.mod_file.parent if parsed.mod_file is not None else self.target_root
                self._go_mods_by_dir[mod_dir] = parsed

        try:
            for dirpath, dirnames, filenames in os.walk(self.target_root, followlinks=False):
                dirnames[:] = sorted(
                    d for d in dirnames if d not in _GO_DISCOVERY_EXCLUDES
                )
                if "go.mod" in filenames:
                    cand = Path(dirpath) / "go.mod"
                    parsed = parse_go_mod(cand, target_root=self.target_root)
                    if parsed is not None and parsed.mod_file is not None:
                        mod_dir = parsed.mod_file.parent
                        if mod_dir not in self._go_mods_by_dir:
                            self._go_mods_by_dir[mod_dir] = parsed
        except OSError:
            pass

        if self.go_mod_info is None and len(self._go_mods_by_dir) == 1:
            self.go_mod_info = next(iter(self._go_mods_by_dir.values()))

    def _get_go_mod_for_file(self, source_file: Path | None) -> GoModInfo | None:
        """Return the nearest enclosing GoModInfo for source_file, or fallback to root."""
        if source_file is not None and self._go_mods_by_dir:
            try:
                curr = Path(source_file).resolve().parent
                while True:
                    if curr in self._go_mods_by_dir:
                        return self._go_mods_by_dir[curr]
                    if (
                        curr == self.target_root
                        or not curr.is_relative_to(self.target_root)
                        or curr.parent == curr
                    ):
                        break
                    curr = curr.parent
            except OSError:
                pass
        return self.go_mod_info

    def resolve_go_package_files(
        self,
        import_path: str,
        source_file: Path | None = None,
    ) -> tuple[Path, ...]:
        """Resolve a Go package import path to deterministic `.go` files inside target_root."""
        imp_path = import_path.strip()
        if not imp_path:
            return ()

        source_dir: Path | None = None
        if source_file is not None:
            try:
                source_dir = Path(source_file).resolve().parent
            except OSError:
                source_dir = None

        cache_key = (imp_path, source_dir)
        if cache_key in self._go_pkg_files_cache:
            return self._go_pkg_files_cache[cache_key]

        pkg_dir: Path | None = None
        if _is_go_relative_import(imp_path):
            base_dir = source_dir if source_dir is not None else self.target_root
            try:
                pkg_dir = (base_dir / imp_path.replace("\\", "/")).resolve()
            except OSError:
                pkg_dir = None
        else:
            go_mod = self._get_go_mod_for_file(source_file)
            if go_mod is not None:
                matched_replace = _match_go_replace(imp_path, go_mod.replaces)
                if matched_replace is not None:
                    if matched_replace.local_dir is not None:
                        sub = imp_path[len(matched_replace.old_path) :].lstrip("/")
                        try:
                            pkg_dir = (
                                (matched_replace.local_dir / sub).resolve()
                                if sub
                                else matched_replace.local_dir.resolve()
                            )
                        except OSError:
                            pkg_dir = None
                elif go_mod.module_path and (
                    imp_path == go_mod.module_path
                    or imp_path.startswith(f"{go_mod.module_path}/")
                ):
                    mod_base = (
                        go_mod.mod_file.parent.resolve()
                        if go_mod.mod_file is not None
                        else self.target_root
                    )
                    sub = imp_path[len(go_mod.module_path) :].lstrip("/")
                    try:
                        pkg_dir = (mod_base / sub).resolve() if sub else mod_base
                    except OSError:
                        pkg_dir = None

        if pkg_dir is None:
            self._go_pkg_files_cache[cache_key] = ()
            return ()

        try:
            if not pkg_dir.is_relative_to(self.target_root) or not pkg_dir.is_dir():
                self._go_pkg_files_cache[cache_key] = ()
                return ()
            go_files: list[Path] = []
            for child in pkg_dir.iterdir():
                if not child.is_file() or child.suffix.lower() != ".go":
                    continue
                resolved_child = child.resolve()
                if resolved_child.is_relative_to(self.target_root):
                    go_files.append(resolved_child)
        except OSError:
            self._go_pkg_files_cache[cache_key] = ()
            return ()

        result = tuple(sorted(go_files, key=lambda p: (p.name.endswith("_test.go"), p.name)))
        self._go_pkg_files_cache[cache_key] = result
        return result

    def _select_go_package_symbol(
        self,
        non_test_files: tuple[Path, ...],
        all_files: tuple[Path, ...],
        import_path: str,
    ) -> tuple[Path, SymbolDefinition | None, str]:
        """Select representative file and SymbolKind.MODULE for a resolved Go package."""
        rep_file = non_test_files[0]
        for candidate in non_test_files:
            for sym in self._symbols_by_file.get(candidate.resolve(), ()):
                if sym.kind == SymbolKind.MODULE:
                    return rep_file, sym, sym.fully_qualified_name
        for candidate in all_files:
            if candidate in non_test_files:
                continue
            for sym in self._symbols_by_file.get(candidate.resolve(), ()):
                if sym.kind == SymbolKind.MODULE and not sym.name.endswith("_test"):
                    return rep_file, sym, sym.fully_qualified_name
        fallback_fqn = rep_file.parent.name if _is_go_relative_import(import_path) else import_path
        return rep_file, None, fallback_fqn

    def _resolve_go_import(self, edge: DependencyEdge) -> ResolvedImport:
        """Resolve a Go DependencyEdge via relative paths, go.mod, stdlib, or external modules."""
        imp_path = edge.imported_symbol.strip()
        if not imp_path:
            return ResolvedImport(
                dependency=edge,
                target_file=None,
                target_symbol_fqn=None,
                target_symbol=None,
                is_internal=False,
                resolution_note="Empty Go import path",
            )

        # 1. Relative Go imports (`./sub`, `../sibling`, `.`, `..`)
        if _is_go_relative_import(imp_path):
            try:
                cand_dir = (
                    edge.source_file.resolve().parent / imp_path.replace("\\", "/")
                ).resolve()
                in_sandbox = cand_dir.is_relative_to(self.target_root)
            except OSError:
                in_sandbox = False

            if not in_sandbox:
                return ResolvedImport(
                    dependency=edge,
                    target_file=None,
                    target_symbol_fqn=None,
                    target_symbol=None,
                    is_internal=False,
                    resolution_note="Relative Go import escapes target_root",
                )

            files = self.resolve_go_package_files(imp_path, source_file=edge.source_file)
            non_test_files = tuple(f for f in files if not f.name.endswith("_test.go"))
            if non_test_files:
                rep_file, mod_sym, mod_fqn = self._select_go_package_symbol(
                    non_test_files, files, imp_path
                )
                return ResolvedImport(
                    dependency=edge,
                    target_file=rep_file,
                    target_symbol_fqn=mod_fqn,
                    target_symbol=mod_sym,
                    is_internal=True,
                    resolution_note="Resolved relative Go package",
                )
            if files:
                return ResolvedImport(
                    dependency=edge,
                    target_file=None,
                    target_symbol_fqn=None,
                    target_symbol=None,
                    is_internal=False,
                    resolution_note=f"Go directory contains only test files (not importable): {imp_path}",
                )
            return ResolvedImport(
                dependency=edge,
                target_file=None,
                target_symbol_fqn=None,
                target_symbol=None,
                is_internal=True,
                resolution_note=f"Unresolved relative Go package: {imp_path}",
            )

        # 2. go.mod replace & module_path prefix checks
        go_mod = self._get_go_mod_for_file(edge.source_file)
        if go_mod is not None:
            matched_replace = _match_go_replace(imp_path, go_mod.replaces)
            if matched_replace is not None:
                if matched_replace.local_dir is None:
                    if matched_replace.new_version is not None:
                        note = (
                            f"External Go module (replaced by "
                            f"{matched_replace.new_path}@{matched_replace.new_version})"
                        )
                    else:
                        note = (
                            f"Go replace target outside target_root sandbox: "
                            f"{matched_replace.new_path}"
                        )
                    return ResolvedImport(
                        dependency=edge,
                        target_file=None,
                        target_symbol_fqn=None,
                        target_symbol=None,
                        is_internal=False,
                        resolution_note=note,
                    )
                files = self.resolve_go_package_files(imp_path, source_file=edge.source_file)
                non_test_files = tuple(f for f in files if not f.name.endswith("_test.go"))
                if non_test_files:
                    rep_file, mod_sym, mod_fqn = self._select_go_package_symbol(
                        non_test_files, files, imp_path
                    )
                    return ResolvedImport(
                        dependency=edge,
                        target_file=rep_file,
                        target_symbol_fqn=mod_fqn,
                        target_symbol=mod_sym,
                        is_internal=True,
                        resolution_note=(
                            f"Resolved via go.mod local replace: "
                            f"{matched_replace.old_path} => {matched_replace.new_path}"
                        ),
                    )
                if files:
                    return ResolvedImport(
                        dependency=edge,
                        target_file=None,
                        target_symbol_fqn=None,
                        target_symbol=None,
                        is_internal=False,
                        resolution_note=f"Go directory contains only test files (not importable): {imp_path}",
                    )
                return ResolvedImport(
                    dependency=edge,
                    target_file=None,
                    target_symbol_fqn=None,
                    target_symbol=None,
                    is_internal=False,
                    resolution_note=f"Unresolved go.mod local replace target: {imp_path}",
                )

            if go_mod.module_path and (
                imp_path == go_mod.module_path
                or imp_path.startswith(f"{go_mod.module_path}/")
            ):
                files = self.resolve_go_package_files(imp_path, source_file=edge.source_file)
                non_test_files = tuple(f for f in files if not f.name.endswith("_test.go"))
                if non_test_files:
                    rep_file, mod_sym, mod_fqn = self._select_go_package_symbol(
                        non_test_files, files, imp_path
                    )
                    return ResolvedImport(
                        dependency=edge,
                        target_file=rep_file,
                        target_symbol_fqn=mod_fqn,
                        target_symbol=mod_sym,
                        is_internal=True,
                        resolution_note=f"Resolved internal Go package under {go_mod.module_path}",
                    )
                if files:
                    return ResolvedImport(
                        dependency=edge,
                        target_file=None,
                        target_symbol_fqn=None,
                        target_symbol=None,
                        is_internal=False,
                        resolution_note=f"Go directory contains only test files (not importable): {imp_path}",
                    )
                return ResolvedImport(
                    dependency=edge,
                    target_file=None,
                    target_symbol_fqn=None,
                    target_symbol=None,
                    is_internal=False,
                    resolution_note=f"Unresolved internal Go module package: {imp_path}",
                )

        # 3. Go standard library & cgo pseudo-package (dotless first path segment)
        first_seg = imp_path.split("/", 1)[0]
        if "." not in first_seg:
            note = "Go cgo pseudo-package" if imp_path == "C" else f"Go standard library: {imp_path}"
            return ResolvedImport(
                dependency=edge,
                target_file=None,
                target_symbol_fqn=None,
                target_symbol=None,
                is_internal=False,
                resolution_note=note,
            )

        # 4. External Go module (enriched with go.mod require metadata if available)
        note = f"External Go module: {imp_path}"
        if go_mod is not None:
            matched_req = _match_go_require(imp_path, go_mod.requires)
            if matched_req is not None:
                suffix = " (indirect)" if matched_req.indirect else ""
                note = f"External Go module: {matched_req.module_path}@{matched_req.version}{suffix}"

        return ResolvedImport(
            dependency=edge,
            target_file=None,
            target_symbol_fqn=None,
            target_symbol=None,
            is_internal=False,
            resolution_note=note,
        )

    def resolve_import(self, edge: DependencyEdge) -> ResolvedImport:
        """Resolve a DependencyEdge to target file and symbol definition."""
        if edge.source_file.suffix.lower() == ".go":
            return self._resolve_go_import(edge)

        sym_str = edge.imported_symbol.strip()
        is_rel = sym_str.startswith(".")

        target_file: Path | None = None
        target_symbol_name: str | None = None

        if is_rel:
            target_file, target_symbol_name = self.resolve_relative_import(
                source_file=edge.source_file,
                imported_symbol=sym_str,
            )
            is_internal = True
        else:
            target_file, target_symbol_name = self.resolve_absolute_import(
                imported_symbol=sym_str,
            )
            is_internal = target_file is not None

        # Determine target symbol definition if target_file is found
        target_symbol: SymbolDefinition | None = None
        target_fqn: str | None = None

        if target_file is not None:
            norm_target = target_file.resolve()
            file_symbols = self._symbols_by_file.get(norm_target, [])

            if target_symbol_name:
                # Look for exact symbol name or matching suffix in file
                matching = [
                    s for s in file_symbols
                    if s.name == target_symbol_name or s.fully_qualified_name.endswith(f".{target_symbol_name}")
                ]
                if matching:
                    target_symbol = matching[0]
                    target_fqn = target_symbol.fully_qualified_name
                else:
                    # Target symbol name known from import, but AST didn't locate it
                    target_fqn = f"{norm_target.stem}.{target_symbol_name}"
            else:
                # Entire module imported
                target_fqn = norm_target.stem

        return ResolvedImport(
            dependency=edge,
            target_file=target_file,
            target_symbol_fqn=target_fqn,
            target_symbol=target_symbol,
            is_internal=is_internal,
            is_ambiguous=False,
            resolution_note="Resolved internally" if is_internal else "External or unresolved module",
        )
