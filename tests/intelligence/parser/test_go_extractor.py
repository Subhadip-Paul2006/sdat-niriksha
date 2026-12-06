"""Tests for Go Symbol, Call, and Dependency Extractor using Tree-sitter AST."""

from __future__ import annotations

from pathlib import Path

from sdat.intelligence import GoSymbolExtractor as TopLevelGoSymbolExtractor
from sdat.intelligence.models import SymbolKind
from sdat.intelligence.parser import GoSymbolExtractor, SymbolExtractor
from sdat.intelligence.parser import go_extractor as go_extractor_mod


def test_go_extractor_implements_protocol_and_exports() -> None:
    extractor = GoSymbolExtractor()
    assert isinstance(extractor, SymbolExtractor)
    assert TopLevelGoSymbolExtractor is GoSymbolExtractor
    assert extractor.language_id == "go"
    assert extractor.file_extensions == (".go",)
    assert extractor.available is True


def test_go_extractor_unavailable_parser_graceful_fallback(
    tmp_path: Path, monkeypatch: object
) -> None:
    f = tmp_path / "main.go"
    f.write_text("package main\nfunc Main() {}\n", encoding="utf-8")

    extractor = GoSymbolExtractor()
    monkeypatch.setattr(extractor, "available", False)  # type: ignore[attr-defined]
    res = extractor.extract_file(f)

    assert res.has_errors is True
    assert res.symbols == ()
    assert res.calls == ()
    assert res.dependencies == ()
    assert any("unavailable" in err.message.lower() for err in res.errors)


def test_go_extractor_empty_whitespace_missing_and_latin1_files(tmp_path: Path) -> None:
    extractor = GoSymbolExtractor()

    empty_file = tmp_path / "empty.go"
    empty_file.write_text("", encoding="utf-8")
    res_empty = extractor.extract_file(empty_file)
    assert not res_empty.has_errors
    assert res_empty.symbols == ()
    assert res_empty.calls == ()
    assert res_empty.dependencies == ()

    ws_file = tmp_path / "ws.go"
    ws_file.write_text("   \n\t\n  ", encoding="utf-8")
    res_ws = extractor.extract_file(ws_file)
    assert not res_ws.has_errors
    assert res_ws.symbols == ()

    missing_file = tmp_path / "does_not_exist.go"
    res_missing = extractor.extract_file(missing_file)
    assert res_missing.has_errors
    assert len(res_missing.errors) == 1

    latin1_file = tmp_path / "latin1.go"
    latin1_file.write_bytes(b"package demo\n// Caf\xe9 helper\nfunc Greet() {}\n")
    res_latin1 = extractor.extract_file(latin1_file)
    assert not res_latin1.has_errors
    syms = {s.name: s for s in res_latin1.symbols}
    assert "Greet" in syms
    assert syms["Greet"].docstring is not None
    assert "Caf" in syms["Greet"].docstring


def test_go_extractor_max_file_bytes_guard(tmp_path: Path) -> None:
    extractor = GoSymbolExtractor(max_file_bytes=48)
    big_code = "package demo\nfunc VeryLongFunctionNameHere() int { return 1 }\n"

    f = tmp_path / "big.go"
    f.write_text(big_code, encoding="utf-8")
    res_disk = extractor.extract_file(f)
    assert res_disk.has_errors
    assert res_disk.symbols == ()
    assert "max_file_bytes" in res_disk.errors[0].message

    res_mem = extractor.extract_file(tmp_path / "mem.go", content=big_code)
    assert res_mem.has_errors
    assert res_mem.symbols == ()
    assert "max_file_bytes" in res_mem.errors[0].message


def test_go_extractor_malformed_source_diagnostics_and_partial_recovery(
    tmp_path: Path,
) -> None:
    code = """package recovery

type ValidStruct struct {
    ID string
}

func Broken(a int {
    x := (1 + 2
}

func AfterBroken() int {
    return 42
}
"""
    f = tmp_path / "broken.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)

    assert res.has_errors is True
    assert all(e.line_number is not None and e.line_number >= 1 for e in res.errors)
    assert all(e.column_number is not None and e.column_number >= 1 for e in res.errors)

    syms = {s.name: s for s in res.symbols}
    assert "recovery" in syms
    assert "ValidStruct" in syms
    assert "AfterBroken" in syms
    assert syms["AfterBroken"].return_annotation == "int"


