"""Tests for orchestrator Go AST intelligence routing, exclusions, and determinism."""

from __future__ import annotations

import subprocess
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from sdat.config import SDATConfig
from sdat.intelligence.parser.ts_extractor import TypeScriptSymbolExtractor
from sdat.orchestrator import run_audit_pipeline
from sdat.swarm.orchestrator import SwarmOrchestrator


def _spy_swarm_context(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    captured: list[dict[str, Any]] = []
    orig_run_swarm = SwarmOrchestrator.run_swarm

    def wrapped(self: SwarmOrchestrator, agents: Any, project_context: dict[str, Any]) -> Any:
        captured.append(project_context)
        return orig_run_swarm(self, agents, project_context)

    monkeypatch.setattr(SwarmOrchestrator, "run_swarm", wrapped)
    return captured


def test_orchestrator_go_routing_with_go_mod_packages_and_replace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "go_repo"
    (repo / "internal" / "svc").mkdir(parents=True)
    (repo / "libs" / "shared").mkdir(parents=True)

    (repo / "go.mod").write_text(
        "module github.com/example/app\n\n"
        "go 1.22\n\n"
        "replace example.com/shared => ./libs/shared\n",
        encoding="utf-8",
    )
    (repo / "libs" / "shared" / "util.go").write_text(
        "package shared\n\nfunc Ping() string {\n\treturn \"pong\"\n}\n",
        encoding="utf-8",
    )
    (repo / "internal" / "svc" / "service.go").write_text(
        "package svc\n\nimport \"example.com/shared\"\n\n"
        "func NewService() string {\n\treturn shared.Ping()\n}\n",
        encoding="utf-8",
    )
    (repo / "internal" / "svc" / "repo.go").write_text(
        "package svc\n\nfunc LoadItem() string {\n\treturn \"item\"\n}\n",
        encoding="utf-8",
    )
    (repo / "main.go").write_text(
        "package main\n\nimport \"github.com/example/app/internal/svc\"\n\n"
        "func main() {\n\t_ = svc.NewService()\n}\n",
        encoding="utf-8",
    )

    captured = _spy_swarm_context(monkeypatch)
    result = run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )

    assert result.telemetry is not None
    assert result.telemetry.failed_agents == []
    assert len(captured) == 1

    ctx = captured[0]
    assert ctx["intelligence_metadata"]["has_graph"] is True
    kg = ctx["knowledge_graph"]
    assert kg.get_symbol("github.com/example/app.main") is not None
    assert kg.get_symbol("github.com/example/app/internal/svc.NewService") is not None
    assert kg.get_symbol("github.com/example/app/internal/svc.LoadItem") is not None
    assert kg.get_symbol("example.com/shared.Ping") is not None

    deps = kg.get_file_dependencies(repo / "internal" / "svc" / "service.go")
    assert (repo / "libs" / "shared" / "util.go").resolve() in deps

    callees = {c.identifier for c in kg.get_callees("github.com/example/app.main")}
    assert "github.com/example/app/internal/svc.NewService" in callees
    assert ctx["context_retriever"] is not None
    assert isinstance(ctx["bundles"], list)


def test_orchestrator_routes_go_intelligence_fixture_and_excludes_vendor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = Path("tests/fixtures/go_intelligence_project")
    captured = _spy_swarm_context(monkeypatch)

    result = run_audit_pipeline(
        target_root=fixture,
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )

    assert result.total_decisions > 0
    assert result.inventory_path is not None and Path(result.inventory_path).exists()
    assert result.gaps_path is not None and Path(result.gaps_path).exists()
    assert result.misconfigurations_path is not None and Path(result.misconfigurations_path).exists()
    assert result.telemetry is not None
    assert not any(f.get("agent_id") == "intelligence_engine" for f in result.telemetry.failed_agents)

    ctx = captured[0]
    assert ctx["intelligence_metadata"]["has_graph"] is True
    assert ctx["intelligence_metadata"]["total_symbols"] >= 25

    kg = ctx["knowledge_graph"]
    assert kg.get_symbol("example.com/intelligo/cmd/server.main") is not None
    assert kg.get_symbol("example.com/intelligo/pkg/store.RedisStore") is not None
    assert kg.get_symbol("example.com/intelligo/pkg/store.OpenDB") is not None
    assert kg.get_symbol("example.com/shared.AuditLogger.LogEvent") is not None

    # Vendor strictly excluded from both KnowledgeGraph and EvidenceFacts
    assert not any("VendoredOnly" in fqn for fqn in kg._symbols_by_fqn)
    assert not any("vendor" in f.file_path.parts for f in ctx["evidence_facts"])

    cache_bundle = ctx["context_retriever"].retrieve_context_for_concept("F-01", "foundation.caching")
    assert any("RedisStore" in s["fully_qualified_name"] for s in cache_bundle.relevant_symbols)


