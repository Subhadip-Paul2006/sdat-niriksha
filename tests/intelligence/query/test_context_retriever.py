"""Tests for ContextRetriever and Orchestrator Intelligence Integration."""

from pathlib import Path

from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor
from sdat.intelligence.query.context_retriever import ContextRetriever
from sdat.orchestrator import run_audit_pipeline


def test_context_retriever_concept_bounding_and_sanitization(tmp_path: Path):
    f_cache = tmp_path / "cache_service.py"
    f_cache.write_text(
        "class CacheManager:\n"
        "    '''Manages redis connection with password='super_secret_password_123'.'''\n"
        "    def set_cache(self, key: str, val: str):\n"
        "        pass\n",
        encoding="utf-8",
    )

    f_auth = tmp_path / "auth_service.py"
    f_auth.write_text(
        "class AuthManager:\n"
        "    def login(self, u: str, p: str):\n"
        "        pass\n",
        encoding="utf-8",
    )

    extractor = PythonSymbolExtractor()
    c_res = extractor.extract_file(f_cache, module_prefix="cache_service")
    a_res = extractor.extract_file(f_auth, module_prefix="auth_service")

    symbols_map = {s.fully_qualified_name: s for s in list(c_res.symbols) + list(a_res.symbols)}
    pkg = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_map,
        dependencies_by_file={},
        calls_by_file={},
    )

    retriever = ContextRetriever(knowledge_graph=pkg, max_symbols=5)

    # 1. Retrieve for 'foundation.caching'
    bundle = retriever.retrieve_context_for_concept(
        agent_id="F-01",
        concept_id="foundation.caching",
    )

    assert bundle.agent_id == "F-01"
    assert bundle.concept_id == "foundation.caching"
    assert len(bundle.relevant_symbols) == 2  # CacheManager and set_cache
    sym_names = [s["name"] for s in bundle.relevant_symbols]
    assert "CacheManager" in sym_names
    assert "AuthManager" not in sym_names  # Unrelated concept symbol excluded!

    # 2. Check secret redaction
    cm_sym = [s for s in bundle.relevant_symbols if s["name"] == "CacheManager"][0]
    assert "super_secret_password_123" not in cm_sym["docstring"]
    assert "[REDACTED]" in cm_sym["docstring"]


def test_orchestrator_intelligence_integration_execution(tmp_path: Path):
    # Setup miniature test target
    target_dir = tmp_path / "test_app"
    target_dir.mkdir()

    readme = target_dir / "README.md"
    readme.write_text("# Test App\nDatabase: PostgreSQL\n", encoding="utf-8")

    app_py = target_dir / "app.py"
    app_py.write_text("def main():\n    return 42\n", encoding="utf-8")

    out_dir = tmp_path / "audit_out"

    # Run audit pipeline with target_dir
    res = run_audit_pipeline(
        target_root=target_dir,
        output_dir=out_dir,
        enable_ai=False,
    )

    assert res.project_profile is not None
    assert res.total_decisions is not None
