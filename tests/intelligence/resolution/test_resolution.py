"""Tests for Cross-File Module and Call Resolution Engine."""

from pathlib import Path

from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor
from sdat.intelligence.resolution.call_resolver import CallResolutionStatus, CallResolver
from sdat.intelligence.resolution.module_resolver import ModuleResolver


def test_absolute_and_relative_import_resolution(tmp_path: Path):
    # Setup fixture project
    # project/
    #   app/
    #     __init__.py
    #     models.py
    #     services/
    #       __init__.py
    #       user_service.py
    app_dir = tmp_path / "app"
    services_dir = app_dir / "services"
    services_dir.mkdir(parents=True)

    (app_dir / "__init__.py").write_text("", encoding="utf-8")
    (services_dir / "__init__.py").write_text("", encoding="utf-8")

    models_py = app_dir / "models.py"
    models_py.write_text("class User:\n    pass\n", encoding="utf-8")

    service_py = services_dir / "user_service.py"
    service_py.write_text(
        "from ..models import User\n"
        "import os\n"
        "from app.models import User as AppUser\n",
        encoding="utf-8",
    )

    extractor = PythonSymbolExtractor()
    models_parsed = extractor.extract_file(models_py, module_prefix="app.models")
    service_parsed = extractor.extract_file(service_py, module_prefix="app.services.user_service")

    all_symbols = list(models_parsed.symbols) + list(service_parsed.symbols)
    resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)

    # 1. Resolve relative import `from ..models import User`
    rel_dep = service_parsed.dependencies[0]
    res_rel = resolver.resolve_import(rel_dep)
    assert res_rel.is_internal is True
    assert res_rel.target_file == models_py
    assert res_rel.target_symbol is not None
    assert res_rel.target_symbol.name == "User"
    assert res_rel.target_symbol.fully_qualified_name == "app.models.User"

    # 2. Resolve external import `import os`
    ext_dep = service_parsed.dependencies[1]
    res_ext = resolver.resolve_import(ext_dep)
    assert res_ext.is_internal is False
    assert res_ext.target_file is None

    # 3. Resolve absolute import `from app.models import User as AppUser`
    abs_dep = service_parsed.dependencies[2]
    res_abs = resolver.resolve_import(abs_dep)
    assert res_abs.is_internal is True
    assert res_abs.target_file == models_py
    assert res_abs.target_symbol is not None
    assert res_abs.target_symbol.name == "User"


def test_cross_file_function_call_resolution(tmp_path: Path):
    # Setup fixture:
    # utils.py: def calculate(x): return x * 2
    # caller.py: from utils import calculate; calculate(5)
    utils_py = tmp_path / "utils.py"
    utils_py.write_text("def calculate(x: int) -> int:\n    return x * 2\n", encoding="utf-8")

    caller_py = tmp_path / "caller.py"
    caller_py.write_text(
        "from utils import calculate\n"
        "def run():\n"
        "    return calculate(5)\n",
        encoding="utf-8",
    )

    extractor = PythonSymbolExtractor()
    u_res = extractor.extract_file(utils_py, module_prefix="utils")
    c_res = extractor.extract_file(caller_py, module_prefix="caller")

    all_symbols = list(u_res.symbols) + list(c_res.symbols)
    deps_by_file = {
        utils_py: u_res.dependencies,
        caller_py: c_res.dependencies,
    }

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=all_symbols,
        file_dependencies=deps_by_file,
    )

    # Resolve call `calculate(5)`
    call_edge = c_res.calls[0]
    enclosing = c_res.symbols[0]  # run()
    resolved_call = call_resolver.resolve_call(call_edge, enclosing_symbol=enclosing)

    assert resolved_call.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert resolved_call.target_symbol is not None
    assert resolved_call.target_symbol.name == "calculate"
    assert resolved_call.target_fqn == "utils.calculate"
    assert resolved_call.target_file == utils_py


def test_aliased_import_call_resolution(tmp_path: Path):
    db_py = tmp_path / "db.py"
    db_py.write_text("def connect(): pass\n", encoding="utf-8")

    app_py = tmp_path / "app.py"
    app_py.write_text(
        "from db import connect as db_connect\n"
        "def start():\n"
        "    db_connect()\n",
        encoding="utf-8",
    )

    extractor = PythonSymbolExtractor()
    db_res = extractor.extract_file(db_py, module_prefix="db")
    app_res = extractor.extract_file(app_py, module_prefix="app")

    all_symbols = list(db_res.symbols) + list(app_res.symbols)
    deps_by_file = {db_py: db_res.dependencies, app_py: app_res.dependencies}

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=all_symbols,
        file_dependencies=deps_by_file,
    )

    call_edge = app_res.calls[0]
    resolved = call_resolver.resolve_call(call_edge)

    assert resolved.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert resolved.target_symbol is not None
    assert resolved.target_symbol.name == "connect"
    assert resolved.target_fqn == "db.connect"


