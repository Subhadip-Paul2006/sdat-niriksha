"""Tests for static go.mod parsing and Go cross-file module & call resolution."""

from __future__ import annotations

import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from sdat.intelligence.graph.dependency_graph import DependencyGraph
from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.models import CallEdge, DependencyEdge, SymbolDefinition, SymbolKind
from sdat.intelligence.parser.go_extractor import GoSymbolExtractor
from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor
from sdat.intelligence.parser.ts_extractor import TypeScriptSymbolExtractor
from sdat.intelligence.resolution import (
    CallResolutionStatus,
    CallResolver,
    GoModInfo,
    GoModReplace,
    GoModRequire,
    ModuleResolver,
    parse_go_mod,
    parse_go_mod_content,
)


def _extract_go_files(
    extractor: GoSymbolExtractor,
    files_with_prefixes: Sequence[tuple[Path, str | None]],
) -> tuple[
    dict[str, SymbolDefinition],
    dict[Path, tuple[DependencyEdge, ...]],
    dict[Path, tuple[CallEdge, ...]],
    list[SymbolDefinition],
]:
    """Extract multiple Go files and build symbol/dep/call indexes matching orchestrator."""
    all_symbols: list[SymbolDefinition] = []
    symbols_by_fqn: dict[str, SymbolDefinition] = {}
    deps_by_file: dict[Path, tuple[DependencyEdge, ...]] = {}
    calls_by_file: dict[Path, tuple[CallEdge, ...]] = {}

    for fpath, prefix in files_with_prefixes:
        parsed = extractor.extract_file(fpath, module_prefix=prefix)
        all_symbols.extend(parsed.symbols)
        for sym in parsed.symbols:
            symbols_by_fqn[sym.fully_qualified_name] = sym
        deps_by_file[fpath] = parsed.dependencies
        calls_by_file[fpath] = parsed.calls

    return symbols_by_fqn, deps_by_file, calls_by_file, all_symbols


# ---------------------------------------------------------------------------
# 1. Static go.mod Parser Tests
# ---------------------------------------------------------------------------


def test_parse_go_mod_directives_comments_and_immutability(tmp_path: Path) -> None:
    content = (
        '\ufeffmodule "example.com/my-app" // main module\n'
        "\n"
        "go 1.22.4\n"
        "toolchain go1.22.4\n"
        "\n"
        "require github.com/pkg/errors v0.9.1\n"
        "require (\n"
        '    "github.com/gin-gonic/gin" v1.10.0 // direct comment\n'
        "    golang.org/x/sys v0.20.0 // indirect\n"
        "    `github.com/google/uuid` v1.6.0\n"
        ")\n"
        "\n"
        "exclude github.com/bad/dep v0.1.0\n"
        "retract (\n"
        "    v0.0.1 // broken\n"
        ")\n"
        "replace example.com/remote v1.0.0 => example.com/fork v1.1.0\n"
        "replace (\n"
        "    github.com/acme/shared => ./libs/shared\n"
        "    github.com/acme/sub => ./libs/shared/sub // local replace\n"
        ")\n"
    )
    mod_file = tmp_path / "go.mod"
    mod_file.write_text(content, encoding="utf-8")
    (tmp_path / "libs" / "shared").mkdir(parents=True)

    info = parse_go_mod(mod_file, target_root=tmp_path)
    assert info is not None
    assert info.module_path == "example.com/my-app"
    assert info.go_version == "1.22.4"
    assert info.toolchain == "go1.22.4"
    assert info.mod_file == mod_file.resolve()

    assert len(info.requires) == 4
    assert info.requires[0] == GoModRequire("github.com/pkg/errors", "v0.9.1", indirect=False)
    assert info.requires[1] == GoModRequire("github.com/gin-gonic/gin", "v1.10.0", indirect=False)
    assert info.requires[2] == GoModRequire("golang.org/x/sys", "v0.20.0", indirect=True)
    assert info.requires[3] == GoModRequire("github.com/google/uuid", "v1.6.0", indirect=False)

    assert len(info.replaces) == 3
    remote_rep, local_rep, sub_rep = info.replaces
    assert remote_rep == GoModReplace(
        old_path="example.com/remote",
        old_version="v1.0.0",
        new_path="example.com/fork",
        new_version="v1.1.0",
        local_dir=None,
    )
    assert local_rep.old_path == "github.com/acme/shared"
    assert local_rep.local_dir == (tmp_path / "libs" / "shared").resolve()
    assert sub_rep.local_dir == (tmp_path / "libs" / "shared" / "sub").resolve()

    with pytest.raises(Exception):
        info.module_path = "other"  # type: ignore[misc]


