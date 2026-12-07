"""Integration tests for Go deep AST integration into ProjectKnowledgeGraph,
ContextRetriever, AgentContextBundle, and EvidenceAggregator.
"""

from __future__ import annotations

import json
import subprocess
import time
import tracemalloc
import urllib.request
from pathlib import Path

import pytest

from sdat.evidence.aggregator import EvidenceAggregator
from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.models import SymbolDefinition, SymbolKind
from sdat.intelligence.parser.go_extractor import GoSymbolExtractor
from sdat.intelligence.query.context_retriever import AgentContextBundle, ContextRetriever
from sdat.intelligence.resolution.call_resolver import CallResolutionStatus
from sdat.intelligence.resolution.go_mod import GoModInfo, parse_go_mod
from sdat.orchestrator import _resolve_go_module_prefix
from sdat.scanners.go import GoScanner

FIXTURE_ROOT = Path(__file__).resolve().parents[2] / "fixtures" / "go_intelligence_project"


def _build_go_knowledge_graph(
    fixture_root: Path = FIXTURE_ROOT,
    *,
    reverse_file_order: bool = False,
    max_file_bytes: int = 5 * 1024 * 1024,
) -> ProjectKnowledgeGraph:
    extractor = GoSymbolExtractor(max_file_bytes=max_file_bytes)
    assert extractor.available, "tree-sitter-go must be available offline in test env"

    go_mod_cache: dict[Path, GoModInfo | None] = {}
    go_files = sorted(
        [p for p in fixture_root.rglob("*.go") if "vendor" not in p.parts],
        key=lambda p: (p.name.endswith("_test.go"), p.as_posix()),
        reverse=reverse_file_order,
    )

    symbols_by_fqn: dict[str, SymbolDefinition] = {}
    deps_by_file = {}
    calls_by_file = {}

    for path in go_files:
        prefix = _resolve_go_module_prefix(path, fixture_root, go_mod_cache, parse_go_mod)
        parsed = extractor.extract_file(path, module_prefix=prefix)
        for sym in parsed.symbols:
            if sym.kind == SymbolKind.MODULE and sym.fully_qualified_name in symbols_by_fqn:
                continue
            symbols_by_fqn[sym.fully_qualified_name] = sym
        if parsed.dependencies:
            deps_by_file[path] = parsed.dependencies
        if parsed.calls:
            calls_by_file[path] = parsed.calls

    return ProjectKnowledgeGraph.build(
        target_root=fixture_root,
        symbols_by_fqn=symbols_by_fqn,
        dependencies_by_file=deps_by_file,
        calls_by_file=calls_by_file,
    )


def test_go_knowledge_graph_symbol_index_and_multi_file_package() -> None:
    pkg = _build_go_knowledge_graph()

    assert pkg.total_files >= 8
    assert pkg.total_symbols >= 25

    # Multi-file package pkg/store shares package FQN prefix across cache.go & repo.go
    store_mod = pkg.get_symbol("example.com/intelligo/pkg/store")
    assert store_mod is not None
    assert store_mod.kind == SymbolKind.MODULE
    assert store_mod.file_path.resolve() == (FIXTURE_ROOT / "pkg" / "store" / "cache.go").resolve()

    for expected_fqn in (
        "example.com/intelligo/pkg/store.RedisStore",
        "example.com/intelligo/pkg/store.RedisStore.Get",
        "example.com/intelligo/pkg/store.NewRedisStore",
        "example.com/intelligo/pkg/store.OpenDB",
        "example.com/intelligo/pkg/store.Box",
        "example.com/intelligo/pkg/store.MapItems",
        "example.com/intelligo/pkg/store.TestNormalizeKey",
    ):
        assert pkg.get_symbol(expected_fqn) is not None, f"Missing symbol {expected_fqn}"

    # Interface, method_elem, type alias, named type, value/pointer receivers, generics, visibility
    verifier_iface = pkg.get_symbol("example.com/intelligo/pkg/auth.TokenVerifier")
    assert verifier_iface is not None
    assert verifier_iface.kind == SymbolKind.INTERFACE

    iface_verify = pkg.get_symbol("example.com/intelligo/pkg/auth.TokenVerifier.Verify")
    assert iface_verify is not None
    assert iface_verify.kind == SymbolKind.METHOD
    assert "interface_method" in iface_verify.decorators

    audited_iface = pkg.get_symbol("example.com/intelligo/pkg/auth.AuditedVerifier")
    assert audited_iface is not None
    assert "TokenVerifier" in audited_iface.base_classes

    header_alias = pkg.get_symbol("example.com/intelligo/pkg/auth.HeaderMap")
    assert header_alias is not None
    assert "type_alias" in header_alias.decorators

    role_type = pkg.get_symbol("example.com/intelligo/pkg/auth.RoleID")
    assert role_type is not None
    assert "type_def" in role_type.decorators

    ptr_verify = pkg.get_symbol("example.com/intelligo/pkg/auth.StaticVerifier.Verify")
    assert ptr_verify is not None
    assert any(d.startswith("receiver:*StaticVerifier") for d in ptr_verify.decorators)
    assert "exported" in ptr_verify.decorators

    val_issuer = pkg.get_symbol("example.com/intelligo/pkg/auth.StaticVerifier.IssuerName")
    assert val_issuer is not None
    assert any(d.startswith("receiver:StaticVerifier") for d in val_issuer.decorators)

    unexported_claims = pkg.get_symbol("example.com/intelligo/pkg/auth.StaticVerifier.claims")
    assert unexported_claims is not None
    assert "unexported" in unexported_claims.decorators

    box_sym = pkg.get_symbol("example.com/intelligo/pkg/store.Box")
    assert box_sym is not None
    assert any(d.startswith("type_params:") for d in box_sym.decorators)

    # Nested func_literal captured
    nested_literals = [s for s in pkg._symbols_by_fqn.values() if s.is_nested]
    assert len(nested_literals) >= 3

    # Broken Go partial recovery and empty file safety
    assert pkg.get_symbol("example.com/intelligo/pkg/broken.ValidBefore") is not None
    assert pkg.get_symbol("example.com/intelligo/pkg/broken.ValidBeforeFn") is not None
    assert pkg.get_symbol("example.com/intelligo/pkg/broken.ValidAfterFn") is not None
    assert pkg.get_file_symbols(FIXTURE_ROOT / "pkg" / "broken" / "empty.go") == []

    # Vendor strictly excluded
    assert not any("VendoredOnly" in fqn for fqn in pkg._symbols_by_fqn)