def test_class_method_self_call_resolution(tmp_path: Path):
    service_py = tmp_path / "service.py"
    code = '''
class Service:
    def helper(self):
        return 1

    def execute(self):
        return self.helper()
'''
    service_py.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(service_py, module_prefix="service")

    all_symbols = list(res.symbols)
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=all_symbols,
    )

    exec_sym = [s for s in res.symbols if s.name == "execute"][0]
    helper_call = [c for c in res.calls if c.callee_name == "helper"][0]

    resolved = call_resolver.resolve_call(helper_call, enclosing_symbol=exec_sym)
    assert resolved.status == CallResolutionStatus.RESOLVED_CLASS_METHOD
    assert resolved.target_symbol is not None
    assert resolved.target_symbol.name == "helper"
    assert resolved.target_fqn == "service.Service.helper"


def test_same_name_functions_in_different_files_distinguished(tmp_path: Path):
    # mod_a.py: def validate(): pass
    # mod_b.py: def validate(): pass
    # main.py: from mod_b import validate; validate()
    mod_a = tmp_path / "mod_a.py"
    mod_a.write_text("def validate(): return 'a'\n", encoding="utf-8")

    mod_b = tmp_path / "mod_b.py"
    mod_b.write_text("def validate(): return 'b'\n", encoding="utf-8")

    main_py = tmp_path / "main.py"
    main_py.write_text("from mod_b import validate\ndef run(): validate()\n", encoding="utf-8")

    extractor = PythonSymbolExtractor()
    a_res = extractor.extract_file(mod_a, module_prefix="mod_a")
    b_res = extractor.extract_file(mod_b, module_prefix="mod_b")
    m_res = extractor.extract_file(main_py, module_prefix="main")

    all_symbols = list(a_res.symbols) + list(b_res.symbols) + list(m_res.symbols)
    deps_by_file = {main_py: m_res.dependencies}

    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=all_symbols,
        file_dependencies=deps_by_file,
    )

    call_edge = m_res.calls[0]
    resolved = call_resolver.resolve_call(call_edge)

    # Must specifically resolve to mod_b.validate, NOT mod_a.validate
    assert resolved.status == CallResolutionStatus.RESOLVED_INTERNAL
    assert resolved.target_symbol is not None
    assert resolved.target_fqn == "mod_b.validate"
    assert resolved.target_file == mod_b


def test_ambiguous_and_unresolved_calls_without_imports(tmp_path: Path):
    # Two files define `process()`, but caller.py does not import either
    f1 = tmp_path / "f1.py"
    f1.write_text("def process(): pass\n", encoding="utf-8")
    f2 = tmp_path / "f2.py"
    f2.write_text("def process(): pass\n", encoding="utf-8")

    caller_py = tmp_path / "caller.py"
    caller_py.write_text("def run(): process()\n", encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res1 = extractor.extract_file(f1, module_prefix="f1")
    res2 = extractor.extract_file(f2, module_prefix="f2")
    resc = extractor.extract_file(caller_py, module_prefix="caller")

    all_symbols = list(res1.symbols) + list(res2.symbols) + list(resc.symbols)
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=all_symbols)
    call_resolver = CallResolver(module_resolver=mod_resolver, known_symbols=all_symbols)

    call_edge = resc.calls[0]
    resolved = call_resolver.resolve_call(call_edge)

    # Should be flagged AMBIGUOUS rather than guessing
    assert resolved.status == CallResolutionStatus.AMBIGUOUS
    assert resolved.target_symbol is None
    assert len(resolved.candidate_symbols) == 2


def test_external_library_calls(tmp_path: Path):
    app_py = tmp_path / "app.py"
    app_py.write_text("import requests\ndef fetch(): requests.get('https://example.com')\n", encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(app_py, module_prefix="app")

    deps_by_file = {app_py: res.dependencies}
    mod_resolver = ModuleResolver(target_root=tmp_path, known_symbols=res.symbols)
    call_resolver = CallResolver(
        module_resolver=mod_resolver,
        known_symbols=res.symbols,
        file_dependencies=deps_by_file,
    )

    get_call = res.calls[0]
    resolved = call_resolver.resolve_call(get_call)

    # Builtins or external calls
    assert resolved.status in (CallResolutionStatus.RESOLVED_EXTERNAL, CallResolutionStatus.UNRESOLVED)
