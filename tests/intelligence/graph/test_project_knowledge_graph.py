"""Tests for unified ProjectKnowledgeGraph query engine."""

from pathlib import Path

from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor


def test_project_knowledge_graph_full_workflow(tmp_path: Path):
    # Setup realistic multi-file project:
    # service.py:
    #   class UserService:
    #       def get_user(self): return db.query()
    # router.py:
    #   from service import UserService
    #   def handle_request(): UserService().get_user()
    service_py = tmp_path / "service.py"
    service_py.write_text(
        "class UserService:\n"
        "    def get_user(self):\n"
        "        return 'user_data'\n",
        encoding="utf-8",
    )

    router_py = tmp_path / "router.py"
    router_py.write_text(
        "from service import UserService\n"
        "@app.get('/users')\n"
        "def handle_request():\n"
        "    svc = UserService()\n"
        "    return svc.get_user()\n",
        encoding="utf-8",
    )

    extractor = PythonSymbolExtractor()
    s_parsed = extractor.extract_file(service_py, module_prefix="service")
    r_parsed = extractor.extract_file(router_py, module_prefix="router")

    symbols_map = {s.fully_qualified_name: s for s in list(s_parsed.symbols) + list(r_parsed.symbols)}
    deps_map = {service_py: s_parsed.dependencies, router_py: r_parsed.dependencies}
    calls_map = {service_py: s_parsed.calls, router_py: r_parsed.calls}

    pkg = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_map,
        dependencies_by_file=deps_map,
        calls_by_file=calls_map,
    )

    # 1. Total count checks
    assert pkg.total_files == 2
    assert pkg.total_symbols >= 3

    # 2. Symbol lookup
    sym = pkg.get_symbol("service.UserService")
    assert sym is not None
    assert sym.name == "UserService"

    # 3. File dependencies and dependents
    assert pkg.get_file_dependencies(router_py) == {service_py}
    assert pkg.get_file_dependents(service_py) == {router_py}
    assert pkg.get_related_files(service_py) == {router_py}

    # 4. Impact analysis: changing service_py impacts router_py
    assert pkg.get_dependency_impact(service_py) == {router_py}

    # 5. Entrypoint identification
    entrypoints = pkg.get_entrypoints()
    entry_names = [e.name for e in entrypoints]
    assert "handle_request" in entry_names

    # 6. Flow tracing from entrypoint
    flows = pkg.trace_flow("router.handle_request")
    assert len(flows) >= 1
    assert flows[0].entrypoint_fqn == "router.handle_request"
    assert flows[0].entrypoint_type == "http_route"