def test_go_dependency_graph_gomod_replace_external_and_cycles() -> None:
    pkg = _build_go_knowledge_graph()

    main_go = (FIXTURE_ROOT / "cmd" / "server" / "main.go").resolve()
    cache_go = (FIXTURE_ROOT / "pkg" / "store" / "cache.go").resolve()
    verifier_go = (FIXTURE_ROOT / "pkg" / "auth" / "verifier.go").resolve()
    logger_go = (FIXTURE_ROOT / "local" / "shared" / "logger.go").resolve()
    cycle_a = (FIXTURE_ROOT / "pkg" / "cycle_a" / "a.go").resolve()
    cycle_b = (FIXTURE_ROOT / "pkg" / "cycle_b" / "b.go").resolve()

    main_deps = pkg.get_file_dependencies(main_go)
    assert cache_go in main_deps
    assert verifier_go in main_deps
    assert cycle_a in main_deps
    assert logger_go in main_deps

    # Both cache.go and main.go depend on local/shared/logger.go via go.mod replace
    logger_dependents = pkg.get_file_dependents(logger_go)
    assert cache_go in logger_dependents
    assert main_go in logger_dependents

    # Stdlib and external modules remain external nodes
    assert "external:fmt" in pkg.dependency_graph.nodes
    assert "external:github.com/redis/go-redis/v9" in pkg.dependency_graph.nodes
    assert "external:golang.org/x/sync/errgroup" in pkg.dependency_graph.nodes

    # Circular package dependencies detected cleanly without infinite loop
    cycles = pkg.dependency_graph.find_cycles()
    cycle_sets = [set(c) for c in cycles]
    assert {str(cycle_a), str(cycle_b)} in cycle_sets

    impact_b = pkg.get_dependency_impact(cycle_b)
    assert cycle_a in impact_b
    assert main_go in impact_b


