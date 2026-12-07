"""Tests for Python AST symbol, call, and dependency extractor."""

from pathlib import Path

from sdat.intelligence.models import SymbolKind
from sdat.intelligence.parser.base import SymbolExtractor
from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor


def test_python_symbol_extractor_implements_protocol():
    extractor = PythonSymbolExtractor()
    assert isinstance(extractor, SymbolExtractor)
    assert extractor.language_id == "python"
    assert ".py" in extractor.file_extensions


def test_empty_python_file(tmp_path: Path):
    extractor = PythonSymbolExtractor()
    empty_file = tmp_path / "empty.py"
    empty_file.write_text("", encoding="utf-8")

    res = extractor.extract_file(empty_file)
    assert not res.has_errors
    assert len(res.symbols) == 0
    assert len(res.calls) == 0
    assert len(res.dependencies) == 0


def test_syntax_error_handling(tmp_path: Path):
    extractor = PythonSymbolExtractor()
    bad_file = tmp_path / "syntax_err.py"
    bad_file.write_text("def broken_func(\n   print('missing parenthesis')", encoding="utf-8")

    res = extractor.extract_file(bad_file)
    assert res.has_errors
    assert len(res.errors) == 1
    err = res.errors[0]
    assert "SyntaxError" in err.message
    assert err.line_number is not None
    assert err.file_path == bad_file


def test_simple_module_functions_and_classes(tmp_path: Path):
    code = '''"""Module docstring."""

def standalone_func(a: int, b: str = "default", *args, key: bool = True, **kwargs) -> bool:
    """A standalone test function."""
    print(a)
    return key

class BaseService:
    """Base service class."""
    pass

class UserService(BaseService):
    """User service."""
    
    def __init__(self, db_url: str):
        self.db_url = db_url

    async def get_user_async(self, user_id: int) -> dict:
        """Fetch user asynchronously."""
        res = await self._query(user_id)
        return res

    @classmethod
    def create_default(cls):
        return cls("sqlite://")

    @staticmethod
    def validate_id(uid: int) -> bool:
        return uid > 0
'''
    f = tmp_path / "users.py"
    f.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="app.users")

    assert not res.has_errors
    symbols_by_name = {s.name: s for s in res.symbols}

    # 1. Standalone function
    fn = symbols_by_name["standalone_func"]
    assert fn.kind == SymbolKind.FUNCTION
    assert fn.fully_qualified_name == "app.users.standalone_func"
    assert fn.return_annotation == "bool"
    assert fn.docstring == "A standalone test function."
    assert fn.is_async is False
    assert fn.is_nested is False
    assert len(fn.parameters) == 5
    p_a = fn.parameters[0]
    assert p_a.name == "a" and p_a.type_annotation == "int" and p_a.default_value is None
    p_b = fn.parameters[1]
    assert p_b.name == "b" and p_b.type_annotation == "str" and p_b.default_value == "'default'"
    p_args = fn.parameters[2]
    assert p_args.name == "args" and p_args.is_args is True
    p_key = fn.parameters[3]
    assert p_key.name == "key" and p_key.default_value == "True"
    p_kw = fn.parameters[4]
    assert p_kw.name == "kwargs" and p_kw.is_kwargs is True

    # 2. BaseService
    bs = symbols_by_name["BaseService"]
    assert bs.kind == SymbolKind.CLASS
    assert bs.fully_qualified_name == "app.users.BaseService"
    assert bs.docstring == "Base service class."

    # 3. UserService with inheritance
    us = symbols_by_name["UserService"]
    assert us.kind == SymbolKind.CLASS
    assert us.fully_qualified_name == "app.users.UserService"
    assert "BaseService" in us.base_classes

    # 4. Instance method
    init_m = symbols_by_name["__init__"]
    assert init_m.kind == SymbolKind.METHOD
    assert init_m.fully_qualified_name == "app.users.UserService.__init__"
    assert init_m.scope == "app.users.UserService"

    # 5. Async method
    get_m = symbols_by_name["get_user_async"]
    assert get_m.kind == SymbolKind.METHOD
    assert get_m.is_async is True
    assert get_m.return_annotation == "dict"
    assert get_m.fully_qualified_name == "app.users.UserService.get_user_async"

    # 6. Class method
    cm = symbols_by_name["create_default"]
    assert cm.kind == SymbolKind.CLASS_METHOD
    assert any("classmethod" in d for d in cm.decorators)

    # 7. Static method
    sm = symbols_by_name["validate_id"]
    assert sm.kind == SymbolKind.STATIC_METHOD
    assert any("staticmethod" in d for d in sm.decorators)


