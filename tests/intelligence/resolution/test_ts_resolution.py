"""Tests for TypeScript and JavaScript cross-file resolution and graph integration."""

from pathlib import Path

from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.parser.ts_extractor import TypeScriptSymbolExtractor


def test_ts_multi_file_cross_resolution(tmp_path: Path):
    # Setup multi-file TS project:
    # app/
    #   models/
    #     user.ts: export interface User { id: string; }
    #   services/
    #     user.service.ts:
    #       import { User } from '../models/user';
    #       export class UserService {
    #           findUser(): User { return { id: '1' }; }
    #       }
    #   api/
    #     router.ts:
    #       import { UserService } from '../services/user.service';
    #       export function handler() {
    #           const s = new UserService();
    #           return s.findUser();
    #       }
    app_dir = tmp_path / "app"
    models_dir = app_dir / "models"
    services_dir = app_dir / "services"
    api_dir = app_dir / "api"
    for d in (models_dir, services_dir, api_dir):
        d.mkdir(parents=True)

    user_ts = models_dir / "user.ts"
    user_ts.write_text("export interface User { id: string; }\n", encoding="utf-8")

    service_ts = services_dir / "user.service.ts"
    service_ts.write_text(
        "import { User } from '../models/user';\n"
        "export class UserService {\n"
        "    findUser(): User { return { id: '1' }; }\n"
        "}\n",
        encoding="utf-8",
    )

    router_ts = api_dir / "router.ts"
    router_ts.write_text(
        "import { UserService } from '../services/user.service';\n"
        "export function handler() {\n"
        "    const s = new UserService();\n"
        "    return s.findUser();\n"
        "}\n",
        encoding="utf-8",
    )

    extractor = TypeScriptSymbolExtractor()
    u_parsed = extractor.extract_file(user_ts, module_prefix="models.user")
    s_parsed = extractor.extract_file(service_ts, module_prefix="services.user_service")
    r_parsed = extractor.extract_file(router_ts, module_prefix="api.router")

    all_symbols = list(u_parsed.symbols) + list(s_parsed.symbols) + list(r_parsed.symbols)
    symbols_map = {s.fully_qualified_name: s for s in all_symbols}

    deps_map = {
        user_ts: u_parsed.dependencies,
        service_ts: s_parsed.dependencies,
        router_ts: r_parsed.dependencies,
    }
    calls_map = {
        user_ts: u_parsed.calls,
        service_ts: s_parsed.calls,
        router_ts: r_parsed.calls,
    }

    pkg = ProjectKnowledgeGraph.build(
        target_root=tmp_path,
        symbols_by_fqn=symbols_map,
        dependencies_by_file=deps_map,
        calls_by_file=calls_map,
    )

    # 1. Total counts
    assert pkg.total_files == 3
    assert pkg.total_symbols >= 3

    # 2. Cross-file dependencies
    assert pkg.get_file_dependencies(router_ts) == {service_ts}
    assert pkg.get_file_dependencies(service_ts) == {user_ts}

    # 3. Downstream dependents
    assert pkg.get_file_dependents(service_ts) == {router_ts}
    assert pkg.get_file_dependents(user_ts) == {service_ts}

    # 4. Transitive impact: modifying user.ts impacts service_ts and router_ts
    impact = pkg.get_dependency_impact(user_ts)
    assert service_ts in impact
    assert router_ts in impact