def test_go_packages_unicode_visibility_and_docstrings(tmp_path: Path) -> None:
    # U+00C9 ('É') and U+0394 ('Δ') are category Lu (exported in Go).
    # U+2160 ('Ⅰ', Roman Numeral One) has str.isupper() == True in Python,
    # but Unicode category is 'Nl' (Letter, number) so Go treats it as unexported.
    code = """// Package service implements core business logic.
package service

// ExportedFunc is documented.
func ExportedFunc() {}

func unexportedFunc() {}

func _internalHelper() {}

func Élan() {}

func Δelta() {}

func \u2160numeral() {}
"""
    f = tmp_path / "vis.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res_default = extractor.extract_file(f)
    assert not res_default.has_errors
    syms = {s.name: s for s in res_default.symbols}

    pkg = syms["service"]
    assert pkg.kind == SymbolKind.MODULE
    assert pkg.fully_qualified_name == "service"
    assert pkg.docstring == "Package service implements core business logic."

    assert "exported" in syms["ExportedFunc"].decorators
    assert syms["ExportedFunc"].docstring == "ExportedFunc is documented."
    assert "unexported" in syms["unexportedFunc"].decorators
    assert "unexported" in syms["_internalHelper"].decorators
    assert "exported" in syms["Élan"].decorators
    assert "exported" in syms["Δelta"].decorators
    assert "unexported" in syms["\u2160numeral"].decorators

    res_prefixed = extractor.extract_file(f, module_prefix="github.com/acme/app/service")
    syms_p = {s.name: s for s in res_prefixed.symbols}
    assert syms_p["service"].fully_qualified_name == "github.com/acme/app/service"
    assert syms_p["ExportedFunc"].scope == "github.com/acme/app/service"
    assert syms_p["ExportedFunc"].fully_qualified_name == "github.com/acme/app/service.ExportedFunc"


def test_go_structs_embedded_pointers_generics_interfaces_and_type_aliases(
    tmp_path: Path,
) -> None:
    code = """package store

import (
    "io"
    alias "net/http"
)

// Repo stores generic items.
type Repo[T any, K comparable] struct {
    Base
    *alias.Client
    GenericBase[T]
    *pkg.PtrGeneric[int]
    Name string `json:"name"`
}

type ReaderWriter interface {
    io.Reader
    ~int | ~string
    Write(data []byte) (int, error)
    close()
}

type (
    StringAlias = string
    UserID int64
)
"""
    f = tmp_path / "types.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors
    syms = {s.name: s for s in res.symbols}

    repo = syms["Repo"]
    assert repo.kind == SymbolKind.CLASS
    assert repo.fully_qualified_name == "store.Repo"
    assert repo.docstring == "Repo stores generic items."
    assert "exported" in repo.decorators
    assert any(d.startswith("type_params:[T any, K comparable]") for d in repo.decorators)
    assert repo.base_classes == (
        "Base",
        "alias.Client",
        "GenericBase[T]",
        "pkg.PtrGeneric[int]",
    )

    rw = syms["ReaderWriter"]
    assert rw.kind == SymbolKind.INTERFACE
    assert rw.fully_qualified_name == "store.ReaderWriter"
    assert "io.Reader" in rw.base_classes
    assert "~int | ~string" in rw.base_classes

    write_m = syms["Write"]
    assert write_m.kind == SymbolKind.METHOD
    assert write_m.scope == "store.ReaderWriter"
    assert write_m.fully_qualified_name == "store.ReaderWriter.Write"
    assert len(write_m.parameters) == 1
    assert write_m.parameters[0].name == "data"
    assert write_m.parameters[0].type_annotation == "[]byte"
    assert write_m.return_annotation == "(int, error)"
    assert "interface_method" in write_m.decorators
    assert "exported" in write_m.decorators

    close_m = syms["close"]
    assert close_m.kind == SymbolKind.METHOD
    assert close_m.scope == "store.ReaderWriter"
    assert "unexported" in close_m.decorators

    alias_sym = syms["StringAlias"]
    assert alias_sym.kind == SymbolKind.CLASS
    assert "type_alias" in alias_sym.decorators
    assert alias_sym.base_classes == ("string",)

    uid_sym = syms["UserID"]
    assert uid_sym.kind == SymbolKind.CLASS
    assert "type_def" in uid_sym.decorators
    assert uid_sym.base_classes == ("int64",)