def test_nested_classes_and_functions(tmp_path: Path):
    code = '''
class Outer:
    class Inner:
        def inner_method(self):
            def deeply_nested_function():
                return 42
            return deeply_nested_function()
'''
    f = tmp_path / "nested.py"
    f.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="pkg")

    assert not res.has_errors
    symbols_by_name = {s.name: s for s in res.symbols}

    outer = symbols_by_name["Outer"]
    assert outer.kind == SymbolKind.CLASS
    assert outer.fully_qualified_name == "pkg.Outer"
    assert outer.is_nested is False

    inner = symbols_by_name["Inner"]
    assert inner.kind == SymbolKind.CLASS
    assert inner.fully_qualified_name == "pkg.Outer.Inner"
    assert inner.is_nested is True

    im = symbols_by_name["inner_method"]
    assert im.kind == SymbolKind.METHOD
    assert im.fully_qualified_name == "pkg.Outer.Inner.inner_method"

    dn = symbols_by_name["deeply_nested_function"]
    assert dn.kind == SymbolKind.FUNCTION
    assert dn.fully_qualified_name == "pkg.Outer.Inner.inner_method.deeply_nested_function"
    assert dn.is_nested is True


def test_decorators_and_call_edges(tmp_path: Path):
    code = '''
@decorator_one
@decorator_two(option="value")
def decorated_function():
    helper_call(1, 2)
    client.post("/endpoint", data={})
'''
    f = tmp_path / "dec.py"
    f.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="mod")

    fn = res.symbols[0]
    assert len(fn.decorators) == 2
    assert "decorator_one" in fn.decorators[0]
    assert "decorator_two" in fn.decorators[1]

    # Verify calls
    callee_names = [c.callee_name for c in res.calls]
    assert "helper_call" in callee_names
    assert "post" in callee_names


def test_imports_and_dependency_edges(tmp_path: Path):
    code = '''
import os
import sys as system
from pathlib import Path
from ..utils import helper as hlp
'''
    f = tmp_path / "imports.py"
    f.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(f)

    deps = {d.imported_symbol: d for d in res.dependencies}
    assert "os" in deps
    assert deps["os"].is_external is True

    assert "sys" in deps
    assert deps["sys"].import_alias == "system"

    assert "pathlib.Path" in deps

    assert "..utils.helper" in deps
    assert deps["..utils.helper"].import_alias == "hlp"
    assert deps["..utils.helper"].is_external is False  # Relative import


def test_unicode_identifiers(tmp_path: Path):
    code = '''
class डेटासर्विस:
    def गणना_करें(self, संख्या: int) -> int:
        return संख्या * 2
'''
    f = tmp_path / "unicode_test.py"
    f.write_text(code, encoding="utf-8")

    extractor = PythonSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="यूनिट")

    assert not res.has_errors
    assert len(res.symbols) == 2
    cls_sym = res.symbols[0]
    assert cls_sym.name == "डेटासर्विस"
    assert cls_sym.fully_qualified_name == "यूनिट.डेटासर्विस"

    fn_sym = res.symbols[1]
    assert fn_sym.name == "गणना_करें"
    assert fn_sym.parameters[1].name == "संख्या"