def test_parse_go_mod_windows_paths_and_sandbox_containment(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    sub_mod_dir = repo / "services" / "api"
    shared_dir = repo / "shared" / "pkg"
    outside_dir = tmp_path / "outside"
    sub_mod_dir.mkdir(parents=True)
    shared_dir.mkdir(parents=True)
    outside_dir.mkdir(parents=True)

    mod_file = sub_mod_dir / "go.mod"
    mod_file.write_text(
        "module example.com/repo/api\n"
        "go 1.22\n"
        "replace (\n"
        r"    example.com/shared => ..\..\shared\pkg"
        "\n"
        r"    example.com/escaped => ..\..\..\outside"
        "\n"
        f"    example.com/abs_outside => `{outside_dir}`\n"
        ")\n",
        encoding="utf-8",
    )

    info = parse_go_mod(mod_file, target_root=repo)
    assert info is not None
    assert len(info.replaces) == 3
    inside_rep, rel_escape_rep, abs_escape_rep = info.replaces
    assert inside_rep.local_dir == shared_dir.resolve()
    assert rel_escape_rep.local_dir is None
    assert abs_escape_rep.local_dir is None


def test_parse_go_mod_missing_empty_malformed_size_guard_and_no_subprocess(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _forbid(*args: object, **kwargs: object) -> None:
        raise AssertionError("subprocess must never be invoked during static go.mod parsing")

    monkeypatch.setattr(subprocess, "run", _forbid)
    monkeypatch.setattr(subprocess, "Popen", _forbid)

    assert parse_go_mod(tmp_path / "missing.mod", target_root=tmp_path) is None
    assert parse_go_mod_content("", target_root=tmp_path) is None
    assert parse_go_mod_content("// comment only\nrequire foo v1.0.0\n") is None

    empty_mod = tmp_path / "empty.mod"
    empty_mod.write_text("   \n", encoding="utf-8")
    assert parse_go_mod(empty_mod, target_root=tmp_path) is None

    big_mod = tmp_path / "big.mod"
    big_mod.write_text("module example.com/big\n" + ("// pad\n" * 100), encoding="utf-8")
    assert parse_go_mod(big_mod, target_root=tmp_path, max_file_bytes=64) is None

    # Latin-1 fallback & outside target_root rejection
    outside_mod = tmp_path / "outside.mod"
    outside_mod.write_bytes(b"module example.com/latin1\n// \xe9\n")
    inner_root = tmp_path / "inner"
    inner_root.mkdir()
    assert parse_go_mod(outside_mod, target_root=inner_root) is None
    parsed_latin1 = parse_go_mod(outside_mod, target_root=tmp_path)
    assert parsed_latin1 is not None
    assert parsed_latin1.module_path == "example.com/latin1"


# ---------------------------------------------------------------------------
# 2. ModuleResolver Go Package & DependencyGraph Tests
# ---------------------------------------------------------------------------


def test_module_resolver_go_mod_auto_discovery_and_multi_file_package(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text(
        "module example.com/app\n"
        "go 1.22\n"
        "require (\n"
        "    github.com/gin-gonic/gin v1.10.0\n"
        "    github.com/pkg/errors/v2 v2.1.0 // indirect\n"
        ")\n"
        "replace example.com/shared => ./libs/shared\n"
        "replace example.com/escaped => ../outside\n"
        "replace example.com/forked v1.0.0 => example.com/upstream v1.2.0\n",
        encoding="utf-8",
    )
    # Excluded vendor go.mod must be ignored during auto-discovery
    vendor_dir = tmp_path / "vendor" / "example.com" / "v"
    vendor_dir.mkdir(parents=True)
    (vendor_dir / "go.mod").write_text("module example.com/v\n", encoding="utf-8")

    cmd_dir = tmp_path / "cmd" / "app"
    store_dir = tmp_path / "internal" / "store"
    shared_dir = tmp_path / "libs" / "shared" / "sub"
    test_only_dir = tmp_path / "internal" / "testonly"
    for d in (cmd_dir, store_dir, shared_dir, test_only_dir):
        d.mkdir(parents=True)

    main_go = cmd_dir / "main.go"
    main_go.write_text(
        "package main\n"
        "import (\n"
        '    "fmt"\n'
        '    "C"\n'
        '    "example.com/app/internal/store"\n'
        '    "example.com/shared/sub"\n'
        '    "example.com/escaped"\n'
        '    "example.com/forked"\n'
        '    "github.com/gin-gonic/gin"\n'
        '    "github.com/pkg/errors/v2/stack"\n'
        '    "example.com/app/internal/missing"\n'
        '    "./localrel"\n'
        '    "../../../outside"\n'
        ")\n",
        encoding="utf-8",
    )
    repo_go = store_dir / "repo.go"
    repo_go.write_text("package store\nfunc Load() {}\n", encoding="utf-8")
    pool_go = store_dir / "pool.go"
    pool_go.write_text("package store\nfunc Connect() {}\n", encoding="utf-8")
    store_test_go = store_dir / "repo_test.go"
    store_test_go.write_text("package store\nfunc TestLoad() {}\n", encoding="utf-8")
    shared_go = shared_dir / "util.go"
    shared_go.write_text("package sub\nfunc Ping() {}\n", encoding="utf-8")
    only_test_go = test_only_dir / "helper_test.go"
    only_test_go.write_text("package testonly\n", encoding="utf-8")

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, _, _ = _extract_go_files(
        extractor,
        [
            (main_go, "example.com/app/cmd/app"),
            (repo_go, "example.com/app/internal/store"),
            (pool_go, "example.com/app/internal/store"),
            (store_test_go, "example.com/app/internal/store"),
            (shared_go, "example.com/shared/sub"),
            (only_test_go, "example.com/app/internal/testonly"),
        ],
    )

    resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    assert isinstance(resolver.go_mod_info, GoModInfo)
    assert resolver.go_mod_info.module_path == "example.com/app"

    # Multi-file package resolution prioritizes non-_test.go deterministically
    pkg_files = resolver.resolve_go_package_files(
        "example.com/app/internal/store", source_file=main_go
    )
    assert pkg_files == (pool_go.resolve(), repo_go.resolve(), store_test_go.resolve())
    assert resolver.resolve_go_package_files(
        "example.com/app/internal/testonly", source_file=main_go
    ) == (only_test_go.resolve(),)

    resolved_by_imp = {
        dep.imported_symbol: resolver.resolve_import(dep) for dep in deps_by_file[main_go]
    }

    assert resolved_by_imp["fmt"].is_internal is False
    assert "standard library" in resolved_by_imp["fmt"].resolution_note
    assert resolved_by_imp["C"].is_internal is False
    assert "cgo" in resolved_by_imp["C"].resolution_note

    internal_res = resolved_by_imp["example.com/app/internal/store"]
    assert internal_res.is_internal is True
    assert internal_res.target_file == pool_go.resolve()
    assert internal_res.target_symbol is not None
    assert internal_res.target_symbol.kind == SymbolKind.MODULE

    replace_res = resolved_by_imp["example.com/shared/sub"]
    assert replace_res.is_internal is True
    assert replace_res.target_file == shared_go.resolve()

    assert resolved_by_imp["example.com/escaped"].is_internal is False
    assert "sandbox" in resolved_by_imp["example.com/escaped"].resolution_note
    assert resolved_by_imp["example.com/forked"].is_internal is False
    assert "v1.2.0" in resolved_by_imp["example.com/forked"].resolution_note

    gin_res = resolved_by_imp["github.com/gin-gonic/gin"]
    assert gin_res.is_internal is False
    assert "v1.10.0" in gin_res.resolution_note

    v2_res = resolved_by_imp["github.com/pkg/errors/v2/stack"]
    assert v2_res.is_internal is False
    assert "v2.1.0" in v2_res.resolution_note
    assert "indirect" in v2_res.resolution_note

    assert resolved_by_imp["example.com/app/internal/missing"].is_internal is False
    assert resolved_by_imp["example.com/app/internal/missing"].target_file is None
    assert resolved_by_imp["./localrel"].is_internal is True
    assert resolved_by_imp["./localrel"].target_file is None
    assert resolved_by_imp["../../../outside"].is_internal is False
    assert resolved_by_imp["../../../outside"].target_file is None


def test_module_resolver_go_circular_and_relative_imports_with_dependency_graph(
    tmp_path: Path,
) -> None:
    (tmp_path / "go.mod").write_text("module example.com/cyc\ngo 1.22\n", encoding="utf-8")
    pkg_a = tmp_path / "pkg" / "a"
    pkg_b = tmp_path / "pkg" / "b"
    pkg_a.mkdir(parents=True)
    pkg_b.mkdir(parents=True)

    a_go = pkg_a / "a.go"
    a_go.write_text('package a\nimport "example.com/cyc/pkg/b"\nfunc A() { b.B() }\n', encoding="utf-8")
    b_go = pkg_b / "b.go"
    b_go.write_text('package b\nimport "../a"\nfunc B() { a.A() }\n', encoding="utf-8")

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, _, _ = _extract_go_files(
        extractor,
        [(a_go, "example.com/cyc/pkg/a"), (b_go, "example.com/cyc/pkg/b")],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    dep_graph = DependencyGraph.build_from_dependencies(
        dependencies_by_file=deps_by_file,
        module_resolver=mod_resolver,
    )

    cycles = dep_graph.find_cycles()
    assert len(cycles) == 1
    assert {str(a_go.resolve()), str(b_go.resolve())} == set(cycles[0])
    impact = dep_graph.get_dependency_impact(a_go)
    assert b_go.resolve() in impact


# ---------------------------------------------------------------------------
# 3. CallResolver Go Tests
# ---------------------------------------------------------------------------


def test_go_import_local_names_version_suffix_alias_dot_blank_and_pkg_mismatch(
    tmp_path: Path,
) -> None:
    (tmp_path / "go.mod").write_text("module example.com/names\ngo 1.22\n", encoding="utf-8")
    dir_mismatch = tmp_path / "internal" / "customdir"
    dir_v2 = tmp_path / "internal" / "sdk" / "v2"
    dir_v1 = tmp_path / "internal" / "api" / "v1"
    dir_dot = tmp_path / "internal" / "dotpkg"
    dir_blank = tmp_path / "internal" / "blankpkg"
    app_dir = tmp_path / "cmd"
    for d in (dir_mismatch, dir_v2, dir_v1, dir_dot, dir_blank, app_dir):
        d.mkdir(parents=True)

    mismatch_go = dir_mismatch / "impl.go"
    mismatch_go.write_text("package renamed\nfunc Run() {}\n", encoding="utf-8")
    v2_go = dir_v2 / "sdk.go"
    v2_go.write_text("package sdk\nfunc CallV2() {}\n", encoding="utf-8")
    v1_go = dir_v1 / "v1.go"
    v1_go.write_text("package v1\nfunc CallV1() {}\n", encoding="utf-8")
    dot_go = dir_dot / "dot.go"
    dot_go.write_text("package dotpkg\nfunc DotHelper() {}\n", encoding="utf-8")
    blank_go = dir_blank / "init.go"
    blank_go.write_text("package blankpkg\nfunc Unused() {}\n", encoding="utf-8")

    main_go = app_dir / "main.go"
    main_go.write_text(
        "package main\n"
        "import (\n"
        '    "example.com/names/internal/customdir"\n'
        '    "example.com/names/internal/sdk/v2"\n'
        '    "example.com/names/internal/api/v1"\n'
        '    aliased "github.com/acme/client/v3"\n'
        '    . "example.com/names/internal/dotpkg"\n'
        '    _ "example.com/names/internal/blankpkg"\n'
        '    "github.com/foo/bar/v10"\n'
        ")\n"
        "func main() {\n"
        "    renamed.Run()\n"
        "    sdk.CallV2()\n"
        "    v1.CallV1()\n"
        "    aliased.Do()\n"
        "    bar.Ext()\n"
        "    DotHelper()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (mismatch_go, "example.com/names/internal/customdir"),
            (v2_go, "example.com/names/internal/sdk/v2"),
            (v1_go, "example.com/names/internal/api/v1"),
            (dot_go, "example.com/names/internal/dotpkg"),
            (blank_go, "example.com/names/internal/blankpkg"),
            (main_go, "example.com/names/cmd"),
        ],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    file_imports = call_resolver._get_file_imports(main_go)
    assert "renamed" in file_imports
    assert "sdk" in file_imports
    assert "v1" in file_imports
    assert "aliased" in file_imports
    assert "bar" in file_imports
    assert "." not in file_imports
    assert "_" not in file_imports

    results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[main_go]}
    assert results["renamed.Run"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["renamed.Run"].target_file == mismatch_go.resolve()
    assert results["sdk.CallV2"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["v1.CallV1"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["aliased.Do"].status == CallResolutionStatus.RESOLVED_EXTERNAL
    assert results["aliased.Do"].target_fqn == "github.com/acme/client/v3.Do"
    assert results["bar.Ext"].status == CallResolutionStatus.RESOLVED_EXTERNAL
    assert results["bar.Ext"].target_fqn == "github.com/foo/bar/v10.Ext"
    assert results["DotHelper"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["DotHelper"].target_file == dot_go.resolve()


def test_go_same_file_same_package_and_test_package_visibility(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/pkgvis\ngo 1.22\n", encoding="utf-8")
    store_dir = tmp_path / "store"
    store_dir.mkdir()

    a_go = store_dir / "a.go"
    a_go.write_text(
        "package store\n"
        "func localHelper() {}\n"
        "func Recurse(n int) int {\n"
        "    if n <= 0 { return 0 }\n"
        "    localHelper()\n"
        "    siblingUnexported()\n"
        "    return Recurse(n - 1)\n"
        "}\n",
        encoding="utf-8",
    )
    b_go = store_dir / "b.go"
    b_go.write_text("package store\nfunc siblingUnexported() {}\n", encoding="utf-8")

    # Internal test file (`package store`) CAN see unexported sibling functions
    int_test_go = store_dir / "a_test.go"
    int_test_go.write_text(
        "package store\n"
        "func TestInternal() {\n"
        "    siblingUnexported()\n"
        "}\n",
        encoding="utf-8",
    )

    # External test package (`package store_test`) CANNOT implicitly see `package store` symbols
    ext_test_go = store_dir / "a_ext_test.go"
    ext_test_go.write_text(
        "package store_test\n"
        'import "example.com/pkgvis/store"\n'
        "func TestExternal() {\n"
        "    siblingUnexported()\n"
        "    store.Recurse(1)\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (a_go, "example.com/pkgvis/store"),
            (b_go, "example.com/pkgvis/store"),
            (int_test_go, "example.com/pkgvis/store"),
            (ext_test_go, "example.com/pkgvis/store"),
        ],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    a_results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[a_go]}
    assert a_results["localHelper"].status == CallResolutionStatus.RESOLVED_LOCAL
    assert a_results["Recurse"].status == CallResolutionStatus.RESOLVED_LOCAL
    assert a_results["siblingUnexported"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert a_results["siblingUnexported"].target_file == b_go.resolve()

    int_test_res = call_resolver.resolve_call(calls_by_file[int_test_go][0])
    assert int_test_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert int_test_res.target_file == b_go.resolve()

    ext_results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[ext_test_go]}
    assert ext_results["siblingUnexported"].status == CallResolutionStatus.UNRESOLVED
    assert ext_results["store.Recurse"].status == CallResolutionStatus.RESOLVED_INTERNAL


def test_go_cross_package_unexported_and_dot_import_ambiguity(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/dot\ngo 1.22\n", encoding="utf-8")
    p1_dir = tmp_path / "p1"
    p2_dir = tmp_path / "p2"
    p3_dir = tmp_path / "p3"
    caller_dir = tmp_path / "caller"
    for d in (p1_dir, p2_dir, p3_dir, caller_dir):
        d.mkdir()

    p1_go = p1_dir / "p1.go"
    p1_go.write_text(
        "package p1\nfunc Shared() {}\nfunc secret() {}\nfunc OnlyInP1() {}\n",
        encoding="utf-8",
    )
    p2_go = p2_dir / "p2.go"
    p2_go.write_text("package p2\nfunc Shared() {}\nfunc Unimported() {}\n", encoding="utf-8")
    p3_go = p3_dir / "p3.go"
    p3_go.write_text("package p3\nfunc Unimported() {}\n", encoding="utf-8")

    caller_go = caller_dir / "main.go"
    caller_go.write_text(
        "package main\n"
        "import (\n"
        '    . "example.com/dot/p1"\n'
        '    . "example.com/dot/p2"\n'
        '    alias1 "example.com/dot/p1"\n'
        '    . "github.com/ext/dotext"\n'
        ")\n"
        "func run() {\n"
        "    Shared()\n"
        "    secret()\n"
        "    alias1.secret()\n"
        "    Unimported()\n"
        "    OnlyInP1()\n"
        "    ExtOnly()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (p1_go, "example.com/dot/p1"),
            (p2_go, "example.com/dot/p2"),
            (p3_go, "example.com/dot/p3"),
            (caller_go, "example.com/dot/caller"),
        ],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[caller_go]}
    assert results["Shared"].status == CallResolutionStatus.AMBIGUOUS
    assert len(results["Shared"].candidate_symbols) == 2
    assert results["secret"].status == CallResolutionStatus.UNRESOLVED
    assert results["alias1.secret"].status == CallResolutionStatus.UNRESOLVED
    assert results["Unimported"].status == CallResolutionStatus.AMBIGUOUS
    # Both internal p1.OnlyInP1 and external dot-import could theoretically provide OnlyInP1
    assert results["OnlyInP1"].status == CallResolutionStatus.AMBIGUOUS
    assert results["ExtOnly"].status == CallResolutionStatus.RESOLVED_EXTERNAL
    assert results["ExtOnly"].target_fqn == "github.com/ext/dotext.ExtOnly"


def test_go_receiver_interface_shadowing_and_package_var_calls(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/svc\ngo 1.22\n", encoding="utf-8")
    repo_dir = tmp_path / "repo"
    app_dir = tmp_path / "app"
    repo_dir.mkdir()
    app_dir.mkdir()

    repo_go = repo_dir / "repo.go"
    repo_go.write_text(
        "package repo\n"
        "type Store interface {\n"
        "    Save(id string) error\n"
        "    internalOp()\n"
        "}\n"
        "type CustomFmt struct{}\n"
        "func (f CustomFmt) Print() {}\n"
        "var DefaultStore Store\n",
        encoding="utf-8",
    )

    svc_go = app_dir / "service.go"
    svc_go.write_text(
        "package app\n"
        "import (\n"
        '    "fmt"\n'
        '    "net/http"\n'
        '    "example.com/svc/repo"\n'
        ")\n"
        "type Service struct {\n"
        "    store repo.Store\n"
        "}\n"
        "func (s *Service) helper() {}\n"
        "func (s *Service) Run(c *http.Client, st repo.Store, fmt repo.CustomFmt, cb func()) {\n"
        "    s.helper()\n"
        "    other.helper()\n"
        "    c.Do()\n"
        "    st.Save(\"1\")\n"
        "    st.internalOp()\n"
        "    fmt.Print()\n"
        "    cb()\n"
        "    repo.DefaultStore.Save(\"2\")\n"
        "    s.store.Save(\"3\")\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(repo_go, "example.com/svc/repo"), (svc_go, "example.com/svc/app")],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[svc_go]}

    assert results["s.helper"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert results["s.helper"].target_fqn == "example.com/svc/app.Service.helper"

    assert results["other.helper"].status == CallResolutionStatus.UNRESOLVED

    assert results["c.Do"].status == CallResolutionStatus.RESOLVED_EXTERNAL
    assert results["c.Do"].target_fqn == "net/http.Client.Do"

    assert results["st.Save"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["st.Save"].target_fqn == "example.com/svc/repo.Store.Save"

    # Unexported interface method cannot be called across packages
    assert results["st.internalOp"].status == CallResolutionStatus.UNRESOLVED

    # Parameter `fmt repo.CustomFmt` shadows `import "fmt"`
    assert results["fmt.Print"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["fmt.Print"].target_fqn == "example.com/svc/repo.CustomFmt.Print"

    # Callable parameter stays UNRESOLVED
    assert results["cb"].status == CallResolutionStatus.UNRESOLVED

    # Exported package variable typed as interface resolves method
    assert results["repo.DefaultStore.Save"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert results["repo.DefaultStore.Save"].target_fqn == "example.com/svc/repo.Store.Save"

    # Non-embedded struct field chain stays UNRESOLVED
    assert results["s.store.Save"].status == CallResolutionStatus.UNRESOLVED


def test_go_embedded_promotion_diamond_cycles_and_type_alias_vs_type_def(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/emb\ngo 1.22\n", encoding="utf-8")
    emb_go = tmp_path / "types.go"
    emb_go.write_text(
        "package main\n"
        'import "sync"\n'
        "type Base struct{}\n"
        "func (b *Base) Ping() {}\n"
        "func (b *Base) Shadowed() {}\n"
        "type Left struct{}\n"
        "func (l *Left) Collide() {}\n"
        "type Right struct{}\n"
        "func (r *Right) Collide() {}\n"
        "type Child struct {\n"
        "    Base\n"
        "    Left\n"
        "    Right\n"
        "    sync.Mutex\n"
        "}\n"
        "func (c *Child) Shadowed() {}\n"
        "type AliasChild = Child\n"
        "type DefinedChild Child\n"
        "type CycA struct { *CycB }\n"
        "type CycB struct { *CycA }\n"
        "func use(c *Child, a *AliasChild, d *DefinedChild, cyc *CycA) {\n"
        "    c.Ping()\n"
        "    c.Shadowed()\n"
        "    c.Base.Ping()\n"
        "    c.Collide()\n"
        "    c.Lock()\n"
        "    a.Ping()\n"
        "    d.Ping()\n"
        "    cyc.Missing()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(emb_go, "example.com/emb")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    results = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[emb_go]}

    # Promoted from Base
    assert results["c.Ping"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert results["c.Ping"].target_fqn == "example.com/emb.Base.Ping"

    # Shallowest depth (Child.Shadowed overrides Base.Shadowed)
    assert results["c.Shadowed"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert results["c.Shadowed"].target_fqn == "example.com/emb.Child.Shadowed"

    # Explicit embedded field selector
    assert results["c.Base.Ping"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert results["c.Base.Ping"].target_fqn == "example.com/emb.Base.Ping"

    # Diamond ambiguity at depth 1
    assert results["c.Collide"].status == CallResolutionStatus.AMBIGUOUS
    assert len(results["c.Collide"].candidate_symbols) == 2

    # External embedded struct method
    assert results["c.Lock"].status == CallResolutionStatus.RESOLVED_EXTERNAL
    assert results["c.Lock"].target_fqn == "sync.Mutex.Lock"

    # type_alias promotes; type_def does NOT
    assert results["a.Ping"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert results["a.Ping"].target_fqn == "example.com/emb.Base.Ping"
    assert results["d.Ping"].status == CallResolutionStatus.UNRESOLVED

    # Cyclic embedding terminates cleanly
    assert results["cyc.Missing"].status == CallResolutionStatus.UNRESOLVED


def test_go_goroutine_defer_iife_builtins_and_unresolvable_boundaries(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/ctrl\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "type Worker struct{}\n"
        "func (w *Worker) step() {}\n"
        "func getWorker() *Worker { return &Worker{} }\n"
        "func getFn() func() { return func() {} }\n"
        "func Run() {}\n"
        "func inner() *Worker { return &Worker{} }\n"
        "func (w *Worker) Execute() {\n"
        "    go w.step()\n"
        "    defer func() {\n"
        "        w.step()\n"
        "    }()\n"
        "    localFn := func() {}\n"
        "    localFn()\n"
        "    s := make([]int, 0)\n"
        "    _ = append(s, len(s))\n"
        "    _ = int(1)\n"
        "    localVar := getWorker()\n"
        "    localVar.step()\n"
        "    getWorker().step()\n"
        "    getFn()()\n"
        "    Run()\n"
        "    inner().Run()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/ctrl")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved_calls = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    # Find specific calls
    w_step_calls = [r for r in resolved_calls if r.call.callee_name == "w.step"]
    assert len(w_step_calls) == 2
    assert all(r.status == CallResolutionStatus.RESOLVED_CLASS_METHOD for r in w_step_calls)

    iife_calls = [r for r in resolved_calls if r.call.callee_name.startswith("<func_literal>@")]
    assert len(iife_calls) == 1
    assert iife_calls[0].status == CallResolutionStatus.RESOLVED_LOCAL

    local_fn_calls = [r for r in resolved_calls if r.call.callee_name == "localFn"]
    assert len(local_fn_calls) == 1
    assert local_fn_calls[0].status == CallResolutionStatus.RESOLVED_LOCAL

    for builtin_name in ("make", "append", "len", "int"):
        matches = [r for r in resolved_calls if r.call.callee_name == builtin_name]
        assert len(matches) == 1
        assert matches[0].status == CallResolutionStatus.RESOLVED_EXTERNAL
        assert matches[0].target_fqn == f"builtin.{builtin_name}"

    local_var_calls = [r for r in resolved_calls if r.call.callee_name == "localVar.step"]
    assert len(local_var_calls) == 1
    assert local_var_calls[0].status == CallResolutionStatus.UNRESOLVED

    chained_step = [r for r in resolved_calls if r.call.callee_name == "step"]
    assert len(chained_step) == 1
    assert chained_step[0].status == CallResolutionStatus.UNRESOLVED

    returned_callable = [r for r in resolved_calls if r.call.callee_name == "<returned_callable>"]
    assert len(returned_callable) == 1
    assert returned_callable[0].status == CallResolutionStatus.UNRESOLVED

    run_calls = [r for r in resolved_calls if r.call.callee_name == "Run"]
    assert len(run_calls) == 2
    direct_run = [r for r in run_calls if r.call.call_snippet == "Run()"][0]
    chained_run = [r for r in run_calls if r.call.call_snippet == "inner().Run()"][0]
    assert direct_run.status == CallResolutionStatus.RESOLVED_LOCAL
    assert chained_run.status == CallResolutionStatus.UNRESOLVED


# ---------------------------------------------------------------------------
# 4. End-to-End ProjectKnowledgeGraph & Python/TS Non-Regression Tests
# ---------------------------------------------------------------------------


def test_go_project_knowledge_graph_end_to_end_and_determinism(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/e2e\ngo 1.22\n", encoding="utf-8")
    cmd_dir = tmp_path / "cmd"
    svc_dir = tmp_path / "service"
    cmd_dir.mkdir()
    svc_dir.mkdir()

    handler_go = cmd_dir / "main.go"
    handler_go.write_text(
        "package main\n"
        'import "example.com/e2e/service"\n'
        "func HandleRequest() {\n"
        "    service.Process()\n"
        "}\n",
        encoding="utf-8",
    )
    svc_go = svc_dir / "proc.go"
    svc_go.write_text(
        "package service\n"
        'import "fmt"\n'
        "func Process() {\n"
        "    audit()\n"
        '    fmt.Println("ok")\n'
        "}\n",
        encoding="utf-8",
    )
    audit_go = svc_dir / "audit.go"
    audit_go.write_text("package service\nfunc audit() {}\n", encoding="utf-8")

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (handler_go, "example.com/e2e/cmd"),
            (svc_go, "example.com/e2e/service"),
            (audit_go, "example.com/e2e/service"),
        ],
    )

    pkg1 = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_by_fqn,
        dependencies_by_file=deps_by_file,
        calls_by_file=calls_by_file,
    )
    pkg2 = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_by_fqn,
        dependencies_by_file=deps_by_file,
        calls_by_file=calls_by_file,
    )

    # Service package has audit.go and proc.go; audit.go is alphabetically first representative
    assert pkg1.get_file_dependencies(handler_go) == {audit_go.resolve()}
    assert pkg1.get_file_dependents(audit_go) == {handler_go.resolve()}
    assert handler_go.resolve() in pkg1.get_dependency_impact(audit_go)

    callees = {n.identifier for n in pkg1.call_graph.get_callees("example.com/e2e/cmd.HandleRequest")}
    assert "example.com/e2e/service.Process" in callees
    svc_callees = {n.identifier for n in pkg1.call_graph.get_callees("example.com/e2e/service.Process")}
    assert "example.com/e2e/service.audit" in svc_callees
    assert "fmt.Println" in svc_callees

    flows = pkg1.trace_flow("example.com/e2e/cmd.HandleRequest")
    assert any("example.com/e2e/service.audit" in f.call_stack for f in flows)

    # Deterministic across repeated builds
    assert [
        n.identifier for n in pkg1.call_graph.get_callees("example.com/e2e/cmd.HandleRequest")
    ] == [
        n.identifier for n in pkg2.call_graph.get_callees("example.com/e2e/cmd.HandleRequest")
    ]


def test_python_and_ts_resolution_preserved_alongside_go_mod(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/polyglot\ngo 1.22\n", encoding="utf-8")

    py_utils = tmp_path / "py_utils.py"
    py_utils.write_text("def greet() -> str:\n    return 'hi'\n", encoding="utf-8")
    py_app = tmp_path / "py_app.py"
    py_app.write_text("from py_utils import greet\ndef run():\n    return greet()\n", encoding="utf-8")

    ts_lib = tmp_path / "ts_lib.ts"
    ts_lib.write_text("export function ping(): number { return 1; }\n", encoding="utf-8")
    ts_app = tmp_path / "ts_app.ts"
    ts_app.write_text(
        "import { ping } from './ts_lib';\nexport function start() { return ping(); }\n",
        encoding="utf-8",
    )

    py_ext = PythonSymbolExtractor()
    ts_ext = TypeScriptSymbolExtractor()
    p1 = py_ext.extract_file(py_utils, module_prefix="py_utils")
    p2 = py_ext.extract_file(py_app, module_prefix="py_app")
    t1 = ts_ext.extract_file(ts_lib, module_prefix="ts_lib")
    t2 = ts_ext.extract_file(ts_app, module_prefix="ts_app")

    all_syms = list(p1.symbols) + list(p2.symbols) + list(t1.symbols) + list(t2.symbols)
    deps_map = {
        py_utils: p1.dependencies,
        py_app: p2.dependencies,
        ts_lib: t1.dependencies,
        ts_app: t2.dependencies,
    }

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_syms)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=all_syms,
        file_dependencies=deps_map,
    )

    py_res = call_resolver.resolve_call(p2.calls[0])
    assert py_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert py_res.target_fqn == "py_utils.greet"

    ts_imp = mod_resolver.resolve_import(t2.dependencies[0])
    assert ts_imp.is_internal is True
    assert ts_imp.target_file == ts_lib.resolve()


def test_go_generics_interface_embedding_unnamed_receiver_and_nested_gomod(
    tmp_path: Path,
) -> None:
    # Monorepo: root go.mod + nested service/go.mod with replace overriding module subpath
    (tmp_path / "go.mod").write_text("module example.com/root\ngo 1.22\n", encoding="utf-8")
    nested = tmp_path / "services" / "worker"
    override_dir = nested / "local_override"
    nested.mkdir(parents=True)
    override_dir.mkdir(parents=True)

    (nested / "go.mod").write_text(
        "module example.com/worker\n"
        "go 1.22\n"
        "replace example.com/worker/sub => ./local_override\n",
        encoding="utf-8",
    )
    override_go = override_dir / "ov.go"
    override_go.write_text("package sub\nfunc OverrideFn() {}\n", encoding="utf-8")

    worker_go = nested / "worker.go"
    worker_go.write_text(
        "package worker\n"
        'import "example.com/worker/sub"\n'
        "type Reader interface { Read() }\n"
        "type Writer interface { Write() }\n"
        "type ReadWriter interface {\n"
        "    Reader\n"
        "    Writer\n"
        "}\n"
        "type Box[T any] struct{}\n"
        "func (b *Box[T]) Get() {}\n"
        "func (b*Box[T]) Touch() { b.Get() }\n"
        "func (Reader) Unnamed() { Reader.Read() }\n"
        "func Use(rw ReadWriter, b *Box[int]) {\n"
        "    rw.Read()\n"
        "    rw.Write()\n"
        "    b.Get()\n"
        "    sub.OverrideFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (override_go, "example.com/worker/sub"),
            (worker_go, "example.com/worker"),
        ],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[worker_go]]
    by_callee = {r.call.callee_name: r for r in resolved}

    assert by_callee["rw.Read"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert by_callee["rw.Read"].target_fqn == "example.com/worker.Reader.Read"
    assert by_callee["rw.Write"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert by_callee["rw.Write"].target_fqn == "example.com/worker.Writer.Write"
    assert by_callee["b.Get"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert by_callee["b.Get"].target_fqn == "example.com/worker.Box.Get"
    assert by_callee["sub.OverrideFn"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert by_callee["sub.OverrideFn"].target_file == override_go.resolve()
    # Unnamed receiver `(Reader)` must NOT bind identifier `Reader`
    assert by_callee["Reader.Read"].status == CallResolutionStatus.UNRESOLVED


# ---------------------------------------------------------------------------
# 5. Regression Tests for Challenger Findings (M2 Iteration 2)
# ---------------------------------------------------------------------------


def test_go_alphabetical_module_fqn_overwrite_test_isolation_and_custom_pkg_name(
    tmp_path: Path,
) -> None:
    (tmp_path / "go.mod").write_text("module example.com/p3a\ngo 1.22\n", encoding="utf-8")
    foo_dir = tmp_path / "foo"
    custom_dir = tmp_path / "dir"
    caller_dir = tmp_path / "caller"
    for d in (foo_dir, custom_dir, caller_dir):
        d.mkdir()

    # Case A: alphabetical a_ext_test.go extracted before b_prod.go
    a_ext_test = foo_dir / "a_ext_test.go"
    a_ext_test.write_text(
        "package foo_test\n"
        "func TestExternalNoImport() {\n"
        "    secret()\n"
        "}\n",
        encoding="utf-8",
    )
    b_prod = foo_dir / "b_prod.go"
    b_prod.write_text(
        "package foo\n"
        "type S struct{}\n"
        "func (s *S) unexportedMethod() {}\n"
        "func secret() {}\n",
        encoding="utf-8",
    )

    # Case B: multiple foo_test files + internal test file in same dir
    foo_int_test = foo_dir / "c_internal_test.go"
    foo_int_test.write_text(
        "package foo\n"
        "func TestInternal(s *S) {\n"
        "    secret()\n"
        "    extTestOnly()\n"
        "}\n",
        encoding="utf-8",
    )
    foo_ext_2 = foo_dir / "d_ext_test.go"
    foo_ext_2.write_text(
        "package foo_test\n"
        "func extTestOnly() {}\n"
        "func TestExtCalls(s *S) {\n"
        "    secret()\n"
        "    s.unexportedMethod()\n"
        "}\n",
        encoding="utf-8",
    )
    foo_ext_3 = foo_dir / "e_dot_test.go"
    foo_ext_3.write_text(
        "package foo_test\n"
        "func TestPeerExt() {\n"
        "    extTestOnly()\n"
        "}\n",
        encoding="utf-8",
    )

    # Case C: custom package name in dir/a.go overwritten by dir/z_ext_test.go
    custom_a = custom_dir / "a.go"
    custom_a.write_text("package custompkg\nfunc Exported() {}\n", encoding="utf-8")
    custom_z_test = custom_dir / "z_ext_test.go"
    custom_z_test.write_text("package custompkg_test\nfunc TestZ() {}\n", encoding="utf-8")
    caller_main = caller_dir / "main.go"
    caller_main.write_text(
        "package main\n"
        'import "example.com/p3a/dir"\n'
        "func Run() {\n"
        "    custompkg.Exported()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    files_with_prefixes = [
        (p, f"example.com/p3a/{p.parent.name}")
        for p in sorted(
            [
                a_ext_test,
                b_prod,
                foo_int_test,
                foo_ext_2,
                foo_ext_3,
                custom_a,
                custom_z_test,
                caller_main,
            ],
            key=lambda x: str(x),
        )
    ]
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, files_with_prefixes
    )

    pkg = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_by_fqn,
        dependencies_by_file=deps_by_file,
        calls_by_file=calls_by_file,
    )
    ext_callees = {
        n.identifier
        for n in pkg.call_graph.get_callees("example.com/p3a/foo.TestExternalNoImport")
    }
    assert "example.com/p3a/foo.secret" not in ext_callees

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    # Case A: foo_test does not leak package foo unexported symbols
    res_a = call_resolver.resolve_call(calls_by_file[a_ext_test][0])
    assert res_a.status == CallResolutionStatus.UNRESOLVED

    # Case B: internal test sees package foo secret(), NOT foo_test extTestOnly()
    int_by_callee = {
        c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[foo_int_test]
    }
    assert int_by_callee["secret"].status == CallResolutionStatus.RESOLVED_INTERNAL
    assert int_by_callee["secret"].target_file == b_prod.resolve()
    assert int_by_callee["extTestOnly"].status == CallResolutionStatus.UNRESOLVED

    # Case B2: foo_ext_2 cannot see secret() or unexportedMethod(), but e_dot_test sees extTestOnly()
    ext2_by_callee = {
        c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[foo_ext_2]
    }
    assert ext2_by_callee["secret"].status == CallResolutionStatus.UNRESOLVED
    assert ext2_by_callee["s.unexportedMethod"].status == CallResolutionStatus.UNRESOLVED

    ext3_res = call_resolver.resolve_call(calls_by_file[foo_ext_3][0])
    assert ext3_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert ext3_res.target_file == foo_ext_2.resolve()

    # Case C: custompkg.Exported() resolves even though z_ext_test.go overwrote a.go's MODULE FQN
    dir_imp = mod_resolver.resolve_import(deps_by_file[caller_main][0])
    assert dir_imp.is_internal is True
    assert dir_imp.target_file == custom_a.resolve()
    assert dir_imp.target_symbol is None

    caller_res = call_resolver.resolve_call(calls_by_file[caller_main][0])
    assert caller_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert caller_res.target_fqn == "example.com/p3a/dir.Exported"
    assert caller_res.target_file == custom_a.resolve()


def test_go_local_var_shadowing_import_and_same_file_func(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/p5\ngo 1.22\n", encoding="utf-8")
    svc_dir = tmp_path / "svc"
    svc_dir.mkdir()
    svc_go = svc_dir / "svc.go"
    svc_go.write_text("package svc\nfunc Run() {}\n", encoding="utf-8")

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/p5/svc"\n'
        "type Svc struct{}\n"
        "func (s *Svc) Ping() {}\n"
        "func getLocal() *Svc { return &Svc{} }\n"
        "func getFn() func() { return func() {} }\n"
        "func helper() {}\n"
        "func LocalVarShadowImport(ch chan<- int) {\n"
        "    svc := getLocal()\n"
        "    svc.Run()\n"
        "    _ = ch\n"
        "}\n"
        "func LocalVarShadowFunc() {\n"
        "    helper := getFn()\n"
        "    helper()\n"
        "    localFn := func() {}\n"
        "    localFn()\n"
        "}\n"
        "func ScopedBlockShadow(cond bool) {\n"
        "    if cond {\n"
        "        helper := getFn()\n"
        "        helper()\n"
        "    }\n"
        "    helper()\n"
        "}\n"
        "func ClosureCaptureShadow() {\n"
        "    helper := getFn()\n"
        "    cb := func() {\n"
        "        helper()\n"
        "    }\n"
        "    cb()\n"
        "}\n"
        "func InnerClosureDoesNotLeak() {\n"
        "    cb := func() {\n"
        "        helper := getFn()\n"
        "        helper()\n"
        "    }\n"
        "    cb()\n"
        "    helper()\n"
        "}\n"
        "func ParamShadowedInIf(svc *Svc, cond bool) {\n"
        "    svc.Ping()\n"
        "    if cond {\n"
        "        svc := getLocal()\n"
        "        svc.Ping()\n"
        "    }\n"
        "    svc.Ping()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(svc_go, "example.com/p5/svc"), (main_go, "example.com/p5")],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    svc_run = [r for r in resolved if r.call.callee_name == "svc.Run"]
    assert len(svc_run) == 1
    assert svc_run[0].status == CallResolutionStatus.UNRESOLVED

    shadow_helper = [
        r
        for r in resolved
        if r.call.caller_fqn == "example.com/p5.LocalVarShadowFunc"
        and r.call.callee_name == "helper"
    ]
    assert len(shadow_helper) == 1
    assert shadow_helper[0].status == CallResolutionStatus.UNRESOLVED

    local_fn = [
        r
        for r in resolved
        if r.call.caller_fqn == "example.com/p5.LocalVarShadowFunc"
        and r.call.callee_name == "localFn"
    ]
    assert len(local_fn) == 1
    assert local_fn[0].status == CallResolutionStatus.RESOLVED_LOCAL

    scoped_helpers = [
        r
        for r in resolved
        if r.call.caller_fqn == "example.com/p5.ScopedBlockShadow"
        and r.call.callee_name == "helper"
    ]
    assert len(scoped_helpers) == 2
    assert scoped_helpers[0].status == CallResolutionStatus.UNRESOLVED
    assert scoped_helpers[1].status == CallResolutionStatus.RESOLVED_LOCAL

    closure_captured = [
        r
        for r in resolved
        if r.call.caller_fqn.startswith("example.com/p5.ClosureCaptureShadow")
        and r.call.callee_name == "helper"
    ]
    assert len(closure_captured) == 1
    assert closure_captured[0].status == CallResolutionStatus.UNRESOLVED

    non_leak = [
        r
        for r in resolved
        if r.call.caller_fqn.startswith("example.com/p5.InnerClosureDoesNotLeak")
        and r.call.callee_name == "helper"
    ]
    assert len(non_leak) == 2
    assert non_leak[0].status == CallResolutionStatus.UNRESOLVED
    assert non_leak[1].status == CallResolutionStatus.RESOLVED_LOCAL

    param_pings = [
        r
        for r in resolved
        if r.call.caller_fqn == "example.com/p5.ParamShadowedInIf"
        and r.call.callee_name == "svc.Ping"
    ]
    assert len(param_pings) == 3
    assert param_pings[0].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert param_pings[1].status == CallResolutionStatus.UNRESOLVED
    assert param_pings[2].status == CallResolutionStatus.RESOLVED_CLASS_METHOD


def test_go_external_type_alias_direct_and_embedded_vs_type_def(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/extalias\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "sync"\n'
        "type MyMutex = sync.Mutex\n"
        "type ChainedMutex = MyMutex\n"
        "type MutexWrap struct {\n"
        "    MyMutex\n"
        "}\n"
        "type DefinedMutex sync.Mutex\n"
        "type DefinedWrap struct {\n"
        "    DefinedMutex\n"
        "}\n"
        "func Use(mm MyMutex, cm ChainedMutex, mw *MutexWrap, dm DefinedMutex, dw *DefinedWrap) {\n"
        "    mm.Lock()\n"
        "    cm.Lock()\n"
        "    mw.Lock()\n"
        "    mw.MyMutex.Lock()\n"
        "    dm.Lock()\n"
        "    dw.Lock()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/extalias")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    by_callee = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[main_go]}
    for resolved_name in ("mm.Lock", "cm.Lock", "mw.Lock", "mw.MyMutex.Lock"):
        assert by_callee[resolved_name].status == CallResolutionStatus.RESOLVED_EXTERNAL
        assert by_callee[resolved_name].target_fqn == "sync.Mutex.Lock"

    assert by_callee["dm.Lock"].status == CallResolutionStatus.UNRESOLVED
    assert by_callee["dw.Lock"].status == CallResolutionStatus.UNRESOLVED


def test_go_shared_base_diamond_embedding_ambiguous(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/diamond\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "sync"\n'
        "type Base struct{}\n"
        "func (b *Base) BaseOnly() {}\n"
        "type Left struct { Base }\n"
        "type Right struct { Base }\n"
        "type Diamond struct {\n"
        "    Left\n"
        "    Right\n"
        "}\n"
        "type OverrideLeft struct { Base }\n"
        "func (o *OverrideLeft) BaseOnly() {}\n"
        "type ShallowWins struct {\n"
        "    OverrideLeft\n"
        "    Right\n"
        "}\n"
        "type ExtLeft struct { sync.Mutex }\n"
        "type ExtRight struct { sync.Mutex }\n"
        "type ExtDiamond struct {\n"
        "    ExtLeft\n"
        "    ExtRight\n"
        "}\n"
        "func Use(d *Diamond, sw *ShallowWins, ed *ExtDiamond) {\n"
        "    d.BaseOnly()\n"
        "    sw.BaseOnly()\n"
        "    ed.Lock()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/diamond")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    by_callee = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[main_go]}
    assert by_callee["d.BaseOnly"].status == CallResolutionStatus.AMBIGUOUS
    assert by_callee["sw.BaseOnly"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert by_callee["sw.BaseOnly"].target_fqn == "example.com/diamond.OverrideLeft.BaseOnly"
    assert by_callee["ed.Lock"].status == CallResolutionStatus.AMBIGUOUS


def test_go_module_resolver_rejects_test_only_directory_as_importable_package(
    tmp_path: Path,
) -> None:
    (tmp_path / "go.mod").write_text("module example.com/testonly\ngo 1.22\n", encoding="utf-8")
    testonly_dir = tmp_path / "onlytest"
    rel_testonly_dir = tmp_path / "relonlytest"
    caller_dir = tmp_path / "caller"
    for d in (testonly_dir, rel_testonly_dir, caller_dir):
        d.mkdir()

    (testonly_dir / "only_test.go").write_text(
        "package onlytest\nfunc TestHelper() {}\n", encoding="utf-8"
    )
    (rel_testonly_dir / "rel_test.go").write_text(
        "package relonlytest\nfunc TestRel() {}\n", encoding="utf-8"
    )
    caller_go = caller_dir / "main.go"
    caller_go.write_text(
        "package main\n"
        "import (\n"
        '    "example.com/testonly/onlytest"\n'
        '    "../relonlytest"\n'
        ")\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    parsed_caller = extractor.extract_file(caller_go, module_prefix="example.com/testonly/caller")
    mod_resolver = ModuleResolver(target_root=tmp_path)

    res_by_imp = {
        dep.imported_symbol: mod_resolver.resolve_import(dep) for dep in parsed_caller.dependencies
    }
    for imp in ("example.com/testonly/onlytest", "../relonlytest"):
        res = res_by_imp[imp]
        assert res.is_internal is False
        assert res.target_file is None
        assert res.target_symbol is None
        assert "only test files" in res.resolution_note


# ---------------------------------------------------------------------------
# 6. Regression Tests for Challenger Findings (M2 Iteration 3)
# ---------------------------------------------------------------------------


def test_go_same_line_rhs_self_shadowing_and_multi_call_lines(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/rhs\ngo 1.22\n", encoding="utf-8")
    svc_dir = tmp_path / "svc"
    svc_dir.mkdir()
    svc_go = svc_dir / "svc.go"
    svc_go.write_text(
        "package svc\nfunc New() int { return 1 }\nfunc Run() {}\nfunc After() {}\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/rhs/svc"\n'
        "func getLocal() int { return 0 }\n"
        "func helper() int { return 1 }\n"
        "func SameLineRHS() {\n"
        "    svc := svc.New()\n"
        "    svc.Run()\n"
        "    helper := helper()\n"
        "    helper()\n"
        "}\n"
        "func MultiStmtSameLine() {\n"
        "    svc := svc.New(); svc.Run()\n"
        "}\n"
        "func SingleLineIfExit(cond bool) {\n"
        "    if cond { svc := getLocal(); _ = svc }; svc.After()\n"
        "}\n"
        "func VarSpecRHS() {\n"
        "    var svc = svc.New()\n"
        "    svc.After()\n"
        "}\n"
        "func RhsIifeSameLine() {\n"
        "    svc := func() int { svc.Run(); return 1 }(); svc.After()\n"
        "}\n"
        "func RecursiveClosureAndPostDecl() {\n"
        "    localFn := func() { localFn() }\n"
        "    localFn()\n"
        "    svc := getLocal()\n"
        "    cb := func() { svc.Run() }\n"
        "    cb()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(svc_go, "example.com/rhs/svc"), (main_go, "example.com/rhs")],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(fn_prefix: str, callee: str) -> list[CallResolutionStatus]:
        return [
            r.status
            for r in resolved
            if r.call.caller_fqn.startswith(f"example.com/rhs.{fn_prefix}")
            and r.call.callee_name == callee
        ]

    assert _for_caller("SameLineRHS", "svc.New") == [CallResolutionStatus.RESOLVED_INTERNAL]
    assert _for_caller("SameLineRHS", "svc.Run") == [CallResolutionStatus.UNRESOLVED]
    assert _for_caller("SameLineRHS", "helper") == [
        CallResolutionStatus.RESOLVED_LOCAL,
        CallResolutionStatus.UNRESOLVED,
    ]

    assert _for_caller("MultiStmtSameLine", "svc.New") == [CallResolutionStatus.RESOLVED_INTERNAL]
    assert _for_caller("MultiStmtSameLine", "svc.Run") == [CallResolutionStatus.UNRESOLVED]

    assert _for_caller("SingleLineIfExit", "svc.After") == [CallResolutionStatus.RESOLVED_INTERNAL]

    assert _for_caller("VarSpecRHS", "svc.New") == [CallResolutionStatus.RESOLVED_INTERNAL]
    assert _for_caller("VarSpecRHS", "svc.After") == [CallResolutionStatus.UNRESOLVED]

    assert _for_caller("RhsIifeSameLine", "svc.Run") == [CallResolutionStatus.RESOLVED_INTERNAL]
    assert _for_caller("RhsIifeSameLine", "svc.After") == [CallResolutionStatus.UNRESOLVED]

    assert _for_caller("RecursiveClosureAndPostDecl", "localFn") == [
        CallResolutionStatus.RESOLVED_LOCAL,
        CallResolutionStatus.RESOLVED_LOCAL,
    ]
    assert _for_caller("RecursiveClosureAndPostDecl", "svc.Run") == [
        CallResolutionStatus.UNRESOLVED
    ]


def test_go_nested_func_literal_block_scope_and_call_before_decl(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/fnscope\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "func localFn() {}\n"
        "func other() func() { return func() {} }\n"
        "func InnerBlockFuncLiteralLeak(cond bool) {\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func CallBeforeDecl() {\n"
        "    localFn()\n"
        "    localFn := func() {}\n"
        "    localFn()\n"
        "}\n"
        "func SingleLineCallBeforeDecl() {\n"
        "    go localFn(); localFn := func() {}; localFn()\n"
        "}\n"
        "func SingleLineInnerBlockLeak(cond bool) {\n"
        "    if cond { localFn := func() {} }; localFn()\n"
        "}\n"
        "func InnerShadowInsideFuncLiteral() {\n"
        "    localFn := func() {\n"
        "        localFn := other()\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/fnscope")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _targets(fn_prefix: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn.startswith(f"example.com/fnscope.{fn_prefix}")
            and r.call.callee_name == "localFn"
        ]

    assert _targets("InnerBlockFuncLiteralLeak") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.InnerBlockFuncLiteralLeak.localFn"),
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.localFn"),
    ]
    assert _targets("CallBeforeDecl") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.localFn"),
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.CallBeforeDecl.localFn"),
    ]
    assert _targets("SingleLineCallBeforeDecl") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.localFn"),
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.SingleLineCallBeforeDecl.localFn"),
    ]
    assert _targets("SingleLineInnerBlockLeak") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fnscope.localFn"),
    ]
    assert _targets("InnerShadowInsideFuncLiteral") == [
        (CallResolutionStatus.UNRESOLVED, None),
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/fnscope.InnerShadowInsideFuncLiteral.localFn",
        ),
    ]


def test_go_asymmetric_alias_and_direct_base_diamond_ambiguity(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/asym\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "type Base struct{}\n"
        "func (b *Base) Ping() {}\n"
        "type AliasBase = Base\n"
        "type DirectDiamond struct {\n"
        "    AliasBase\n"
        "    Base\n"
        "}\n"
        "type Left struct { AliasBase }\n"
        "type Right struct { Base }\n"
        "type SameDepthAmbig struct {\n"
        "    Left\n"
        "    Right\n"
        "}\n"
        "type DeeperRight struct { Right }\n"
        "type ShallowWins struct {\n"
        "    AliasBase\n"
        "    DeeperRight\n"
        "}\n"
        "type CycAliasA = CycB\n"
        "type CycB struct { *CycAliasA }\n"
        "func Use(dd *DirectDiamond, sd *SameDepthAmbig, sw *ShallowWins, cb *CycB) {\n"
        "    dd.Ping()\n"
        "    sd.Ping()\n"
        "    sw.Ping()\n"
        "    cb.Missing()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/asym")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    by_callee = {c.callee_name: call_resolver.resolve_call(c) for c in calls_by_file[main_go]}
    assert by_callee["dd.Ping"].status == CallResolutionStatus.AMBIGUOUS
    assert by_callee["sd.Ping"].status == CallResolutionStatus.AMBIGUOUS
    assert by_callee["sw.Ping"].status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert by_callee["sw.Ping"].target_fqn == "example.com/asym.Base.Ping"
    assert by_callee["cb.Missing"].status == CallResolutionStatus.UNRESOLVED


def test_go_non_test_package_ending_in_underscore_test(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/mytest\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "mytestpkg"
    caller_dir = tmp_path / "caller"
    pkg_dir.mkdir()
    caller_dir.mkdir()

    impl_go = pkg_dir / "impl.go"
    impl_go.write_text(
        "package my_test\nfunc Pong() {}\nfunc internalHelper() {}\n",
        encoding="utf-8",
    )
    int_test_go = pkg_dir / "impl_test.go"
    int_test_go.write_text(
        "package my_test\nfunc TestInt() { internalHelper() }\n",
        encoding="utf-8",
    )
    ext_test_go = pkg_dir / "impl_ext_test.go"
    ext_test_go.write_text(
        "package my_test_test\nfunc TestExt() { internalHelper() }\n",
        encoding="utf-8",
    )
    caller_go = caller_dir / "main.go"
    caller_go.write_text(
        "package main\n"
        'import "example.com/mytest/mytestpkg"\n'
        "func Run() { my_test.Pong() }\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (impl_go, "example.com/mytest/mytestpkg"),
            (int_test_go, "example.com/mytest/mytestpkg"),
            (ext_test_go, "example.com/mytest/mytestpkg"),
            (caller_go, "example.com/mytest/caller"),
        ],
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    pong_res = call_resolver.resolve_call(calls_by_file[caller_go][0])
    assert pong_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert pong_res.target_fqn == "example.com/mytest/mytestpkg.Pong"
    assert pong_res.target_file == impl_go.resolve()

    int_res = call_resolver.resolve_call(calls_by_file[int_test_go][0])
    assert int_res.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert int_res.target_file == impl_go.resolve()

    ext_res = call_resolver.resolve_call(calls_by_file[ext_test_go][0])
    assert ext_res.status == CallResolutionStatus.UNRESOLVED


def test_go_local_shadow_non_tree_sitter_regex_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/fallback\ngo 1.22\n", encoding="utf-8")
    svc_dir = tmp_path / "svc"
    svc_dir.mkdir()
    svc_go = svc_dir / "svc.go"
    svc_go.write_text(
        "package svc\nfunc New() int { return 1 }\nfunc Run() {}\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/fallback/svc"\n'
        "func getLocal() int { return 0 }\n"
        "func helper() int { return 1 }\n"
        "func localFn() {}\n"
        "func FallbackChecks() {\n"
        "    svc := svc.New()\n"
        "    svc.Run()\n"
        "    helper := helper()\n"
        "    helper()\n"
        "}\n"
        "func FallbackVarAndSameLine() {\n"
        "    var svc = svc.New()\n"
        "    svc.Run()\n"
        "}\n"
        "func FallbackSameLineShadow() {\n"
        "    svc := getLocal(); svc.Run()\n"
        "}\n"
        "func FallbackBeforeDecl() {\n"
        "    localFn()\n"
        "    localFn := func() {}\n"
        "    localFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(svc_go, "example.com/fallback/svc"), (main_go, "example.com/fallback")],
    )

    monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(fn_prefix: str, callee: str) -> list[CallResolutionStatus]:
        return [
            r.status
            for r in resolved
            if r.call.caller_fqn == f"example.com/fallback.{fn_prefix}"
            and r.call.callee_name == callee
        ]

    assert _for_caller("FallbackChecks", "svc.New") == [CallResolutionStatus.RESOLVED_INTERNAL]
    assert _for_caller("FallbackChecks", "svc.Run") == [CallResolutionStatus.UNRESOLVED]
    assert _for_caller("FallbackChecks", "helper") == [
        CallResolutionStatus.RESOLVED_LOCAL,
        CallResolutionStatus.UNRESOLVED,
    ]
    assert _for_caller("FallbackVarAndSameLine", "svc.New") == [
        CallResolutionStatus.RESOLVED_INTERNAL
    ]
    assert _for_caller("FallbackVarAndSameLine", "svc.Run") == [CallResolutionStatus.UNRESOLVED]
    assert _for_caller("FallbackSameLineShadow", "svc.Run") == [CallResolutionStatus.UNRESOLVED]

    before_decl = [
        (r.status, r.target_fqn)
        for r in resolved
        if r.call.caller_fqn == "example.com/fallback.FallbackBeforeDecl"
        and r.call.callee_name == "localFn"
    ]
    assert before_decl == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fallback.localFn"),
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/fallback.FallbackBeforeDecl.localFn"),
    ]


# ---------------------------------------------------------------------------
# 7. Regression Tests for Challenger Findings (M2 Iteration 4)
# ---------------------------------------------------------------------------


def test_go_multiple_same_name_func_literals_in_enclosing_callable(tmp_path: Path) -> None:
    (tmp_path / "go.mod").write_text("module example.com/multilit\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "func localFn() {}\n"
        "func other() func() { return func() {} }\n"
        "func wrap(f func()) func() { return f }\n"
        "func TwoLocalFnsInSameOuter(cond bool) {\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        _ = localFn\n"
        "    }\n"
        "    localFn := func() {}\n"
        "    localFn()\n"
        "}\n"
        "func SiblingIfBothDefine(cond bool) {\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        _ = localFn\n"
        "    } else {\n"
        "        localFn := func() {}\n"
        "        localFn()\n"
        "    }\n"
        "}\n"
        "func OuterThenInnerLit(cond bool) {\n"
        "    localFn := func() {}\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func OuterThenInnerBeforeDecl(cond bool) {\n"
        "    localFn := func() {}\n"
        "    if cond {\n"
        "        localFn()\n"
        "        localFn := func() {}\n"
        "        localFn()\n"
        "    }\n"
        "}\n"
        "func OuterThenInnerNonLitShadow(cond bool) {\n"
        "    localFn := func() {}\n"
        "    if cond {\n"
        "        localFn := other()\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func UnrelatedSecondLitDoesNotHijack(cond bool) {\n"
        "    if cond {\n"
        "        otherFn := func() {}\n"
        "        _ = otherFn\n"
        "    }\n"
        "    otherFn := func() {}\n"
        "    _ = otherFn\n"
        "    localFn := other()\n"
        "    localFn()\n"
        "}\n"
        "func RecursiveSecondLit(cond bool) {\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        _ = localFn\n"
        "    }\n"
        "    localFn := func() { localFn() }\n"
        "    localFn()\n"
        "}\n"
        "func SameLineMultipleLits() {\n"
        "    a := func() {}; b := func() {}; _ = a; b()\n"
        "}\n"
        "func CallbackArgDoesNotHijack() {\n"
        "    localFn := wrap(func() {})\n"
        "    localFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/multilit")]
    )
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _targets(fn_prefix: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn.startswith(f"example.com/multilit.{fn_prefix}")
            and r.call.callee_name == callee
        ]

    two_res = _targets("TwoLocalFnsInSameOuter", "localFn")
    assert len(two_res) == 1
    assert two_res[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert two_res[0][1] is not None
    assert ".TwoLocalFnsInSameOuter.<func_literal>@L" in two_res[0][1]

    sib_res = _targets("SiblingIfBothDefine", "localFn")
    assert len(sib_res) == 1
    assert sib_res[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert sib_res[0][1] is not None
    assert ".SiblingIfBothDefine.<func_literal>@L" in sib_res[0][1]

    outer_inner = _targets("OuterThenInnerLit", "localFn")
    assert len(outer_inner) == 2
    assert outer_inner[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert outer_inner[0][1] is not None
    assert ".OuterThenInnerLit.<func_literal>@L" in outer_inner[0][1]
    assert outer_inner[1] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/multilit.OuterThenInnerLit.localFn",
    )

    before_decl = _targets("OuterThenInnerBeforeDecl", "localFn")
    assert len(before_decl) == 2
    assert before_decl[0] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/multilit.OuterThenInnerBeforeDecl.localFn",
    )
    assert before_decl[1][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert before_decl[1][1] is not None
    assert ".OuterThenInnerBeforeDecl.<func_literal>@L" in before_decl[1][1]

    non_lit = _targets("OuterThenInnerNonLitShadow", "localFn")
    assert non_lit == [
        (CallResolutionStatus.UNRESOLVED, None),
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/multilit.OuterThenInnerNonLitShadow.localFn",
        ),
    ]

    assert _targets("UnrelatedSecondLitDoesNotHijack", "localFn") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]

    rec_res = _targets("RecursiveSecondLit", "localFn")
    assert len(rec_res) == 2
    assert all(
        st == CallResolutionStatus.RESOLVED_LOCAL
        and fqn is not None
        and ".RecursiveSecondLit.<func_literal>@L" in fqn
        for st, fqn in rec_res
    )

    assert _targets("SameLineMultipleLits", "b") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/multilit.SameLineMultipleLits.b")
    ]
    assert _targets("CallbackArgDoesNotHijack", "localFn") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]


def test_go_lexical_fallback_without_tree_sitter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/lexfb\ngo 1.22\n", encoding="utf-8")
    svc_dir = tmp_path / "svc"
    svc_dir.mkdir()
    svc_go = svc_dir / "svc.go"
    svc_go.write_text(
        "package svc\n"
        "func New() int { return 1 }\n"
        "func Run() {}\n"
        "func Def() {}\n"
        "func After() {}\n"
        "func Chan() chan int { return make(chan int) }\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/lexfb/svc"\n'
        "func getLocal() int { return 0 }\n"
        "func helper() int { return 1 }\n"
        "func fn() int { return 2 }\n"
        "func localFn() {}\n"
        "func RhsPostSemi() {\n"
        "    helper := helper(); _ = helper\n"
        "    fn := fn(); go fn()\n"
        "}\n"
        "func GroupedVarShadow() {\n"
        "    var (\n"
        "        a = 1\n"
        "        svc = svc.New()\n"
        "    )\n"
        "    _ = a\n"
        "    svc.Run()\n"
        "}\n"
        "func ConstShadowSingleAndGrouped() {\n"
        "    const svc = 1\n"
        "    svc.Run()\n"
        "}\n"
        "func GroupedConstShadow() {\n"
        "    const (\n"
        "        first = 1\n"
        "        svc = 2\n"
        "    )\n"
        "    _ = first\n"
        "    svc.Run()\n"
        "}\n"
        "func SelectCaseShadow() {\n"
        "    select {\n"
        "    case svc := <-svc.Chan():\n"
        "        svc.Run()\n"
        "    default:\n"
        "        svc.Def()\n"
        "    }\n"
        "    svc.After()\n"
        "}\n"
        "func InnerBlockNoLeak(cond bool) {\n"
        "    if cond { svc := getLocal(); _ = svc }; svc.After()\n"
        "}\n"
        "func InnerFuncLitNoLeak(cond bool) {\n"
        "    if cond { localFn := func() {} }\n"
        "    localFn()\n"
        "}\n"
        "func InnerOnlyFuncLitNoLeak(cond bool) {\n"
        "    if cond { onlyLocal := func() {} }\n"
        "    onlyLocal()\n"
        "}\n"
        "func CommentsAndStringsIgnored() {\n"
        '    // svc := getLocal(); }\n'
        '    /* const svc = 1\n'
        "       if true { svc := 2 */\n"
        '    _ = "svc := getLocal(); }"\n'
        "    _ = `svc := getLocal()\n"
        "    }`\n"
        "    svc.After()\n"
        "}\n"
        "func MultiLitInFallback(cond bool) {\n"
        "    localFn := func() {}\n"
        "    if cond {\n"
        "        localFn := func() {}\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(svc_go, "example.com/lexfb/svc"), (main_go, "example.com/lexfb")],
    )

    monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(
        fn_prefix: str, callee: str
    ) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn.startswith(f"example.com/lexfb.{fn_prefix}")
            and r.call.callee_name == callee
        ]

    assert _for_caller("RhsPostSemi", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/lexfb.helper")
    ]
    assert _for_caller("RhsPostSemi", "fn") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/lexfb.fn"),
        (CallResolutionStatus.UNRESOLVED, None),
    ]

    assert _for_caller("GroupedVarShadow", "svc.New") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.New")
    ]
    assert _for_caller("GroupedVarShadow", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]

    assert _for_caller("ConstShadowSingleAndGrouped", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("GroupedConstShadow", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]

    assert _for_caller("SelectCaseShadow", "svc.Chan") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.Chan")
    ]
    assert _for_caller("SelectCaseShadow", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("SelectCaseShadow", "svc.Def") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.Def")
    ]
    assert _for_caller("SelectCaseShadow", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.After")
    ]

    assert _for_caller("InnerBlockNoLeak", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.After")
    ]
    assert _for_caller("InnerFuncLitNoLeak", "localFn") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/lexfb.localFn")
    ]
    assert _for_caller("InnerOnlyFuncLitNoLeak", "onlyLocal") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("CommentsAndStringsIgnored", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/lexfb/svc.After")
    ]

    multi_fb = _for_caller("MultiLitInFallback", "localFn")
    assert len(multi_fb) == 2
    assert multi_fb[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert multi_fb[0][1] is not None
    assert ".MultiLitInFallback.<func_literal>@L" in multi_fb[0][1]
    assert multi_fb[1] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/lexfb.MultiLitInFallback.localFn",
    )


# ---------------------------------------------------------------------------
# 8. Regression Tests for Challenger Iteration 4 Findings (M2 Iteration 5)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_nested_same_name_closures_and_paren_lhs_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter5a\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "func targetA() {}\n"
        "func targetB() {}\n"
        "func targetC() {}\n"
        "func NestedClosuresSameName() {\n"
        "    localFn := func() {\n"
        "        localFn := func() { targetB() }\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func DeepThreeNestedSameName() {\n"
        "    localFn := func() {\n"
        "        localFn := func() {\n"
        "            localFn := func() { targetC() }\n"
        "            localFn()\n"
        "        }\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func ParenLHS() {\n"
        "    var localFn func()\n"
        "    localFn()\n"
        "    (localFn) = func() { targetA() }\n"
        "    localFn()\n"
        "}\n"
        "func MultiParenLHS() {\n"
        "    var a, b func()\n"
        "    (a), ((b)) = func() { targetA() }, func() { targetB() }\n"
        "    a()\n"
        "    b()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/iter5a")]
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _by_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter5a.{caller}"
            and r.call.callee_name == callee
        ]

    # Defect 1: inner same-name closure resolves to inner closure, outer resolves to outer
    assert _by_caller("NestedClosuresSameName.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter5a.NestedClosuresSameName.localFn.localFn",
        )
    ]
    assert _by_caller("NestedClosuresSameName", "localFn") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter5a.NestedClosuresSameName.localFn")
    ]
    assert _by_caller("DeepThreeNestedSameName.localFn.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter5a.DeepThreeNestedSameName.localFn.localFn.localFn",
        )
    ]
    assert _by_caller("DeepThreeNestedSameName.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter5a.DeepThreeNestedSameName.localFn.localFn",
        )
    ]
    assert _by_caller("DeepThreeNestedSameName", "localFn") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter5a.DeepThreeNestedSameName.localFn")
    ]

    # Defect 5: parenthesized LHS `(localFn) = func() {}` and `(a), ((b)) = ...`
    paren_res = _by_caller("ParenLHS", "localFn")
    assert len(paren_res) == 2
    assert paren_res[0] == (CallResolutionStatus.UNRESOLVED, None)
    assert paren_res[1][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert paren_res[1][1] is not None
    assert paren_res[1][1].startswith("example.com/iter5a.ParenLHS.<func_literal>@L")

    a_res = _by_caller("MultiParenLHS", "a")
    b_res = _by_caller("MultiParenLHS", "b")
    assert len(a_res) == 1 and a_res[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert len(b_res) == 1 and b_res[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert a_res[0][1] != b_res[0][1]


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_header_composite_literals_and_multibyte_cols_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter5b\ngo 1.22\n", encoding="utf-8")
    svc_dir = tmp_path / "svc"
    svc_dir.mkdir()
    svc_go = svc_dir / "svc.go"
    svc_go.write_text(
        "package svc\n"
        "type Cfg struct { Name string }\n"
        "func (c Cfg) Ok() bool { return true }\n"
        "func (c Cfg) Next() {}\n"
        "func Run() {}\n"
        "func After() {}\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/iter5b/svc"\n'
        "func targetA() {}\n"
        "func targetB() {}\n"
        "func helper() int { return 1 }\n"
        "func StructLitInIfHeader() {\n"
        '    if c := svc.Cfg{Name: "x"}; c.Name != "" { svc := 123; _ = svc; svc.Run() }\n'
        "    svc.After()\n"
        "}\n"
        "func StructLitInIfHeaderShadowedInHeader() {\n"
        '    if svc := svc.Cfg{Name: "x"}; svc.Ok() { svc.Run() }\n'
        "    svc.After()\n"
        "}\n"
        "func StructLitInForHeader() {\n"
        '    for svc := svc.Cfg{Name: "x"}; svc.Ok(); svc.Next() { svc.Run() }\n'
        "    svc.After()\n"
        "}\n"
        "func StructLitInSwitchHeader() {\n"
        '    switch svc := svc.Cfg{Name: "x"}; svc.Ok() {\n'
        "    case true:\n"
        "        svc.Run()\n"
        "    }\n"
        "    svc.After()\n"
        "}\n"
        "func CompositeTypesInHeaders() {\n"
        '    if svc := map[string]int{"a": 1}; svc["a"] > 0 { svc.Run() }\n'
        "    if svc := []func() int{helper}; len(svc) > 0 { svc.Run() }\n"
        "    if svc := struct{ A int }{A: 1}; svc.A > 0 { svc.Run() }\n"
        '    for _, v := range []svc.Cfg{{Name: "x"}} { _ = v; svc.Run() }; svc.After()\n'
        "    switch x := any(1); svc := x.(type) { case int: _ = svc; svc.Run() }; svc.After()\n"
        "}\n"
        "func OneLineIfSemi(c bool) {\n"
        "    if c { svc.Run() }; svc.After()\n"
        "}\n"
        "func MultibyteSecondSameNameFuncLit(cond bool) {\n"
        '    if cond { localFn := func() { targetA() }; _ = localFn }; _ = "café"; localFn := func() { targetB() }; localFn()\n'
        "    if cond { fn2 := func() { targetA() }; _ = fn2 }; /* a\n"
        "café */ fn2 := func() { targetB() }; fn2()\n"
        "    if cond { fn3 := func() { targetA() }; _ = fn3 }; _ = `café`; fn3 := func() { targetB() }; fn3()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(svc_go, "example.com/iter5b/svc"), (main_go, "example.com/iter5b")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(fn_prefix: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        exact = f"example.com/iter5b.{fn_prefix}"
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if (r.call.caller_fqn == exact or r.call.caller_fqn.startswith(f"{exact}."))
            and r.call.callee_name == callee
        ]

    # Defect 2: unparenthesized composite literals in if/for/switch headers
    assert _for_caller("StructLitInIfHeader", "svc.Run") == [(CallResolutionStatus.UNRESOLVED, None)]
    assert _for_caller("StructLitInIfHeader", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After")
    ]
    assert _for_caller("StructLitInIfHeaderShadowedInHeader", "svc.Ok") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInIfHeaderShadowedInHeader", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInIfHeaderShadowedInHeader", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After")
    ]
    assert _for_caller("StructLitInForHeader", "svc.Ok") == [(CallResolutionStatus.UNRESOLVED, None)]
    assert _for_caller("StructLitInForHeader", "svc.Next") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInForHeader", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInForHeader", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After")
    ]
    assert _for_caller("StructLitInSwitchHeader", "svc.Ok") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInSwitchHeader", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]
    assert _for_caller("StructLitInSwitchHeader", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After")
    ]
    assert _for_caller("CompositeTypesInHeaders", "svc.Run") == [
        (CallResolutionStatus.UNRESOLVED, None),
        (CallResolutionStatus.UNRESOLVED, None),
        (CallResolutionStatus.UNRESOLVED, None),
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.Run"),
        (CallResolutionStatus.UNRESOLVED, None),
    ]
    assert _for_caller("CompositeTypesInHeaders", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After"),
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After"),
    ]
    assert _for_caller("OneLineIfSemi", "svc.Run") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.Run")
    ]
    assert _for_caller("OneLineIfSemi", "svc.After") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter5b/svc.After")
    ]

    # Defect 4: UTF-8 byte columns for 2nd+ same-name func_literal after multibyte UTF-8 text
    for fn_var in ("localFn", "fn2", "fn3"):
        res_var = _for_caller("MultibyteSecondSameNameFuncLit", fn_var)
        assert len(res_var) == 1
        assert res_var[0][0] == CallResolutionStatus.RESOLVED_LOCAL
        assert res_var[0][1] is not None
        assert ".MultibyteSecondSameNameFuncLit.<func_literal>@L" in res_var[0][1]


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_func_ref_and_paren_call_byte_offsets_before_same_line_shadow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter5c\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "func helper() int { return 1 }\n"
        "func wrap(f func() int) {}\n"
        "func wrap2(x int, f func() int) {}\n"
        "type Cfg struct { Fn func() int }\n"
        "func WrapFuncRefBeforeShadow() { wrap(helper); helper := 1; _ = helper }\n"
        "func Wrap2FuncRefBeforeShadow() { wrap2(0, helper); helper := 1; _ = helper }\n"
        "func SliceFuncRefBeforeShadow() { _ = []func() int{helper}; helper := 1; _ = helper }\n"
        'func MapFuncRefBeforeShadow() { _ = map[string]func() int{"k": helper}; helper := 1; _ = helper }\n'
        "func StructFuncRefBeforeShadow() { _ = Cfg{Fn: helper}; helper := 1; _ = helper }\n"
        "func ReturnFuncRefBeforeShadow() func() int { if true { return helper }; helper := 1; _ = helper; return nil }\n"
        "func ReturnMultiFuncRefBeforeShadow() (int, func() int) { if true { return 0, helper }; helper := 1; _ = helper; return 0, nil }\n"
        "func ReturnParenFuncRefBeforeShadow() func() int { if true { return (helper) }; helper := 1; _ = helper; return nil }\n"
        "func ShortVarFuncRefBeforeShadow() { a := helper; _ = a; helper := 1; _ = helper }\n"
        "func LocalVarFuncRefBeforeShadow() { var a = helper; _ = a; helper := 1; _ = helper }\n"
        "func ParenCallSameLineBeforeShadow() { (helper)(); helper := 1; _ = helper }\n"
        "func GoDeferParenCallSameLine() { go (helper)(); helper := 1; _ = helper }\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/iter5c")]
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _helper_for(caller: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter5c.{caller}"
            and r.call.callee_name == "helper"
        ]

    expected = [(CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter5c.helper")]
    for fn_name in (
        "WrapFuncRefBeforeShadow",
        "Wrap2FuncRefBeforeShadow",
        "SliceFuncRefBeforeShadow",
        "MapFuncRefBeforeShadow",
        "StructFuncRefBeforeShadow",
        "ReturnFuncRefBeforeShadow",
        "ReturnMultiFuncRefBeforeShadow",
        "ReturnParenFuncRefBeforeShadow",
        "ShortVarFuncRefBeforeShadow",
        "LocalVarFuncRefBeforeShadow",
        "ParenCallSameLineBeforeShadow",
        "GoDeferParenCallSameLine",
    ):
        assert _helper_for(fn_name) == expected, f"Failed for {fn_name} (ts={use_tree_sitter})"


# ---------------------------------------------------------------------------
# 9. Regression Tests for Challenger Iteration 5 Findings (M2 Iteration 6)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_same_line_nested_closures_and_inner_var_assign_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter6a\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        "func targetB() {}\n"
        "func targetC() {}\n"
        "func SameLineNestedClosures() {\n"
        "    localFn := func() { localFn := func() { targetB() }; localFn() }; localFn()\n"
        "}\n"
        "func SameLineThreeNestedClosures() {\n"
        "    localFn := func() { localFn := func() { localFn := func() { targetC() }; localFn() }; localFn() }; localFn()\n"
        "}\n"
        "func MultibyteSameLineNested() {\n"
        '    _ = "café 🚀"; localFn := func() { localFn := func() { targetB() }; localFn() }; localFn()\n'
        "}\n"
        "func RecursiveSameLineNested() {\n"
        "    localFn := func() { localFn := func() { localFn() }; localFn() }; localFn()\n"
        "}\n"
        "func OuterRefFromInnerSameLine() {\n"
        "    outerFn := func() { innerFn := func() { outerFn() }; innerFn() }; outerFn()\n"
        "}\n"
        "func NestedVarParenInsideClosure() {\n"
        "    localFn := func() {\n"
        "        var localFn func()\n"
        "        localFn()\n"
        "        (localFn) = func() { targetB() }\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func NestedVarNoParenInsideClosure() {\n"
        "    localFn := func() {\n"
        "        var localFn func()\n"
        "        localFn = func() { targetB() }\n"
        "        localFn()\n"
        "    }\n"
        "    localFn()\n"
        "}\n"
        "func SameLineNestedVarInsideClosure() {\n"
        "    localFn := func() { var localFn func(); (localFn) = func() { targetB() }; localFn() }; localFn()\n"
        "}\n"
        "func SameLineNestedVarNoParenInsideClosure() {\n"
        "    localFn := func() { var localFn func(); localFn = func() { targetB() }; localFn() }; localFn()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor, [(main_go, "example.com/iter6a")]
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _by_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter6a.{caller}"
            and r.call.callee_name == callee
        ]

    # Defect 1: same-line nested same-name closures
    for fn in ("SameLineNestedClosures", "MultibyteSameLineNested", "RecursiveSameLineNested"):
        assert _by_caller(f"{fn}.localFn", "localFn") == [
            (CallResolutionStatus.RESOLVED_LOCAL, f"example.com/iter6a.{fn}.localFn.localFn")
        ]
        assert _by_caller(fn, "localFn") == [
            (CallResolutionStatus.RESOLVED_LOCAL, f"example.com/iter6a.{fn}.localFn")
        ]

    assert _by_caller("RecursiveSameLineNested.localFn.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.RecursiveSameLineNested.localFn.localFn",
        )
    ]

    assert _by_caller("SameLineThreeNestedClosures.localFn.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineThreeNestedClosures.localFn.localFn.localFn",
        )
    ]
    assert _by_caller("SameLineThreeNestedClosures.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineThreeNestedClosures.localFn.localFn",
        )
    ]
    assert _by_caller("SameLineThreeNestedClosures", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineThreeNestedClosures.localFn",
        )
    ]

    assert _by_caller("OuterRefFromInnerSameLine.outerFn.innerFn", "outerFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.OuterRefFromInnerSameLine.outerFn",
        )
    ]
    assert _by_caller("OuterRefFromInnerSameLine.outerFn", "innerFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.OuterRefFromInnerSameLine.outerFn.innerFn",
        )
    ]
    assert _by_caller("OuterRefFromInnerSameLine", "outerFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.OuterRefFromInnerSameLine.outerFn",
        )
    ]

    # Defect 2: inner var + (localFn)=func(){} and localFn=func(){} inside outer localFn:=func(){}
    paren_inner = _by_caller("NestedVarParenInsideClosure.localFn", "localFn")
    assert len(paren_inner) == 2
    assert paren_inner[0] == (CallResolutionStatus.UNRESOLVED, None)
    assert paren_inner[1][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert paren_inner[1][1] is not None
    assert paren_inner[1][1].startswith(
        "example.com/iter6a.NestedVarParenInsideClosure.localFn.<func_literal>@L"
    )
    assert _by_caller("NestedVarParenInsideClosure", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.NestedVarParenInsideClosure.localFn",
        )
    ]

    assert _by_caller("NestedVarNoParenInsideClosure.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.NestedVarNoParenInsideClosure.localFn.localFn",
        )
    ]
    assert _by_caller("NestedVarNoParenInsideClosure", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.NestedVarNoParenInsideClosure.localFn",
        )
    ]

    sl_paren_inner = _by_caller("SameLineNestedVarInsideClosure.localFn", "localFn")
    assert len(sl_paren_inner) == 1
    assert sl_paren_inner[0][0] == CallResolutionStatus.RESOLVED_LOCAL
    assert sl_paren_inner[0][1] is not None
    assert sl_paren_inner[0][1].startswith(
        "example.com/iter6a.SameLineNestedVarInsideClosure.localFn.<func_literal>@L"
    )
    assert _by_caller("SameLineNestedVarInsideClosure", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineNestedVarInsideClosure.localFn",
        )
    ]

    assert _by_caller("SameLineNestedVarNoParenInsideClosure.localFn", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineNestedVarNoParenInsideClosure.localFn.localFn",
        )
    ]
    assert _by_caller("SameLineNestedVarNoParenInsideClosure", "localFn") == [
        (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter6a.SameLineNestedVarNoParenInsideClosure.localFn",
        )
    ]


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_generic_and_func_type_conversion_value_refs_before_shadow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter6b\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text("package pkg\ntype GenFn[T any, U any] func()\n", encoding="utf-8")

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/iter6b/pkg"\n'
        "type GenFn[T any] func()\n"
        "type MyFunc func()\n"
        "func GenFnReal[T any](f func()) {}\n"
        "func helper() {}\n"
        "func GenericTypeConvBeforeShadow() { _ = GenFn[int](helper); helper := 1; _ = helper }\n"
        "func GenericFuncCallBeforeShadow() { GenFnReal[int](helper); helper := 1; _ = helper }\n"
        "func FuncTypeConvBeforeShadow() { _ = (func())(helper); helper := 1; _ = helper }\n"
        "func PkgGenericConvBeforeShadow() { _ = pkg.GenFn[int, string](helper); helper := 1; _ = helper }\n"
        "func FuncSigConvBeforeShadow() { _ = (func(int) int)(helper); helper := 1; _ = helper }\n"
        "func MultiRetFuncSigConvBeforeShadow() { _ = (func(int) (int, error))(helper); helper := 1; _ = helper }\n"
        "func PtrMyFuncBeforeShadow() { _ = (*MyFunc)(helper); helper := 1; _ = helper }\n"
        "func PtrGenericBeforeShadow() { _ = (*GenFn[int])(helper); helper := 1; _ = helper }\n"
        "func SliceFuncConvBeforeShadow() { _ = ([]func())(helper); helper := 1; _ = helper }\n"
        "func IfaceConvBeforeShadow() { _ = (interface{})(helper); helper := 1; _ = helper }\n"
        "func GoGenericCallBeforeShadow() { go GenFnReal[int](helper); GenFnReal := 1; helper := 1; _, _ = GenFnReal, helper }\n"
        "func DeferFuncConvBeforeShadow() { defer (func())(helper); helper := 1; _ = helper }\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter6b/pkg"), (main_go, "example.com/iter6b")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter6b.{caller}"
            and r.call.callee_name == callee
        ]

    expected_helper = [(CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter6b.helper")]
    for fn_name in (
        "GenericTypeConvBeforeShadow",
        "GenericFuncCallBeforeShadow",
        "FuncTypeConvBeforeShadow",
        "PkgGenericConvBeforeShadow",
        "FuncSigConvBeforeShadow",
        "MultiRetFuncSigConvBeforeShadow",
        "PtrMyFuncBeforeShadow",
        "PtrGenericBeforeShadow",
        "SliceFuncConvBeforeShadow",
        "IfaceConvBeforeShadow",
        "GoGenericCallBeforeShadow",
        "DeferFuncConvBeforeShadow",
    ):
        assert _for_caller(fn_name, "helper") == expected_helper, (
            f"Failed helper in {fn_name} (ts={use_tree_sitter})"
        )

    assert _for_caller("GoGenericCallBeforeShadow", "GenFnReal") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter6b.GenFnReal")
    ]


# ---------------------------------------------------------------------------
# 10. Regression Tests for Challenger Iteration 6 Findings (M2 Iteration 7)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_generic_nested_types_and_index_call_expressions_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter7\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text("package pkg\ntype GenFn[T any, U any] func()\n", encoding="utf-8")

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/iter7/pkg"\n'
        "type GenFn[T any] func()\n"
        "func GenFnReal[T any](f func()) {}\n"
        "func helper() {}\n"
        "func getIdx() int { return 0 }\n"
        "func GenFixedArrayBeforeShadow() {\n"
        "    _ = GenFn[[4]int](helper); helper := 1; _ = helper\n"
        "}\n"
        "func GoGenFixedArrayBeforeShadow() {\n"
        "    go GenFnReal[[4]int](helper); GenFnReal := 1; helper := 1; _, _ = GenFnReal, helper\n"
        "}\n"
        "func PkgGenFixedArrayBeforeShadow() {\n"
        "    _ = pkg.GenFn[[4]int, string](helper); helper := 1; _ = helper\n"
        "}\n"
        "func GenConstExprArrayBeforeShadow() {\n"
        "    _ = GenFn[[1 + 2]int](helper); helper := 1; _ = helper\n"
        "}\n"
        "func GenStructArrayBeforeShadow() {\n"
        "    _ = GenFn[struct{ a [4]int }](helper); helper := 1; _ = helper\n"
        "}\n"
        "func GenIfaceTildeArrayBeforeShadow() {\n"
        "    _ = GenFn[interface{ ~[4]int }](helper); helper := 1; _ = helper\n"
        "}\n"
        "func GenStructTagBeforeShadow() {\n"
        '    _ = GenFn[struct{ Tag string `json:"tag"` }](helper); helper := 1; _ = helper\n'
        "}\n"
        "func ParenGenFixedArrayBeforeShadow() {\n"
        "    _ = (GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenGenFixedArrayBeforeShadow() {\n"
        "    _ = (*GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func IndexCallExprBeforeShadow() {\n"
        "    handlers := []func(func()){}; _ = handlers\n"
        "    handlers[getIdx()](helper); helper := 1; _ = helper\n"
        "}\n"
        "func IndexAddExprBeforeShadow() {\n"
        "    handlers := []func(func()){}; i := 0; _ = handlers; _ = i\n"
        "    handlers[i + 1](helper); helper := 1; _ = helper\n"
        "}\n"
        "func IndexCallAndCalleeShadowedSameLine() {\n"
        "    handlers := []func(func()){}; _ = handlers\n"
        "    handlers[getIdx()](helper); getIdx := 1; helper := 1; _, _ = getIdx, helper\n"
        "}\n"
        "func ParenIndexCallBeforeShadow() {\n"
        "    handlers := []func(func()){}; _ = handlers\n"
        "    (handlers[getIdx()])(helper); getIdx := 1; helper := 1; _, _ = getIdx, helper\n"
        "}\n"
        "func GoIndexCallBeforeShadow() {\n"
        "    handlers := []func(func()){}; _ = handlers\n"
        "    go handlers[getIdx()](helper); getIdx := 1; helper := 1; _, _ = getIdx, helper\n"
        "}\n"
        "func IndexMapAndNestedArrayBeforeShadow() {\n"
        "    handlers := []func(func()){}\n"
        '    m := map[string]int{"k": 0}\n'
        "    a := []int{0}\n"
        "    _ = handlers; _ = m; _ = a\n"
        '    handlers[m["k"]](helper); helper := 1; _ = helper\n'
        "    _ = a[0]\n"
        "}\n"
        "func IndexNestedSubscriptBeforeShadow() {\n"
        "    handlers := []func(func()){}; a := []int{0}; _ = handlers; _ = a\n"
        "    handlers[a[0]](helper); helper := 1; _ = helper\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter7/pkg"), (main_go, "example.com/iter7")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter7.{caller}"
            and r.call.callee_name == callee
        ]

    expected_helper = [(CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter7.helper")]
    for fn_name in (
        "GenFixedArrayBeforeShadow",
        "GoGenFixedArrayBeforeShadow",
        "PkgGenFixedArrayBeforeShadow",
        "GenConstExprArrayBeforeShadow",
        "GenStructArrayBeforeShadow",
        "GenIfaceTildeArrayBeforeShadow",
        "GenStructTagBeforeShadow",
        "ParenGenFixedArrayBeforeShadow",
        "PtrParenGenFixedArrayBeforeShadow",
        "IndexCallExprBeforeShadow",
        "IndexAddExprBeforeShadow",
        "IndexCallAndCalleeShadowedSameLine",
        "ParenIndexCallBeforeShadow",
        "GoIndexCallBeforeShadow",
        "IndexMapAndNestedArrayBeforeShadow",
        "IndexNestedSubscriptBeforeShadow",
    ):
        assert _for_caller(fn_name, "helper") == expected_helper, (
            f"Failed helper in {fn_name} (ts={use_tree_sitter})"
        )

    assert _for_caller("GoGenFixedArrayBeforeShadow", "GenFnReal") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter7.GenFnReal")
    ]
    for fn_name in (
        "IndexCallExprBeforeShadow",
        "IndexCallAndCalleeShadowedSameLine",
        "ParenIndexCallBeforeShadow",
        "GoIndexCallBeforeShadow",
    ):
        assert _for_caller(fn_name, "getIdx") == [
            (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter7.getIdx")
        ], f"Failed getIdx in {fn_name} (ts={use_tree_sitter})"


# ---------------------------------------------------------------------------
# 11. Regression Tests for Challenger Iteration 7 Findings (M2 Iteration 8)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_pointer_paren_type_conversions_and_type_assertion_calls_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter8\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text("package pkg\ntype GenFn[T any, U any] func()\n", encoding="utf-8")

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/iter8/pkg"\n'
        "type GenFn[T any] func()\n"
        "type MyFunc func()\n"
        "func GenFnReal[T any](f func()) {}\n"
        "func helper() {}\n"
        "func getIdx() int { return 0 }\n"
        "func PtrParenGenBeforeShadow() {\n"
        "    _ = (*(GenFn[[4]int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenGenNonArrayBeforeShadow() {\n"
        "    _ = (*(GenFn[int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenFuncBeforeShadow() {\n"
        "    _ = (*(func()))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenFuncSigBeforeShadow() {\n"
        "    _ = (*(func(int) (int, error)))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenSliceBeforeShadow() {\n"
        "    _ = (*([]int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenSliceLitBeforeShadow() {\n"
        "    _ = (*([]int{1}))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenStructBeforeShadow() {\n"
        "    _ = (*(struct{ a [4]int }))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenPkgGenBeforeShadow() {\n"
        "    _ = (*(pkg.GenFn[[4]int, string]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func GoPtrParenGenBeforeShadow() {\n"
        "    go (*(GenFnReal[[4]int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrPtrParenGenBeforeShadow() {\n"
        "    _ = (*(*GenFn[[4]int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenChanBeforeShadow() {\n"
        "    _ = (*(chan int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenRecvChanBeforeShadow() {\n"
        "    _ = (*(<-chan int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenSendChanBeforeShadow() {\n"
        "    _ = (*(chan<- int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenMapBeforeShadow() {\n"
        "    _ = (*(map[string]int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenIfaceBeforeShadow() {\n"
        "    _ = (*(interface{}))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func DoubleStarParenGenBeforeShadow() {\n"
        "    _ = (**(GenFn[[4]int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func NestedPtrParenGenBeforeShadow() {\n"
        "    _ = (*(*(GenFn[[4]int])))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func PtrParenNamedTypeBeforeShadow() {\n"
        "    _ = (*(MyFunc))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertFuncCallBeforeShadow() {\n"
        "    var x any; x.(func(func()))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertGenCallBeforeShadow() {\n"
        "    var x any; x.(GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertPtrGenCallBeforeShadow() {\n"
        "    var x any; x.(*GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func GoTypeAssertGenCallBeforeShadow() {\n"
        "    var x any; go x.(GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func DeferTypeAssertFuncCallBeforeShadow() {\n"
        "    var x any; defer x.(func(func()))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertPtrParenGenCallBeforeShadow() {\n"
        "    var x any; x.(*(*(GenFn[[4]int])))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func ParenTypeAssertGenCallBeforeShadow() {\n"
        "    var x any; (x.(GenFn[[4]int]))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertIndexCallBeforeShadow() {\n"
        "    var x any; x.([]func(func()))[getIdx()](helper); getIdx := 1; helper := 1; _, _ = getIdx, helper\n"
        "}\n"
        "func TypeAssertChainedBeforeShadow() {\n"
        "    var x any; x.(any).(GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func TypeAssertNamedCallBeforeShadow() {\n"
        "    var x any; x.(MyFunc)(helper); helper := 1; _ = helper\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter8/pkg"), (main_go, "example.com/iter8")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter8.{caller}"
            and r.call.callee_name == callee
        ]

    expected_helper = [(CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter8.helper")]
    for fn_name in (
        "PtrParenGenBeforeShadow",
        "PtrParenGenNonArrayBeforeShadow",
        "PtrParenFuncBeforeShadow",
        "PtrParenFuncSigBeforeShadow",
        "PtrParenSliceBeforeShadow",
        "PtrParenSliceLitBeforeShadow",
        "PtrParenStructBeforeShadow",
        "PtrParenPkgGenBeforeShadow",
        "GoPtrParenGenBeforeShadow",
        "PtrPtrParenGenBeforeShadow",
        "PtrParenChanBeforeShadow",
        "PtrParenRecvChanBeforeShadow",
        "PtrParenSendChanBeforeShadow",
        "PtrParenMapBeforeShadow",
        "PtrParenIfaceBeforeShadow",
        "DoubleStarParenGenBeforeShadow",
        "NestedPtrParenGenBeforeShadow",
        "PtrParenNamedTypeBeforeShadow",
        "TypeAssertFuncCallBeforeShadow",
        "TypeAssertGenCallBeforeShadow",
        "TypeAssertPtrGenCallBeforeShadow",
        "GoTypeAssertGenCallBeforeShadow",
        "DeferTypeAssertFuncCallBeforeShadow",
        "TypeAssertPtrParenGenCallBeforeShadow",
        "ParenTypeAssertGenCallBeforeShadow",
        "TypeAssertIndexCallBeforeShadow",
        "TypeAssertChainedBeforeShadow",
        "TypeAssertNamedCallBeforeShadow",
    ):
        assert _for_caller(fn_name, "helper") == expected_helper, (
            f"Failed helper in {fn_name} (ts={use_tree_sitter})"
        )

    assert _for_caller("TypeAssertIndexCallBeforeShadow", "getIdx") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter8.getIdx")
    ]
    assert _for_caller("TypeAssertGenCallBeforeShadow", "GenFn") == []
    assert _for_caller("TypeAssertNamedCallBeforeShadow", "MyFunc") == []


# ---------------------------------------------------------------------------
# 12. Regression Tests for Challenger Iteration 8 Findings (M2 Iteration 9)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_chained_call_argument_lists_before_same_line_shadows_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod

    (tmp_path / "go.mod").write_text("module example.com/iter9\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text(
        "package pkg\nfunc GetFn() func(func()) func(func()) { return nil }\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    main_go.write_text(
        "package main\n"
        'import "example.com/iter9/pkg"\n'
        "type Svc struct{}\n"
        "func (s Svc) Make() func(func()) func(func()) { return nil }\n"
        "func helper() {}\n"
        "func other() {}\n"
        "func extra() {}\n"
        "func getFn() func(func()) func(func()) { return nil }\n"
        "func fn1(a any) func(any) { return nil }\n"
        "func fn2(a any) func(any) func(any) { return nil }\n"
        "func fn3(a any) func(any) func(any) func(any) { return nil }\n"
        "func CH01TypeAssertChainedFuncShadow() {\n"
        "    var x any; x.(func(func()) func(func()))(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH02CallChainedFuncShadow() {\n"
        "    getFn()(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH03ParenCallChainedFuncShadow() {\n"
        "    (getFn())(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH04PkgCallChainedFuncShadow() {\n"
        "    pkg.GetFn()(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH05GoParenCallChainedFuncShadow() {\n"
        "    go (getFn())(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH06FuncLitChainedFuncShadow() {\n"
        "    (func(f func()) func(func()) { return nil })(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func CH07MethodCallChainedFuncShadow(svc Svc) {\n"
        "    svc.Make()(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M4GoTypeAssertChainedFuncShadow() {\n"
        "    var x any; go x.(func(func()) func(func()))(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M8PtrFnChainedFuncShadow() {\n"
        "    var fnPtr *func(func()) func(func()); (*fnPtr)(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M9ParenFnDoubleChainFuncShadow() {\n"
        "    (fn2)(other)(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M10ReturnTAChainedFuncShadow() {\n"
        "    var x any; return x.(func(func()) func(func()))(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M11ParenTAChainedFuncShadow() {\n"
        "    var x any; (x.(func(func()) func(func())))(helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func M12SliceLitIdxChainedFuncShadow() {\n"
        "    ([]func(any) func(any){fn1})[0](helper)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n"
        "func C11TAChainedScalarShadow() {\n"
        "    var x any; x.(func(func()) func(func()))(helper)(other); helper := 1; _ = helper; helper()\n"
        "}\n"
        "func C12GetFnChainedScalarShadow() {\n"
        "    getFn()(helper)(other); helper := 1; _ = helper; helper()\n"
        "}\n"
        "func TripleChainParenFn() {\n"
        "    (fn3)(other)(helper)(extra)(other); helper := func() {}; _ = helper; helper()\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter9/pkg"), (main_go, "example.com/iter9")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter9.{caller}"
            and r.call.callee_name == callee
        ]

    for fn_name in (
        "CH01TypeAssertChainedFuncShadow",
        "CH02CallChainedFuncShadow",
        "CH03ParenCallChainedFuncShadow",
        "CH04PkgCallChainedFuncShadow",
        "CH05GoParenCallChainedFuncShadow",
        "CH06FuncLitChainedFuncShadow",
        "CH07MethodCallChainedFuncShadow",
        "M4GoTypeAssertChainedFuncShadow",
        "M8PtrFnChainedFuncShadow",
        "M9ParenFnDoubleChainFuncShadow",
        "M10ReturnTAChainedFuncShadow",
        "M11ParenTAChainedFuncShadow",
        "M12SliceLitIdxChainedFuncShadow",
        "TripleChainParenFn",
    ):
        helper_res = _for_caller(fn_name, "helper")
        assert len(helper_res) == 2, f"Unexpected helper calls in {fn_name}: {helper_res}"
        assert helper_res[0] == (
            CallResolutionStatus.RESOLVED_LOCAL,
            "example.com/iter9.helper",
        ), f"First (helper) arg mis-resolved in {fn_name} (ts={use_tree_sitter}): {helper_res}"
        assert helper_res[1][0] == CallResolutionStatus.RESOLVED_LOCAL
        assert helper_res[1][1] is not None and helper_res[1][1].endswith(".helper")
        assert helper_res[1][1] != "example.com/iter9.helper"
        assert _for_caller(fn_name, "other") == [
            (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9.other")
        ] * len(_for_caller(fn_name, "other"))

    for fn_name in ("C11TAChainedScalarShadow", "C12GetFnChainedScalarShadow"):
        helper_res = _for_caller(fn_name, "helper")
        assert helper_res == [
            (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9.helper"),
            (CallResolutionStatus.UNRESOLVED, None),
        ], f"Failed scalar shadow parity in {fn_name} (ts={use_tree_sitter}): {helper_res}"

    assert _for_caller("CH04PkgCallChainedFuncShadow", "pkg.GetFn") == [
        (CallResolutionStatus.RESOLVED_INTERNAL, "example.com/iter9/pkg.GetFn")
    ]
    assert _for_caller("CH07MethodCallChainedFuncShadow", "svc.Make") == [
        (CallResolutionStatus.RESOLVED_CLASS_METHOD, "example.com/iter9.Svc.Make")
    ]
    assert _for_caller("TripleChainParenFn", "extra") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9.extra")
    ]


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_call_bytes_by_key_and_member_call_parity_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod
    from sdat.intelligence.resolution.call_resolver import (
        _collect_go_lexical_info_fallback,
        _collect_go_lexical_info_from_bytes,
    )

    (tmp_path / "go.mod").write_text("module example.com/iter9b\ngo 1.22\n", encoding="utf-8")
    main_go = tmp_path / "main.go"
    src = (
        "package main\n"
        "type GenFn[T any] func()\n"
        "func helper() {}\n"
        "func other() {}\n"
        "func arrLen() int { return 4 }\n"
        "func getX() any { return nil }\n"
        "func getIdx() int { return 0 }\n"
        "func getFn() func(func()) func(func()) { return nil }\n"
        "func fn2(a any) func(any) func(any) { return nil }\n"
        "func F() {}\n"
        "func CompoundPtrParenConversions() {\n"
        "    _ = (*(chan int))(helper)\n"
        "    _ = (*(<-chan int))(helper)\n"
        "    _ = (*(chan<- int))(helper)\n"
        "    _ = (*(map[string]int))(helper)\n"
        "    _ = (*(*([]int)))(helper)\n"
        "    _ = (*([]int))(helper); helper := 1; _ = helper\n"
        "}\n"
        "func ArrayLengthCallsInParenTypeConversions() {\n"
        "    _ = (*(map[[arrLen()]int]string))(helper)\n"
        "    _ = (*(func([arrLen()]int) int))(helper)\n"
        "    _ = (*(struct{ a [arrLen()]int }))(helper)\n"
        "    _ = (*(GenFn[[arrLen()]int]))(helper)\n"
        "    _ = (*([arrLen()]int))(helper); arrLen := 1; helper := 1; _, _ = arrLen, helper\n"
        "}\n"
        "func GoDeferTypeAssertions() {\n"
        "    var x any\n"
        "    defer x.(func(func()))(helper)\n"
        "    defer getX().(func(func()))(helper)\n"
        "    go (getFn())(helper)(other)\n"
        "    go (fn2)(other)(helper)(other)\n"
        "    go x.(GenFn[[4]int])(helper); helper := 1; _ = helper\n"
        "}\n"
        "func GoGetXTypeAssertion() {\n"
        "    go getX().(func(func()))(helper); getX := 1; helper := 1; _, _ = getX, helper\n"
        "}\n"
        "func TypeAssertedMemberCalls(y any) {\n"
        "    var x any\n"
        "    (x.(struct{ F func(func()) })).F(helper)\n"
        "    x.(struct{ A struct{ F func(func()) } }).A.F(helper)\n"
        "    go x.(struct{ F func(func()) }).F(helper)\n"
        "    go getX().(struct{ F func(func()) }).F(helper)\n"
        "    (*(struct{ F func(func()) }))(y).F(helper)\n"
        "    x.(struct{ F []func(func()) }).F[getIdx()](helper); getIdx := 1; _ = getIdx\n"
        "    x.(struct{ F func(func()) }).F(helper); F := func() {}; helper := 1; _, _ = F, helper\n"
        "}\n"
    )
    main_go.write_text(src, encoding="utf-8")

    raw = src.encode("utf-8")
    ast_info = _collect_go_lexical_info_from_bytes(raw)
    fb_info = _collect_go_lexical_info_fallback(raw)
    assert fb_info.call_bytes_by_key == ast_info.call_bytes_by_key
    assert fb_info.call_bytes_by_line_callee == ast_info.call_bytes_by_line_callee

    # Explicit structural checks for Defects 2a, 2b, 2c in fallback call_bytes_by_key
    assert not any(
        callee in ("int", "string") for (_, callee, _) in fb_info.call_bytes_by_key
    ), "Spurious type identifiers leaked into call_bytes_by_key"
    assert (
        sum(
            1
            for (_, callee, snip) in fb_info.call_bytes_by_key
            if callee == "arrLen" and snip == "arrLen()"
        )
        == 5
    )
    assert not any(
        callee == "x" and snip in ("go x", "defer x")
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )
    assert any(
        callee == "getX" and snip == "getX()" for (_, callee, snip) in fb_info.call_bytes_by_key
    )
    assert not any(
        callee == "getX" and snip in ("go getX()", "defer getX()")
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )
    assert any(
        callee == "F" and snip == "x.(struct{ F func(func()) }).F(helper)"
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )
    assert any(
        callee == "F" and snip == "(x.(struct{ F func(func()) })).F(helper)"
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )
    assert not any(
        callee == "F" and snip == "F(helper)" for (_, callee, snip) in fb_info.call_bytes_by_key
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(main_go, "example.com/iter9b")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(caller: str, callee: str) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter9b.{caller}"
            and r.call.callee_name == callee
        ]

    assert _for_caller("CompoundPtrParenConversions", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.helper")
    ] * 6
    assert _for_caller("ArrayLengthCallsInParenTypeConversions", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.helper")
    ] * 5
    assert _for_caller("GoDeferTypeAssertions", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.helper")
    ] * 5
    assert _for_caller("GoGetXTypeAssertion", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.helper")
    ]
    assert _for_caller("TypeAssertedMemberCalls", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.helper")
    ] * 7
    assert _for_caller("TypeAssertedMemberCalls", "getX") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.getX")
    ]
    assert _for_caller("TypeAssertedMemberCalls", "getIdx") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter9b.getIdx")
    ]
    assert _for_caller("TypeAssertedMemberCalls", "F") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ] * 7