def test_go_grouped_and_single_consts_and_vars(tmp_path: Path) -> None:
    code = """package cfg

const SingleConst = 42

const (
    StatusOK = iota
    StatusFail
    First, Second = 1, 2
    _ = 99
)

var singleVar string = "hello"

var (
    ExportedVar int = 10
    x, y        string
    _           = "ignored"
)
"""
    f = tmp_path / "vars.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors
    syms = {s.name: s for s in res.symbols}

    assert "_" not in syms
    for const_name, expected_vis in [
        ("SingleConst", "exported"),
        ("StatusOK", "exported"),
        ("StatusFail", "exported"),
        ("First", "exported"),
        ("Second", "exported"),
    ]:
        s = syms[const_name]
        assert s.kind == SymbolKind.VARIABLE
        assert "const" in s.decorators
        assert expected_vis in s.decorators
        assert s.scope == "cfg"

    for var_name, expected_vis, expected_type in [
        ("singleVar", "unexported", "string"),
        ("ExportedVar", "exported", "int"),
        ("x", "unexported", "string"),
        ("y", "unexported", "string"),
    ]:
        s = syms[var_name]
        assert s.kind == SymbolKind.VARIABLE
        assert "var" in s.decorators
        assert expected_vis in s.decorators
        assert s.return_annotation == expected_type


def test_go_functions_methods_receivers_params_and_func_literals(tmp_path: Path) -> None:
    code = """package worker

type Repo[T any, K comparable] struct{}

func TopFunc[T any](a, b int, _ string, opts ...string) (int, error) {
    fn := func(x int) int {
        return helper(x)
    }
    fn := func(y int) int {
        return y
    }
    _ = fn(1)
    defer func() {
        cleanup()
    }()
    return 0, nil
}

func unnamedParams(int, ...any) string {
    return ""
}

func (r *Repo[T, K]) Get(id K) (T, bool) {
    r.touch()
    var zero T
    return zero, false
}

func (r Repo[T, K]) touch() {}

func helper(x int) int { return x }
func cleanup() {}
"""
    f = tmp_path / "funcs.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors
    syms_by_fqn = {s.fully_qualified_name: s for s in res.symbols}

    top = syms_by_fqn["worker.TopFunc"]
    assert top.kind == SymbolKind.FUNCTION
    assert top.is_nested is False
    assert "exported" in top.decorators
    assert "type_params:[T any]" in top.decorators
    assert top.return_annotation == "(int, error)"
    assert [(p.name, p.type_annotation, p.is_args) for p in top.parameters] == [
        ("a", "int", False),
        ("b", "int", False),
        ("_", "string", False),
        ("opts", "string", True),
    ]

    unnamed = syms_by_fqn["worker.unnamedParams"]
    assert [(p.name, p.type_annotation, p.is_args) for p in unnamed.parameters] == [
        ("", "int", False),
        ("", "any", True),
    ]

    get_m = syms_by_fqn["worker.Repo.Get"]
    assert get_m.kind == SymbolKind.METHOD
    assert get_m.scope == "worker.Repo"
    assert "receiver:*Repo[T, K]" in get_m.decorators
    assert "exported" in get_m.decorators
    assert get_m.return_annotation == "(T, bool)"

    touch_m = syms_by_fqn["worker.Repo.touch"]
    assert touch_m.kind == SymbolKind.METHOD
    assert touch_m.scope == "worker.Repo"
    assert "receiver:Repo[T, K]" in touch_m.decorators
    assert "unexported" in touch_m.decorators

    # Assigned func_literal gets assigned name; duplicate name & IIFE get <func_literal>@L_C
    assert "worker.TopFunc.fn" in syms_by_fqn
    fn_lit = syms_by_fqn["worker.TopFunc.fn"]
    assert fn_lit.kind == SymbolKind.FUNCTION
    assert fn_lit.is_nested is True
    assert fn_lit.scope == "worker.TopFunc"

    nested_lits = [s for s in res.symbols if s.is_nested]
    assert len(nested_lits) == 3
    assert len({s.fully_qualified_name for s in nested_lits}) == 3

    # Inner calls inside nested func_literals inherit enclosing func_literal FQN
    calls_by_callee = {c.callee_name: c for c in res.calls}
    assert calls_by_callee["helper"].caller_fqn == "worker.TopFunc.fn"
    assert calls_by_callee["cleanup"].caller_fqn.startswith("worker.TopFunc.<func_literal>@L")