def test_orchestrator_go_routing_without_go_mod(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Existing go_project fixture (no go.mod, root package main)
    captured_fixture = _spy_swarm_context(monkeypatch)
    run_audit_pipeline(
        target_root=Path("tests/fixtures/go_project"),
        output_dir=tmp_path / "out_fixture",
        enable_ai=False,
        enable_cache=False,
    )
    kg_fixture = captured_fixture[-1]["knowledge_graph"]
    assert kg_fixture.get_symbol("main.NewServer") is not None
    assert kg_fixture.get_symbol("main.CacheService.Get") is not None

    # 2. Multi-directory go.mod-less repo avoids package main FQN collision
    repo = tmp_path / "nomod_repo"
    (repo / "cmd" / "a").mkdir(parents=True)
    (repo / "cmd" / "b").mkdir(parents=True)
    (repo / "main.go").write_text("package main\n\nfunc main() {}\n", encoding="utf-8")
    (repo / "cmd" / "a" / "main.go").write_text("package main\n\nfunc main() {}\n", encoding="utf-8")
    (repo / "cmd" / "b" / "main.go").write_text("package main\n\nfunc main() {}\n", encoding="utf-8")

    run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out_nomod",
        enable_ai=False,
        enable_cache=False,
    )
    kg_nomod = captured_fixture[-1]["knowledge_graph"]
    assert kg_nomod.get_symbol("main.main") is not None
    assert kg_nomod.get_symbol("cmd/a.main") is not None
    assert kg_nomod.get_symbol("cmd/b.main") is not None


def test_orchestrator_go_vendor_excluded_and_nested_go_mod(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "nested_repo"
    (repo / "vendor" / "ext").mkdir(parents=True)
    (repo / "services" / "worker").mkdir(parents=True)

    (repo / "go.mod").write_text("module example.com/root\n\ngo 1.22\n", encoding="utf-8")
    (repo / "root.go").write_text("package root\n\nfunc Boot() {}\n", encoding="utf-8")
    (repo / "vendor" / "ext" / "ext.go").write_text("package ext\n\nfunc Hidden() {}\n", encoding="utf-8")
    (repo / "services" / "worker" / "go.mod").write_text(
        "module example.com/worker\n\ngo 1.22\n",
        encoding="utf-8",
    )
    (repo / "services" / "worker" / "run.go").write_text("package worker\n\nfunc Run() {}\n", encoding="utf-8")

    captured = _spy_swarm_context(monkeypatch)
    run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )

    kg = captured[0]["knowledge_graph"]
    assert kg.get_symbol("example.com/root.Boot") is not None
    assert kg.get_symbol("example.com/worker.Run") is not None
    assert not any("Hidden" in fqn for fqn in kg._symbols_by_fqn)