def test_go_call_graph_resolution_recursion_and_status_distinction() -> None:
    pkg = _build_go_knowledge_graph()
    edges = pkg.call_graph.edges

    main_fqn = "example.com/intelligo/cmd/server.main"
    handler_fqn = "example.com/intelligo/cmd/server.HandleRequest"

    # Direct, cross-package, aliased, goroutine, defer, anonymous IIFE
    main_callees = {c.identifier for c in pkg.get_callees(main_fqn)}
    assert handler_fqn in main_callees
    assert "example.com/intelligo/cmd/server.countdown" in main_callees
    assert "example.com/intelligo/cmd/server.backgroundWorker" in main_callees
    assert "example.com/intelligo/pkg/cycle_a.Ping" in main_callees
    assert "example.com/intelligo/pkg/store.NewRedisStore" in main_callees
    assert any("<func_literal>@" in c for c in main_callees)

    # Interface method, promoted embedded struct, promoted replace struct, generic, builtin
    assert (
        edges[(handler_fqn, "example.com/intelligo/pkg/auth.TokenVerifier.Verify")].status
        == CallResolutionStatus.RESOLVED_INTERNAL
    )
    assert (
        edges[(handler_fqn, "example.com/intelligo/pkg/store.BaseModel.ID")].status
        == CallResolutionStatus.RESOLVED_INTERNAL
    )
    assert (
        edges[(handler_fqn, "example.com/shared.AuditLogger.LogEvent")].status
        == CallResolutionStatus.RESOLVED_INTERNAL
    )
    assert (
        edges[(handler_fqn, "example.com/intelligo/pkg/store.MapItems")].status
        == CallResolutionStatus.RESOLVED_INTERNAL
    )
    assert (
        edges[(handler_fqn, "builtin.len")].status
        == CallResolutionStatus.RESOLVED_EXTERNAL
    )
    assert pkg.call_graph.nodes["builtin.len"].is_external is True

    # Dot-imported FormatTag resolved via nested wrap and goroutine func_literal
    wrap_callees = {c.identifier for c in pkg.get_callees(f"{handler_fqn}.wrap")}
    assert "example.com/shared.FormatTag" in wrap_callees

    # Same-package cross-file call (cache.go -> repo.go) & same-file method call
    get_fqn = "example.com/intelligo/pkg/store.RedisStore.Get"
    assert (
        edges[(get_fqn, "example.com/intelligo/pkg/store.normalizeKey")].status
        == CallResolutionStatus.RESOLVED_INTERNAL
    )
    assert (
        edges[(get_fqn, "example.com/intelligo/pkg/store.RedisStore.internalCheck")].status
        == CallResolutionStatus.RESOLVED_CLASS_METHOD
    )

    # Unresolved & ambiguous distinction
    assert edges[(handler_fqn, "<unresolved>:Get")].status == CallResolutionStatus.UNRESOLVED
    assert edges[(handler_fqn, "<unresolved>:SharedHelper")].status == CallResolutionStatus.AMBIGUOUS
    assert (
        edges[("example.com/intelligo/pkg/store.ProbeDual", "<unresolved>:d.Conflict")].status
        == CallResolutionStatus.AMBIGUOUS
    )

    # Direct & mutual recursion terminate cleanly
    countdown_paths = pkg.call_graph.trace_paths("example.com/intelligo/cmd/server.countdown", max_depth=6)
    assert countdown_paths == [
        (
            "example.com/intelligo/cmd/server.countdown",
            "example.com/intelligo/cmd/server.countdown",
        )
    ]

    flows = pkg.trace_flow(main_fqn, max_depth=8)
    assert any(
        "example.com/intelligo/pkg/cycle_a.Ping" in f.call_stack
        and "example.com/intelligo/pkg/cycle_b.Pong" in f.call_stack
        for f in flows
    )
    assert any("example.com/intelligo/pkg/store.NewRedisStore" in f.data_stores_accessed for f in flows)

    entrypoint_fqns = {e.fully_qualified_name for e in pkg.get_entrypoints()}
    assert main_fqn in entrypoint_fqns