def test_go_imports_single_grouped_aliased_dot_blank_and_raw(tmp_path: Path) -> None:
    code = """package netapp

import "fmt"

import (
    "context"
    httpAlias "net/http"
    . "math"
    _ "embed"
    rawio `io`
    "github.com/acme/platform/auth"
    "./localpkg"
)
"""
    f = tmp_path / "imports.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    by_sym = {d.imported_symbol: d for d in res.dependencies}
    assert by_sym["fmt"].import_alias is None
    assert by_sym["fmt"].is_external is True
    assert by_sym["fmt"].library_name == "fmt"

    assert by_sym["context"].import_alias is None
    assert by_sym["net/http"].import_alias == "httpAlias"
    assert by_sym["math"].import_alias == "."
    assert by_sym["embed"].import_alias == "_"
    assert by_sym["io"].import_alias == "rawio"
    assert by_sym["github.com/acme/platform/auth"].is_external is True
    assert by_sym["github.com/acme/platform/auth"].library_name == "github.com/acme/platform/auth"

    assert by_sym["./localpkg"].is_external is False
    assert by_sym["./localpkg"].library_name is None


def test_go_calls_generics_go_defer_chained_and_static_function_refs(
    tmp_path: Path,
) -> None:
    code = """package calls

import (
    "fmt"
    httpAlias "net/http"
    "github.com/acme/gen"
)

type Box[T any] struct {
    Val T
}

type User struct {
    Name string
}

type Cfg struct {
    OnEvent func()
}

func handlerFn() {}
func onEventFn() {}
func returnableFn() {}
func GenericFn[T any](items ...T) {}
func MapOne[T any](x T) T { return x }
func getFn() func(int) { return nil }
func Register(cb func()) {}

type Service struct{}

func (s *Service) Run(user User, shadowedParam func()) {
    // Direct & package-qualified & chained
    fmt.Println(user.Name)
    httpAlias.ListenAndServe(":8080", nil)
    s.helper()
    getFn()(1)

    // Recursive
    if false {
        s.Run(user, shadowedParam)
    }

    // 0-arg, 2-arg, and 1-arg generic calls vs real type conversions
    GenericFn[int]()
    GenericFn[int](1, 2)
    MapOne[int](42)
    gen.Transform[string]("ok")
    _ = Box[int]{Val: 1}
    _ = Box[int](Box[int]{Val: 2})
    _ = []byte("raw")
    _ = int(42)

    // Goroutines and defer
    go handlerFn()
    defer s.helper()
    defer func() {
        onEventFn()
    }()

    // Statically identifiable function refs vs non-calls / shadowed names
    Register(handlerFn)
    cb := handlerFn
    _ = Cfg{OnEvent: onEventFn}
    shadowed := func(handlerFn int) {
        fmt.Println(handlerFn)
    }
    _ = shadowed
    _ = cb
}

func (s *Service) helper() {}

func makeCallback() func() {
    return returnableFn
}
"""
    f = tmp_path / "calls.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    callees = [c.callee_name for c in res.calls]

    # Expected calls & static function refs
    assert "fmt.Println" in callees
    assert "httpAlias.ListenAndServe" in callees
    assert "s.helper" in callees
    assert "getFn" in callees
    assert "<returned_callable>" in callees
    assert "s.Run" in callees
    assert "GenericFn" in callees
    assert callees.count("GenericFn") == 2
    assert "MapOne" in callees
    assert "gen.Transform" in callees
    assert "handlerFn" in callees
    assert "onEventFn" in callees
    assert "Register" in callees
    assert "returnableFn" in callees

    # Must NOT emit calls for real type conversions or non-call field reads
    assert "Box" not in callees
    assert "[]byte" not in callees
    assert "user.Name" not in callees
    assert "Name" not in callees

    # Note: int(42) parses as call_expression in tree-sitter-go (handled in M2 CallResolver as builtin),
    # while []byte("raw") and Box[int](...) parse as type_conversion_expression and must NOT emit CallEdge.
    assert not any(c.callee_name == "Box" for c in res.calls)

    # Check go/defer snippets preserve context
    go_calls = [c for c in res.calls if c.call_snippet.startswith("go ")]
    assert any(c.callee_name == "handlerFn" for c in go_calls)
    defer_calls = [c for c in res.calls if c.call_snippet.startswith("defer ")]
    assert any(c.callee_name == "s.helper" for c in defer_calls)
    assert any(c.callee_name.startswith("<func_literal>@L") for c in defer_calls)

    # Check shadowed handlerFn inside `shadowed := func(handlerFn int) { fmt.Println(handlerFn) }`
    # did NOT produce a handlerFn CallEdge whose caller_fqn is the shadowed func_literal.
    shadowed_fqn = next(
        s.fully_qualified_name for s in res.symbols if s.name == "shadowed"
    )
    assert not any(
        c.caller_fqn == shadowed_fqn and c.callee_name == "handlerFn"
        for c in res.calls
    )