# ---------------------------------------------------------------------------
# 13. Regression Tests for Challenger Iteration 9 & Encoding Parity (M2 Iteration 10)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_multidim_index_and_chained_receiver_guard_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod
    from sdat.intelligence.resolution.call_resolver import (
        _collect_go_lexical_info_fallback,
        _collect_go_lexical_info_from_bytes,
    )

    (tmp_path / "go.mod").write_text("module example.com/iter10a\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text("package pkg\nvar FnGrid [2][2]func(func())\n", encoding="utf-8")

    main_go = tmp_path / "main.go"
    src = (
        "package main\n"
        'import (\n'
        '    "example.com/iter10a/pkg"\n'
        '    "example.com/extpkg"\n'
        ")\n"
        "type S struct { F int }\n"
        "type S2 struct { F [][]func(func()) }\n"
        "type T[U any] func()\n"
        "func F(v any) {}\n"
        "func helper() {}\n"
        "func getIdx() int { return 0 }\n"
        "func getIdx2() int { return 1 }\n"
        "func outer(a int, f func(any)) {}\n"
        "func MultiDimExtBeforeShadow() {\n"
        "    extpkg.FnGrid[0][0](helper); extpkg := 1; helper := 1; _, _ = extpkg, helper\n"
        "}\n"
        "func MultiDimPkgBeforeShadow() {\n"
        "    pkg.FnGrid[0][0](helper); pkg := 1; helper := 1; _, _ = pkg, helper\n"
        "}\n"
        "func MultiDimMethodBeforeShadow(svc S2) {\n"
        "    svc.F[0][0](helper); svc := 1; helper := 1; _, _ = svc, helper\n"
        "}\n"
        "func MultiDimLocalAndParenTargets(x any) {\n"
        "    var fn [][]func(func())\n"
        "    (fn)[0][1](helper)\n"
        "    (fn[0][1])(helper)\n"
        "    ((fn[0])[1])(helper)\n"
        "    (((fn)[0])[1])(helper)\n"
        "    x.(S2).F[getIdx()][getIdx2()](helper)\n"
        "    _ = (T[int])(helper)\n"
        "    fn[getIdx()][getIdx2()](helper); getIdx := 1; getIdx2 := 1; helper := 1; _, _, _ = getIdx, getIdx2, helper\n"
        "}\n"
        "func ChainedGuardPositiveAndNegative(x any) {\n"
        "    (F)(x.(S).F)\n"
        "    go(F)(x.(S).F)\n"
        "    defer(F)(x.(S).F)\n"
        "    ((F)[0])[1](x.(S).F)\n"
        "    F[int](x.(S).F)\n"
        '    (F)("x.(S).F")\n'
        "    outer(x.(S).F, F)\n"
        "    _ = func() (int, func(any)) { return x.(S).F, F }\n"
        "    F[0].F()\n"
        "    F().F()\n"
        "    F{}.F()\n"
        "    x.(S).F()\n"
        "    (x.(S).F)(helper)\n"
        "    x.(S).F[getIdx()][getIdx2()](helper)\n"
        "}\n"
    )
    main_go.write_text(src, encoding="utf-8")

    raw = src.encode("utf-8")
    ast_info = _collect_go_lexical_info_from_bytes(raw)
    fb_info = _collect_go_lexical_info_fallback(raw)
    assert fb_info.call_bytes_by_key == ast_info.call_bytes_by_key
    assert fb_info.call_bytes_by_line_callee == ast_info.call_bytes_by_line_callee

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter10a/pkg"), (main_go, "example.com/iter10a")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(
        caller: str, callee: str
    ) -> list[tuple[CallResolutionStatus, str | None, str]]:
        return [
            (r.status, r.target_fqn, r.resolution_path)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter10a.{caller}"
            and r.call.callee_name == callee
        ]

    # Bug 1: 2D indexing before same-line shadows
    ext_grid = _for_caller("MultiDimExtBeforeShadow", "extpkg.FnGrid")
    assert len(ext_grid) == 1
    assert ext_grid[0][0] == CallResolutionStatus.RESOLVED_EXTERNAL
    assert ext_grid[0][1] == "example.com/extpkg.FnGrid"
    assert _for_caller("MultiDimExtBeforeShadow", "helper")[0][:2] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/iter10a.helper",
    )

    pkg_grid = _for_caller("MultiDimPkgBeforeShadow", "pkg.FnGrid")
    assert len(pkg_grid) == 1
    assert pkg_grid[0][0] == CallResolutionStatus.UNRESOLVED
    assert "Exported symbol 'FnGrid' not found" in pkg_grid[0][2]
    assert _for_caller("MultiDimPkgBeforeShadow", "helper")[0][:2] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/iter10a.helper",
    )

    svc_grid = _for_caller("MultiDimMethodBeforeShadow", "svc.F")
    assert len(svc_grid) == 1
    assert svc_grid[0][0] == CallResolutionStatus.UNRESOLVED
    assert "Method 'F' not found on Go type 'S2'" in svc_grid[0][2]
    assert _for_caller("MultiDimMethodBeforeShadow", "helper")[0][:2] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/iter10a.helper",
    )

    local_helpers = _for_caller("MultiDimLocalAndParenTargets", "helper")
    assert len(local_helpers) == 7
    assert all(
        st == CallResolutionStatus.RESOLVED_LOCAL and fqn == "example.com/iter10a.helper"
        for st, fqn, _ in local_helpers
    )
    assert _for_caller("MultiDimLocalAndParenTargets", "getIdx")[0][:2] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/iter10a.getIdx",
    )
    assert _for_caller("MultiDimLocalAndParenTargets", "getIdx2")[0][:2] == (
        CallResolutionStatus.RESOLVED_LOCAL,
        "example.com/iter10a.getIdx2",
    )
    chained_s2 = _for_caller("MultiDimLocalAndParenTargets", "F")
    assert len(chained_s2) == 1
    assert chained_s2[0][0] == CallResolutionStatus.UNRESOLVED
    assert "Chained call expression" in chained_s2[0][2]

    # Bug 2: Chained-receiver guard precision
    f_calls = [
        (r.call.call_snippet, r.status, r.target_fqn, r.resolution_path)
        for r in resolved
        if r.call.caller_fqn.startswith("example.com/iter10a.ChainedGuardPositiveAndNegative")
        and r.call.callee_name == "F"
    ]
    resolved_snippets = {
        snip for snip, st, fqn, _ in f_calls
        if st == CallResolutionStatus.RESOLVED_LOCAL and fqn == "example.com/iter10a.F"
    }
    suppressed_snippets = {
        snip for snip, st, _, path in f_calls
        if st == CallResolutionStatus.UNRESOLVED and "Chained call expression" in path
    }
    assert resolved_snippets == {
        "(F)(x.(S).F)",
        "go(F)(x.(S).F)",
        "defer(F)(x.(S).F)",
        "((F)[0])[1](x.(S).F)",
        "F[int](x.(S).F)",
        '(F)("x.(S).F")',
        "(x.(S).F, F)",
        "x.(S).F, F",
        "F()",
    }
    assert suppressed_snippets == {
        "F[0].F()",
        "F().F()",
        "F{}.F()",
        "x.(S).F()",
        "(x.(S).F)(helper)",
        "x.(S).F[getIdx()][getIdx2()](helper)",
    }


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_generic_conv_make_new_decls_sigs_and_predeclared_literals(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod
    from sdat.intelligence.resolution.call_resolver import (
        _collect_go_lexical_info_fallback,
        _collect_go_lexical_info_from_bytes,
    )

    (tmp_path / "go.mod").write_text("module example.com/iter10b\ngo 1.22\n", encoding="utf-8")
    pkg_dir = tmp_path / "pkg"
    pkg_dir.mkdir()
    pkg_go = pkg_dir / "pkg.go"
    pkg_go.write_text(
        "package pkg\ntype GenFn[T any] func(func())\nfunc new(f func()) {}\n",
        encoding="utf-8",
    )

    main_go = tmp_path / "main.go"
    src = (
        "package main\n"
        'import "example.com/iter10b/pkg"\n'
        "type GenFn[T any] func(func())\n"
        "type MyStruct struct{}\n"
        "type S struct{}\n"
        "func (s S) nil() {}\n"
        "func arrLen() int { return 2 }\n"
        "func getLen() int { return 3 }\n"
        "func fnVal() int { return 4 }\n"
        "func helper() {}\n"
        "func other() {}\n"
        "func third() {}\n"
        "var topArr [arrLen()]int\n"
        "var topFn func([arrLen()]int) = helper\n"
        'const topConst = len("abc")\n'
        "type TopT [arrLen()]int\n"
        "type TopAlias = [arrLen()]int\n"
        "type TopIface interface {\n"
        "    M([arrLen()]int) func(func())\n"
        "}\n"
        "func TopSig(a [arrLen()]int) [getLen()]int {\n"
        "    return [getLen()]int{}\n"
        "}\n"
        "func Bodyless(a [arrLen()]int) [getLen()]int\n"
        "func ChainedGenConversions(a, b any) {\n"
        "    _ = pkg.GenFn[int](helper)(other)\n"
        "    _ = (GenFn[int](helper))(other)\n"
        "    _ = GenFn[int](helper)(other)(third)\n"
        "    _ = GenFn[int](a, b)(other)\n"
        "    _ = pkg.Sub.GenFn[int](helper)(other)\n"
        "    _ = GenFn[int](helper)(other); helper := 1; other := 1; _, _ = helper, other\n"
        "}\n"
        "func MakeAndNewCalls() {\n"
        "    _ = make(chan [arrLen()]int)\n"
        "    _ = make(map[[arrLen()]int][getLen()]int)\n"
        "    _ = make(chan int)\n"
        "    _ = make([]int, 0)\n"
        "    _ = make(map[string]int)\n"
        "    _ = make([]int, fnVal())\n"
        "    _ = new(int)\n"
        "    _ = new(MyStruct)\n"
        "    _ = new([arrLen()]int)\n"
        "    _ = pkg.new(helper)\n"
        "    _ = make([]func(), 0, helper); helper := 1; _ = helper\n"
        "}\n"
        "func LocalDeclsAndFuncLitSig() {\n"
        "    var locArr [arrLen()]int\n"
        "    var locFn func([getLen()]int) = helper\n"
        "    type LocT [arrLen()]int\n"
        "    type LocIface interface {\n"
        "        M([arrLen()]int) func(func())\n"
        "    }\n"
        '    _ = func(a [len("abc")]int) [getLen()]int { return [getLen()]int{} }\n'
        "    _, _ = locArr, locFn\n"
        "}\n"
        "func LocalDeclsBeforeSameLineShadow() {\n"
        "    var locArr [arrLen()]int; arrLen := 1; _ = locArr; _ = arrLen\n"
        "    var locFn func([getLen()]int) = helper; getLen := 1; helper := 1; _, _, _ = locFn, getLen, helper\n"
        "}\n"
        "func PredeclaredLiterals(s S) {\n"
        "    nil := func() {}\n"
        "    nil()\n"
        "    (nil)()\n"
        "    s.nil()\n"
        "    nil.Run()\n"
        "    true := func() {}\n"
        "    true()\n"
        "    false := func() {}\n"
        "    false()\n"
        "    iota := func() {}\n"
        "    iota()\n"
        "}\n"
    )
    main_go.write_text(src, encoding="utf-8")

    raw = src.encode("utf-8")
    ast_info = _collect_go_lexical_info_from_bytes(raw)
    fb_info = _collect_go_lexical_info_fallback(raw)
    assert fb_info.call_bytes_by_key == ast_info.call_bytes_by_key
    assert fb_info.call_bytes_by_line_callee == ast_info.call_bytes_by_line_callee
    assert fb_info.func_lit_spans_by_pos == ast_info.func_lit_spans_by_pos
    assert fb_info.func_lit_assigned_names == ast_info.func_lit_assigned_names

    # Bug 3: <returned_callable> only for the 3 non-single-conversion chains
    returned_callable_entries = [
        (line, snip)
        for (line, callee, snip) in fb_info.call_bytes_by_key
        if callee == "<returned_callable>"
    ]
    assert len(returned_callable_entries) == 3

    # Bug 4 & 5: No leaked type identifiers or spurious interface method calls
    for leaked in ("int", "string", "MyStruct", "M"):
        assert not any(
            callee == leaked for (_, callee, _) in fb_info.call_bytes_by_key
        ), f"Unexpected leaked identifier {leaked!r} in call_bytes_by_key"

    # Bug 5 & Reviewer note: top-level/local var/const/type/func/func_literal signature array-length calls captured
    arr_len_keys = [
        line for (line, callee, snip) in fb_info.call_bytes_by_key
        if callee == "arrLen" and snip == "arrLen()"
    ]
    get_len_keys = [
        line for (line, callee, snip) in fb_info.call_bytes_by_key
        if callee == "getLen" and snip == "getLen()"
    ]
    assert len(arr_len_keys) >= 12
    assert len(get_len_keys) >= 6
    assert any(
        callee == "len" and snip == 'len("abc")'
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )

    # Bug 6: Predeclared literals nil/true/false/iota are excluded from unprefixed calls & func_lit_assigned_names
    for lit_kw in ("nil", "true", "false", "iota"):
        assert not any(
            callee == lit_kw for (_, callee, _) in fb_info.call_bytes_by_key
        ), f"Unexpected unprefixed predeclared literal {lit_kw!r} in call_bytes_by_key"
        assert lit_kw not in fb_info.func_lit_assigned_names.values()
    assert any(callee == "s.nil" for (_, callee, _) in fb_info.call_bytes_by_key)
    assert any(
        callee == "Run" and snip == "nil.Run()"
        for (_, callee, snip) in fb_info.call_bytes_by_key
    )

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [(pkg_go, "example.com/iter10b/pkg"), (main_go, "example.com/iter10b")],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )
    resolved = [call_resolver.resolve_call(c) for c in calls_by_file[main_go]]

    def _for_caller(
        caller: str, callee: str
    ) -> list[tuple[CallResolutionStatus, str | None]]:
        return [
            (r.status, r.target_fqn)
            for r in resolved
            if r.call.caller_fqn == f"example.com/iter10b.{caller}"
            and r.call.callee_name == callee
        ]

    # Same-line shadows after generic conversion, make, and local decls resolve to outer symbols
    assert _for_caller("ChainedGenConversions", "other") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.other")
    ] * 6
    assert _for_caller("ChainedGenConversions", "third") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.third")
    ]
    assert _for_caller("ChainedGenConversions", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.helper")
    ]
    assert _for_caller("ChainedGenConversions", "<returned_callable>") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ] * 3
    assert _for_caller("MakeAndNewCalls", "arrLen") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.arrLen")
    ] * 3
    assert _for_caller("MakeAndNewCalls", "getLen") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.getLen")
    ]
    assert _for_caller("MakeAndNewCalls", "fnVal") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.fnVal")
    ]
    assert _for_caller("MakeAndNewCalls", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.helper")
    ] * 2
    assert _for_caller("LocalDeclsAndFuncLitSig", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.helper")
    ]
    assert _for_caller("LocalDeclsBeforeSameLineShadow", "helper") == [
        (CallResolutionStatus.RESOLVED_LOCAL, "example.com/iter10b.helper")
    ]
    # Also verify CallResolver resolves a CallEdge for var locArr [arrLen()]int before same-line arrLen := 1
    loc_arr_line = next(
        idx for idx, line_txt in enumerate(src.splitlines(), start=1)
        if "var locArr [arrLen()]int; arrLen := 1" in line_txt
    )
    loc_arr_edge = CallEdge(
        caller_fqn="example.com/iter10b.LocalDeclsBeforeSameLineShadow",
        callee_name="arrLen",
        callee_fqn=None,
        caller_file=main_go,
        line_number=loc_arr_line,
        call_snippet="arrLen()",
    )
    loc_arr_res = call_resolver.resolve_call(loc_arr_edge)
    assert loc_arr_res.status == CallResolutionStatus.RESOLVED_LOCAL
    assert loc_arr_res.target_fqn == "example.com/iter10b.arrLen"
    assert _for_caller("PredeclaredLiterals", "s.nil") == [
        (CallResolutionStatus.RESOLVED_CLASS_METHOD, "example.com/iter10b.S.nil")
    ]
    assert _for_caller("PredeclaredLiterals", "Run") == [
        (CallResolutionStatus.UNRESOLVED, None)
    ]