def test_go_context_retriever_and_evidence_aggregator_integration(tmp_path: Path) -> None:
    pkg = _build_go_knowledge_graph()

    # EvidenceAggregator consumes GoScanner facts
    scanner = GoScanner()
    facts = []
    for path in scanner.discover_files(FIXTURE_ROOT):
        facts.extend(scanner.scan_file_evidence(path))

    aggregator = EvidenceAggregator()
    bundles = {b.concept_id: b for b in aggregator.aggregate(facts)}

    assert "foundation.caching" in bundles
    caching_subjects = {(f.kind.value, f.subject) for f in bundles["foundation.caching"].facts}
    assert ("import", "github.com/redis/go-redis") in caching_subjects
    assert ("instantiation", "redis.NewClient") in caching_subjects
    assert ("absent_pattern", "ttl") in caching_subjects

    assert "foundation.connection-pooling" in bundles
    assert "resilience.timeouts" in bundles

    chained = aggregator.find_call_chains(facts, "redis", knowledge_graph=pkg)
    assert len(chained) > 0
    assert any("redis" in f.subject.lower() for f in chained)

    # ContextRetriever builds bounded, JSON-serializable AgentContextBundle
    retriever = ContextRetriever(
        knowledge_graph=pkg,
        max_symbols=25,
        max_calls=30,
        max_flows=5,
    )
    bundle = retriever.retrieve_context_for_concept("F-01", "foundation.caching")
    assert isinstance(bundle, AgentContextBundle)
    assert len(bundle.relevant_symbols) <= 25
    assert len(bundle.related_calls) <= 30
    assert len(bundle.execution_flows) <= 5

    sym_fqns = {s["fully_qualified_name"] for s in bundle.relevant_symbols}
    assert "example.com/intelligo/pkg/store.RedisStore" in sym_fqns
    assert "example.com/intelligo/pkg/store.NewRedisStore" in sym_fqns
    assert "example.com/intelligo/pkg/cycle_a.Ping" not in sym_fqns
    assert len(bundle.relevant_files) >= 1
    assert len(bundle.upstream_dependencies) >= 1
    assert len(bundle.downstream_dependents) >= 1

    serialized = json.dumps(bundle.to_dict())
    assert "RedisStore" in serialized

    # Secret hygiene: docstrings containing sensitive patterns are redacted
    secret_go = tmp_path / "secret_doc.go"
    secret_go.write_text(
        "package docdemo\n\n"
        "// CacheClient connects using bearer: demo_val_1234\n"
        "type CacheClient struct{}\n",
        encoding="utf-8",
    )
    parsed = GoSymbolExtractor().extract_file(secret_go, module_prefix="example.com/docdemo")
    secret_pkg = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn={s.fully_qualified_name: s for s in parsed.symbols},
        dependencies_by_file={},
        calls_by_file={},
    )
    sec_bundle = ContextRetriever(secret_pkg).retrieve_context_for_concept("F-01", "foundation.caching")
    assert sec_bundle.relevant_symbols
    doc = sec_bundle.relevant_symbols[0]["docstring"] or ""
    assert "demo_val_1234" not in doc
    assert "[REDACTED]" in doc


def test_go_knowledge_graph_determinism_perf_size_guard_and_no_subprocess(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _no_subprocess(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise AssertionError("Go intelligence must be strictly static (no subprocess execution)")

    def _no_network(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise AssertionError("Go intelligence must remain strictly offline (no network access)")

    monkeypatch.setattr(subprocess, "run", _no_subprocess)
    monkeypatch.setattr(subprocess, "Popen", _no_subprocess)
    monkeypatch.setattr(urllib.request, "urlopen", _no_network)

    tracemalloc.start()
    t0 = time.perf_counter()
    pkg1 = _build_go_knowledge_graph(reverse_file_order=False)
    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert elapsed < 5.0
    assert peak_bytes < 100 * 1024 * 1024

    pkg2 = _build_go_knowledge_graph(reverse_file_order=False)
    pkg_rev = _build_go_knowledge_graph(reverse_file_order=True)

    assert sorted(pkg1._symbols_by_fqn.keys()) == sorted(pkg_rev._symbols_by_fqn.keys())
    assert sorted(pkg1.dependency_graph.nodes.keys()) == sorted(pkg_rev.dependency_graph.nodes.keys())
    assert sorted(pkg1.dependency_graph.edges.keys()) == sorted(pkg_rev.dependency_graph.edges.keys())
    assert sorted(pkg1.call_graph.edges.keys()) == sorted(pkg_rev.call_graph.edges.keys())
    assert [
        (k, e.status.value) for k, e in sorted(pkg1.call_graph.edges.items())
    ] == [
        (k, e.status.value) for k, e in sorted(pkg_rev.call_graph.edges.items())
    ]
    assert pkg1.dependency_graph.find_cycles() == pkg_rev.dependency_graph.find_cycles()
    assert [f.to_dict() for f in pkg1.trace_flow("example.com/intelligo/cmd/server.main")] == [
        f.to_dict() for f in pkg_rev.trace_flow("example.com/intelligo/cmd/server.main")
    ]

    bundle1 = ContextRetriever(pkg1).retrieve_context_for_concept("F-01", "foundation.caching").to_dict()
    bundle2 = ContextRetriever(pkg2).retrieve_context_for_concept("F-01", "foundation.caching").to_dict()
    assert bundle1 == bundle2

    # File size guard enforcement
    small_go = tmp_path / "oversized.go"
    small_go.write_text("package main\n\nfunc Hello() {}\n" * 10, encoding="utf-8")
    tiny_res = GoSymbolExtractor(max_file_bytes=32).extract_file(small_go, module_prefix="example.com/tiny")
    assert tiny_res.symbols == ()
    assert len(tiny_res.errors) == 1
    assert "max_file_bytes" in tiny_res.errors[0].message