def test_go_extraction_determinism(tmp_path: Path) -> None:
    code = """package det

import (
    "fmt"
    "strings"
)

type Worker struct{}

func (w *Worker) Run(items []string) {
    for _, it := range items {
        fmt.Println(strings.ToUpper(it))
    }
    go bg()
}

func bg() {}
"""
    f = tmp_path / "det.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    r1 = extractor.extract_file(f, module_prefix="example.com/det")
    r2 = extractor.extract_file(f, module_prefix="example.com/det")

    assert r1 == r2
    assert r1.symbols == r2.symbols
    assert r1.calls == r2.calls
    assert r1.dependencies == r2.dependencies
    assert r1.errors == r2.errors
    assert go_extractor_mod._TREE_SITTER_AVAILABLE is True


def test_go_select_and_type_switch_shadowing(tmp_path: Path) -> None:
    code = """package shad

import "fmt"

func helper() {}
func getCh(fn func()) chan int { return nil }
func getVal(fn func()) any { return nil }
func useFn(fn func()) {}

func TestSelect(ch chan int) {
    var existing int
    _ = existing
    select {
    case helper := <-getCh(helper):
        fmt.Println(helper)
    case helper = <-ch:
        fmt.Println(helper)
    }
    useFn(helper)
}

func TestTypeSwitch(v any) {
    switch helper := getVal(helper).(type) {
    case int:
        fmt.Println(helper)
    default:
        fmt.Println(helper)
    }
    switch useFn(helper); helper := getVal(helper).(type) {
    case string:
        fmt.Println(helper)
    }
    useFn(helper)
}
"""
    f = tmp_path / "shad.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    helper_calls_by_caller: dict[str, list[int]] = {}
    for c in res.calls:
        if c.callee_name == "helper":
            helper_calls_by_caller.setdefault(c.caller_fqn, []).append(c.line_number)

    # In TestSelect:
    # - line 14: `case helper := <-getCh(helper):` -> RHS `getCh(helper)` captures helper BEFORE shadowing
    # - line 15: `fmt.Println(helper)` -> shadowed by `:=`, must NOT emit
    # - line 16-17: `case helper = <-ch:` -> `=` does NOT shadow, so `fmt.Println(helper)` DOES emit (line 17)
    # - line 19: `useFn(helper)` -> outside select, unshadowed, DOES emit (line 19)
    assert helper_calls_by_caller["shad.TestSelect"] == [14, 17, 19]

    # In TestTypeSwitch:
    # - line 23: `getVal(helper)` inside value before alias shadows -> unshadowed (line 23)
    # - lines 25, 27: inside case/default -> shadowed, must NOT emit
    # - line 29: `useFn(helper)` in initializer and `getVal(helper)` in value -> both unshadowed (line 29 x2)
    # - line 31: inside case -> shadowed, must NOT emit
    # - line 33: `useFn(helper)` after type_switch -> unshadowed (line 33)
    assert helper_calls_by_caller["shad.TestTypeSwitch"] == [23, 29, 29, 33]