@pytest.mark.parametrize("use_tree_sitter", [True, False])
def test_go_non_utf8_latin1_and_multibyte_utf8_byte_offsets_ast_and_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    use_tree_sitter: bool,
) -> None:
    import sdat.intelligence.resolution.call_resolver as call_resolver_mod
    from sdat.intelligence.resolution.call_resolver import (
        _collect_go_lexical_info_fallback,
        _collect_go_lexical_info_from_bytes,
    )

    (tmp_path / "go.mod").write_text("module example.com/iter10enc\ngo 1.22\n", encoding="utf-8")

    latin1_go = tmp_path / "latin1.go"
    latin1_bytes = (
        b"package main\n"
        b"// caf\xe9 \xa9\n"
        b"func helper(s string) {}\n"
        b"func targetA() {}\n"
        b"func targetB() {}\n"
        b"func Latin1SameLine(cond bool) {\n"
        b'\tif cond { fn := func() { targetA() }; _ = fn }; /* \xe9\xa9 */ fn := func() { targetB() }; fn()\n'
        b'\thelper("caf\xe9"); helper := 1; _ = helper\n'
        b"}\n"
    )
    latin1_go.write_bytes(latin1_bytes)

    utf8_go = tmp_path / "utf8_bom_crlf.go"
    utf8_bytes = (
        "\ufeffpackage main\r\n"
        "// café € 😀 αβγ\r\n"
        "func αHelper(s string) {}\r\n"
        "func Utf8SameLine(cond bool) {\r\n"
        '\tif cond { fn := func() { targetA() }; _ = fn }; _ = "😀€"; /* α */ fn := func() { targetB() }; fn()\r\n'
        '\tαHelper("café € 😀"); αHelper := 1; _ = αHelper\r\n'
        "}\r\n"
    ).encode("utf-8")
    utf8_go.write_bytes(utf8_bytes)

    for raw in (latin1_bytes, utf8_bytes):
        ast_info = _collect_go_lexical_info_from_bytes(raw)
        fb_info = _collect_go_lexical_info_fallback(raw)
        assert fb_info.call_bytes_by_key == ast_info.call_bytes_by_key
        assert fb_info.call_bytes_by_line_callee == ast_info.call_bytes_by_line_callee
        assert fb_info.func_lit_spans_by_pos == ast_info.func_lit_spans_by_pos
        assert fb_info.func_lit_assigned_names == ast_info.func_lit_assigned_names

    extractor = GoSymbolExtractor()
    symbols_by_fqn, deps_by_file, calls_by_file, _ = _extract_go_files(
        extractor,
        [
            (latin1_go, "example.com/iter10enc"),
            (utf8_go, "example.com/iter10enc"),
        ],
    )
    if not use_tree_sitter:
        monkeypatch.setattr(call_resolver_mod, "_TREE_SITTER_AVAILABLE", False)

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=symbols_by_fqn)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=symbols_by_fqn,
        file_dependencies=deps_by_file,
    )

    lat_resolved = [call_resolver.resolve_call(c) for c in calls_by_file[latin1_go]]
    utf8_resolved = [call_resolver.resolve_call(c) for c in calls_by_file[utf8_go]]

    lat_fn = [
        r for r in lat_resolved
        if r.call.caller_fqn == "example.com/iter10enc.Latin1SameLine"
        and r.call.callee_name == "fn"
    ]
    assert len(lat_fn) == 1
    assert lat_fn[0].status == CallResolutionStatus.RESOLVED_LOCAL
    assert lat_fn[0].target_fqn is not None
    assert lat_fn[0].target_fqn.startswith("example.com/iter10enc.Latin1SameLine.<func_literal>@L7_C")

    lat_helper = [
        r for r in lat_resolved
        if r.call.caller_fqn == "example.com/iter10enc.Latin1SameLine"
        and r.call.callee_name == "helper"
    ]
    assert len(lat_helper) == 1
    assert lat_helper[0].status == CallResolutionStatus.RESOLVED_LOCAL
    assert lat_helper[0].target_fqn == "example.com/iter10enc.helper"

    utf8_fn = [
        r for r in utf8_resolved
        if r.call.caller_fqn == "example.com/iter10enc.Utf8SameLine"
        and r.call.callee_name == "fn"
    ]
    assert len(utf8_fn) == 1
    assert utf8_fn[0].status == CallResolutionStatus.RESOLVED_LOCAL
    assert utf8_fn[0].target_fqn is not None
    assert utf8_fn[0].target_fqn.startswith("example.com/iter10enc.Utf8SameLine.<func_literal>@L5_C")

    utf8_helper = [
        r for r in utf8_resolved
        if r.call.caller_fqn == "example.com/iter10enc.Utf8SameLine"
        and r.call.callee_name == "αHelper"
    ]
    assert len(utf8_helper) == 1
    assert utf8_helper[0].status == CallResolutionStatus.RESOLVED_LOCAL
    assert utf8_helper[0].target_fqn == "example.com/iter10enc.αHelper"