def test_orchestrator_go_file_size_limit_enforced(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "size_repo"
    repo.mkdir()
    (repo / "go.mod").write_text("module example.com/sized\n\ngo 1.22\n", encoding="utf-8")
    (repo / "main.go").write_text("package main\n\nfunc SmallFn() {}\n", encoding="utf-8")
    pad = "// " + ("x" * 1020) + "\n"
    (repo / "huge.go").write_text(
        "package main\n\nfunc HugeFn() {}\n" + (pad * 1100),
        encoding="utf-8",
    )

    captured = _spy_swarm_context(monkeypatch)
    cfg = SDATConfig(source_path=repo, file_size_limit_mb=1)
    run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out",
        config=cfg,
        enable_ai=False,
        enable_cache=False,
    )

    kg = captured[0]["knowledge_graph"]
    assert kg.get_symbol("example.com/sized.SmallFn") is not None
    assert kg.get_symbol("example.com/sized.HugeFn") is None
    assert not any(f.file_path.name == "huge.go" for f in captured[0]["evidence_facts"])


def test_orchestrator_go_determinism(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = Path("tests/fixtures/go_intelligence_project")
    captured = _spy_swarm_context(monkeypatch)

    run_audit_pipeline(
        target_root=fixture,
        output_dir=tmp_path / "out1",
        enable_ai=False,
        enable_cache=False,
    )
    run_audit_pipeline(
        target_root=fixture,
        output_dir=tmp_path / "out2",
        enable_ai=False,
        enable_cache=False,
    )

    kg1 = captured[0]["knowledge_graph"]
    kg2 = captured[1]["knowledge_graph"]

    assert list(kg1._symbols_by_fqn.keys()) == list(kg2._symbols_by_fqn.keys())
    assert sorted(kg1.dependency_graph.edges.keys()) == sorted(kg2.dependency_graph.edges.keys())
    assert [
        (k, e.status.value) for k, e in sorted(kg1.call_graph.edges.items())
    ] == [
        (k, e.status.value) for k, e in sorted(kg2.call_graph.edges.items())
    ]


def test_orchestrator_polyglot_python_ts_go_non_regression(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "poly_repo"
    (repo / "cmd").mkdir(parents=True)
    (repo / "go.mod").write_text("module example.com/poly\n\ngo 1.22\n", encoding="utf-8")
    (repo / "app.py").write_text("def py_handler():\n    return 1\n", encoding="utf-8")
    (repo / "web.ts").write_text("export function tsHandler(): number { return 2; }\n", encoding="utf-8")
    (repo / "cmd" / "server.go").write_text("package main\n\nfunc GoServer() {}\n", encoding="utf-8")

    captured = _spy_swarm_context(monkeypatch)
    run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )

    kg = captured[0]["knowledge_graph"]
    assert kg.get_symbol("app.py_handler") is not None
    assert kg.get_symbol("example.com/poly/cmd.GoServer") is not None
    if TypeScriptSymbolExtractor().available:
        assert kg.get_symbol("web.tsHandler") is not None


def test_orchestrator_go_offline_no_subprocess(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _no_subprocess(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("Orchestrator Go audit must not invoke subprocesses")

    def _no_network(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("Orchestrator Go audit must remain strictly offline")

    monkeypatch.setattr(subprocess, "run", _no_subprocess)
    monkeypatch.setattr(subprocess, "Popen", _no_subprocess)
    monkeypatch.setattr(urllib.request, "urlopen", _no_network)

    captured = _spy_swarm_context(monkeypatch)
    run_audit_pipeline(
        target_root=Path("tests/fixtures/go_intelligence_project"),
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )
    assert captured[0]["intelligence_metadata"]["has_graph"] is True


def test_orchestrator_go_external_test_package_namespace_isolation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "exttest_repo"
    (repo / "pkg" / "store").mkdir(parents=True)
    (repo / "pkg" / "onlytest").mkdir(parents=True)
    (repo / "pkg" / "my_test").mkdir(parents=True)

    (repo / "go.mod").write_text("module example.com/exttest\n\ngo 1.22\n", encoding="utf-8")
    (repo / "pkg" / "store" / "store.go").write_text(
        "package store\n\n"
        "func helper() string {\n\treturn \"prod\"\n}\n\n"
        "func NewStore() string {\n\treturn helper()\n}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "store" / "int_test.go").write_text(
        "package store\n\n"
        "func TestInternal() string {\n\treturn helper()\n}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "store" / "ext_test.go").write_text(
        "package store_test\n\n"
        "import \"example.com/exttest/pkg/store\"\n\n"
        "func helper() string {\n\treturn \"test\"\n}\n\n"
        "func TestExt() string {\n\t_ = store.NewStore()\n\treturn helper()\n}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "onlytest" / "only_test.go").write_text(
        "package onlytest_test\n\n"
        "func TestOnly() {}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "my_test" / "a.go").write_text(
        "package my_test\n\n"
        "func ProdFn() {}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "my_test" / "a_test.go").write_text(
        "package my_test\n\n"
        "func TestInternalMyTest() {\n\tProdFn()\n}\n",
        encoding="utf-8",
    )
    (repo / "pkg" / "my_test" / "ext_test.go").write_text(
        "package my_test_test\n\n"
        "import \"example.com/exttest/pkg/my_test\"\n\n"
        "func TestExternalMyTest() {\n\tmy_test.ProdFn()\n}\n",
        encoding="utf-8",
    )

    captured = _spy_swarm_context(monkeypatch)
    result = run_audit_pipeline(
        target_root=repo,
        output_dir=tmp_path / "out",
        enable_ai=False,
        enable_cache=False,
    )

    assert result.telemetry is not None
    assert not any(f.get("agent_id") == "intelligence_engine" for f in result.telemetry.failed_agents)

    kg = captured[0]["knowledge_graph"]

    prod_helper = kg.get_symbol("example.com/exttest/pkg/store.helper")
    assert prod_helper is not None
    assert prod_helper.file_path.name == "store.go"

    ext_helper = kg.get_symbol("example.com/exttest/pkg/store_test.helper")
    assert ext_helper is not None
    assert ext_helper.file_path.name == "ext_test.go"

    store_mod = kg.get_symbol("example.com/exttest/pkg/store")
    assert store_mod is not None
    assert store_mod.file_path.name == "store.go"
    ext_mod = kg.get_symbol("example.com/exttest/pkg/store_test")
    assert ext_mod is not None
    assert ext_mod.file_path.name == "ext_test.go"
    assert ext_mod.name == "store_test"

    new_store_callees = {c.identifier for c in kg.get_callees("example.com/exttest/pkg/store.NewStore")}
    assert "example.com/exttest/pkg/store.helper" in new_store_callees
    assert not any(c.startswith("<unresolved>:") for c in new_store_callees)

    int_test_callees = {c.identifier for c in kg.get_callees("example.com/exttest/pkg/store.TestInternal")}
    assert "example.com/exttest/pkg/store.helper" in int_test_callees

    ext_test_callees = {c.identifier for c in kg.get_callees("example.com/exttest/pkg/store_test.TestExt")}
    assert "example.com/exttest/pkg/store.NewStore" in ext_test_callees
    assert "example.com/exttest/pkg/store_test.helper" in ext_test_callees

    only_mod = kg.get_symbol("example.com/exttest/pkg/onlytest_test")
    assert only_mod is not None
    assert only_mod.file_path.name == "only_test.go"
    assert only_mod.name == "onlytest_test"
    assert kg.get_symbol("example.com/exttest/pkg/onlytest_test.TestOnly") is not None
    assert kg.get_symbol("example.com/exttest/pkg/onlytest.TestOnly") is None

    assert kg.get_symbol("example.com/exttest/pkg/my_test.TestInternalMyTest") is not None
    assert kg.get_symbol("example.com/exttest/pkg/my_test_test.TestExternalMyTest") is not None
    my_int_callees = {c.identifier for c in kg.get_callees("example.com/exttest/pkg/my_test.TestInternalMyTest")}
    assert "example.com/exttest/pkg/my_test.ProdFn" in my_int_callees
    my_ext_callees = {c.identifier for c in kg.get_callees("example.com/exttest/pkg/my_test_test.TestExternalMyTest")}
    assert "example.com/exttest/pkg/my_test.ProdFn" in my_ext_callees