def test_go_keyed_element_key_calls_and_lhs_index_calls(tmp_path: Path) -> None:
    code = """package keyed

func FieldName() {}
func getKey() string { return "k" }
func getVal() string { return "v" }
func computeIdx() int { return 0 }
func getPair() (int, bool) { return 1, true }
func helperFn() {}

type S struct {
    FieldName func()
}

func Run(arr []string, m map[int]int) {
    _ = map[string]string{getKey(): getVal()}
    _ = S{FieldName: helperFn}
    arr[computeIdx()] = getVal()
    m[int(computeIdx())], ok := getPair()
    FieldName = nil
    _ = ok
}
"""
    f = tmp_path / "keyed.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    callees = [c.callee_name for c in res.calls]
    assert "getKey" in callees
    assert "getVal" in callees
    assert "helperFn" in callees
    assert callees.count("computeIdx") == 2
    assert "getPair" in callees
    # Struct field key `FieldName:` and LHS `FieldName = nil` must NOT emit static func ref
    assert "FieldName" not in callees


def test_go_function_local_type_declarations_distinct_fqns(tmp_path: Path) -> None:
    code = """package ltype

func F1() {
    type cfg struct {
        A int
    }
    type reader interface {
        Read() int
    }
    type aliasCfg = cfg
    type namedInt int
    _ = cfg{A: 1}
}

func F2() {
    type cfg struct {
        B string
    }
    _ = cfg{B: "x"}
}
"""
    f = tmp_path / "ltype.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    fqns = [s.fully_qualified_name for s in res.symbols]
    assert len(fqns) == len(set(fqns))

    by_fqn = {s.fully_qualified_name: s for s in res.symbols}
    assert "ltype.F1.cfg" in by_fqn
    assert "ltype.F2.cfg" in by_fqn
    assert by_fqn["ltype.F1.cfg"].scope == "ltype.F1"
    assert by_fqn["ltype.F1.cfg"].is_nested is True
    assert by_fqn["ltype.F2.cfg"].scope == "ltype.F2"
    assert by_fqn["ltype.F2.cfg"].is_nested is True

    assert "ltype.F1.reader" in by_fqn
    assert by_fqn["ltype.F1.reader"].is_nested is True
    assert "ltype.F1.reader.Read" in by_fqn
    assert by_fqn["ltype.F1.reader.Read"].scope == "ltype.F1.reader"
    assert by_fqn["ltype.F1.reader.Read"].is_nested is True

    assert "ltype.F1.aliasCfg" in by_fqn
    assert by_fqn["ltype.F1.aliasCfg"].is_nested is True
    assert "ltype.F1.namedInt" in by_fqn
    assert by_fqn["ltype.F1.namedInt"].is_nested is True


def test_go_lone_surrogate_content_and_go_defer_generic_snippets(tmp_path: Path) -> None:
    extractor = GoSymbolExtractor()

    surrogate_code = "package surr\n// bad \ud800 comment\nfunc Ok() {}\n"
    res_surr = extractor.extract_file(tmp_path / "surr.go", content=surrogate_code)
    assert not res_surr.has_errors
    assert any(s.name == "Ok" for s in res_surr.symbols)

    generic_code = """package gdef

import "github.com/acme/gen"

func GenericOne[T any](x T) {}

func Run() {
    go GenericOne[int](1)
    defer gen.Transform[string]("ok")
}
"""
    f = tmp_path / "gdef.go"
    f.write_text(generic_code, encoding="utf-8")
    res_gen = extractor.extract_file(f)
    assert not res_gen.has_errors

    by_callee = {c.callee_name: c for c in res_gen.calls}
    assert by_callee["GenericOne"].call_snippet == "go GenericOne[int](1)"
    assert by_callee["gen.Transform"].call_snippet == 'defer gen.Transform[string]("ok")'


def test_go_indexed_callable_index_subexpressions_and_generics(tmp_path: Path) -> None:
    code = """package idxc
import "example.com/pkg"

type MyType int

func getIdx() int { return 0 }
func getRow() int { return 0 }
func getCol() int { return 0 }
func getKey() string { return "k" }
func getMap() map[string]func(int) { return nil }
func GenericFn[T any](args ...T) {}
func intHelper() {}

func Run(handlers []func(int), matrix [][]func(int)) {
    handlers[getIdx()](1)
    matrix[getRow()][getCol()](2)
    go handlers[getIdx()](3)
    defer pkg.Handlers[getIdx()](4)
    (getMap()[getKey()])(5)
    GenericFn[MyType]()
    GenericFn[int](1, 2)
    GenericFn[intHelper](1, 2)
}
"""
    f = tmp_path / "idxc.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    run_calls = [c for c in res.calls if c.caller_fqn == "idxc.Run"]
    callees = [c.callee_name for c in run_calls]

    assert callees == [
        "handlers",
        "getIdx",
        "matrix",
        "getRow",
        "getCol",
        "handlers",
        "getIdx",
        "pkg.Handlers",
        "getIdx",
        "getMap",
        "<returned_callable>",
        "getKey",
        "GenericFn",
        "GenericFn",
        "GenericFn",
    ]
    assert "MyType" not in callees
    assert "int" not in callees
    assert "intHelper" not in callees

    go_calls = [c for c in run_calls if c.call_snippet.startswith("go ")]
    assert [c.callee_name for c in go_calls] == ["handlers"]
    defer_calls = [c for c in run_calls if c.call_snippet.startswith("defer ")]
    assert [c.callee_name for c in defer_calls] == ["pkg.Handlers"]


def test_go_same_function_inner_block_local_type_fqn_uniqueness(tmp_path: Path) -> None:
    code = """package inner
func F1(flag bool) {
    if flag {
        type cfg struct {
            A int
        }
        type Runner interface {
            Run() int
        }
        type aliasCfg = cfg
        type namedVal int
    } else {
        type cfg struct {
            B string
        }
        type Runner interface {
            Run() string
        }
        type aliasCfg = cfg
        type namedVal string
    }
}

func GroupedLocalTypes(flag bool) {
    if flag {
        type (
            A struct { X int }
            B interface { Do() int }
            C = int
            D string
        )
    } else {
        type (
            A struct { Y string }
            B interface { Do() string }
            C = string
            D int
        )
    }
}
"""
    f = tmp_path / "inner.go"
    f.write_text(code, encoding="utf-8")

    extractor = GoSymbolExtractor()
    res = extractor.extract_file(f)
    assert not res.has_errors

    fqns = [s.fully_qualified_name for s in res.symbols]
    assert len(fqns) == len(set(fqns))

    by_fqn = {s.fully_qualified_name: s for s in res.symbols}

    # First occurrence keeps clean FQN; second occurrence in else branch gets @L_C suffix
    assert "inner.F1.cfg" in by_fqn
    second_cfgs = [
        s for s in res.symbols if s.name == "cfg" and s.scope == "inner.F1"
    ]
    assert len(second_cfgs) == 2
    assert any(s.fully_qualified_name.startswith("inner.F1.cfg@L") for s in second_cfgs)
    assert all(s.is_nested is True for s in second_cfgs)

    runners = [s for s in res.symbols if s.name == "Runner" and s.scope == "inner.F1"]
    assert len(runners) == 2
    disambig_runner = next(
        s for s in runners if s.fully_qualified_name.startswith("inner.F1.Runner@L")
    )
    run_methods = [
        s
        for s in res.symbols
        if s.name == "Run" and s.kind == SymbolKind.METHOD
    ]
    assert len(run_methods) == 2
    assert {m.scope for m in run_methods} == {
        "inner.F1.Runner",
        disambig_runner.fully_qualified_name,
    }
    assert {m.fully_qualified_name for m in run_methods} == {
        "inner.F1.Runner.Run",
        f"{disambig_runner.fully_qualified_name}.Run",
    }
    assert all(m.is_nested is True for m in run_methods)

    # Alias and named type_def collisions also disambiguated
    assert any(
        s.fully_qualified_name.startswith("inner.F1.aliasCfg@L")
        for s in res.symbols
        if s.name == "aliasCfg"
    )
    assert any(
        s.fully_qualified_name.startswith("inner.F1.namedVal@L")
        for s in res.symbols
        if s.name == "namedVal"
    )

    # Grouped type (...) in if/else blocks also unique including interface method_elem
    for gname in ("A", "B", "C", "D"):
        matching = [
            s for s in res.symbols if s.name == gname and s.scope == "inner.GroupedLocalTypes"
        ]
        assert len(matching) == 2
        assert matching[0].fully_qualified_name == f"inner.GroupedLocalTypes.{gname}"
        assert matching[1].fully_qualified_name.startswith(
            f"inner.GroupedLocalTypes.{gname}@L"
        )
        assert all(s.is_nested is True for s in matching)

    do_methods = [s for s in res.symbols if s.name == "Do" and s.kind == SymbolKind.METHOD]
    assert len(do_methods) == 2
    assert len({m.fully_qualified_name for m in do_methods}) == 2
    assert len({m.scope for m in do_methods}) == 2

