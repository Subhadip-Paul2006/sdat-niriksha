"""Cross-file function and method call resolver for SDAT Project Intelligence.

Correlates CallEdge invocations to concrete SymbolDefinition declarations across files.

Invariants:
1. No fuzzy substring guessing: resolution requires concrete import or scope evidence.
2. Unambiguous attribution: handles same-name functions across different modules.
3. Class method resolution: resolves `self.method()` and `cls.method()` within enclosing class hierarchy.
4. Preserves unresolved and external calls with explicit status indicators.
"""

from __future__ import annotations

import re
import unicodedata
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..models import CallEdge, DependencyEdge, SymbolDefinition, SymbolKind
from .module_resolver import ModuleResolver, ResolvedImport

_TREE_SITTER_AVAILABLE = False
_GO_LANGUAGE: Any = None
_TS_Parser: Any = None

try:
    import tree_sitter_go as _tsgo
    from tree_sitter import Language as _TSLanguage
    from tree_sitter import Parser as _TSParserCls

    if hasattr(_tsgo, "language"):
        _GO_LANGUAGE = _TSLanguage(_tsgo.language())
    _TS_Parser = _TSParserCls
    _TREE_SITTER_AVAILABLE = _GO_LANGUAGE is not None and _TS_Parser is not None
except Exception:
    _TREE_SITTER_AVAILABLE = False
    _GO_LANGUAGE = None
    _TS_Parser = None

_MAX_GO_FILE_BYTES = 5 * 1024 * 1024
_GO_MAJOR_VERSION_SUFFIX_RE = re.compile(r"^v([2-9]|[1-9]\d+)$")
_GO_METHOD_RECEIVER_RE = re.compile(r"^\s*func\s*\(\s*([A-Za-z_]\w*)(?:\s*\*|\s+[A-Za-z_*])")
_GO_FUNC_LIT_POS_RE = re.compile(r"^<func_literal>@L(\d+)_C(\d+)$")
_GO_KEYWORDS = frozenset(
    {
        "break",
        "case",
        "chan",
        "const",
        "continue",
        "default",
        "defer",
        "else",
        "fallthrough",
        "for",
        "func",
        "go",
        "goto",
        "if",
        "import",
        "interface",
        "map",
        "package",
        "range",
        "return",
        "select",
        "struct",
        "switch",
        "type",
        "var",
    }
)
_GO_NON_ASI_KEYWORDS = frozenset(
    {
        "case",
        "chan",
        "const",
        "default",
        "defer",
        "else",
        "for",
        "func",
        "go",
        "goto",
        "if",
        "import",
        "interface",
        "map",
        "package",
        "range",
        "select",
        "struct",
        "switch",
        "type",
        "var",
    }
)
_GO_PREDECLARED_LITERALS = frozenset({"nil", "true", "false", "iota"})
_GO_THREE_CHAR_OPS = frozenset({"...", "<<=", ">>=", "&^="})
_GO_TWO_CHAR_OPS = frozenset(
    {
        ":=",
        "<-",
        "==",
        "!=",
        "<=",
        ">=",
        "+=",
        "-=",
        "*=",
        "/=",
        "%=",
        "&=",
        "|=",
        "^=",
        "&&",
        "||",
        "++",
        "--",
        "<<",
        ">>",
        "&^",
    }
)
_GO_ASSIGN_OR_SEND_OPS = frozenset(
    {
        ":=",
        "=",
        "<-",
        "+=",
        "-=",
        "*=",
        "/=",
        "%=",
        "&=",
        "|=",
        "^=",
        "<<=",
        ">>=",
        "&^=",
    }
)
_GO_LOCAL_SCOPE_NODES = frozenset(
    {
        "block",
        "if_statement",
        "for_statement",
        "expression_switch_statement",
        "type_switch_statement",
        "communication_case",
        "expression_case",
        "type_case",
        "default_case",
    }
)
_GO_CALLABLE_NODES = frozenset(
    {
        "function_declaration",
        "method_declaration",
        "func_literal",
    }
)


@dataclass(frozen=True, slots=True)
class _GoLexToken:
    """A lightweight lexical token for Go fallback scanning."""

    kind: str
    text: str
    start_pos: int
    end_pos: int
    line: int
    col: int
    start_byte: int = 0
    end_byte: int = 0


@dataclass(frozen=True, slots=True)
class _GoLocalShadow:
    """A locally declared Go identifier inside a callable and its lexical span."""

    name: str
    decl_line: int
    scope_start_line: int
    scope_end_line: int
    decl_end_line: int = 0
    decl_start_byte: int = -1
    effective_byte: int = -1
    scope_start_byte: int = -1
    scope_end_byte: int = -1


@dataclass(frozen=True, slots=True)
class _GoFileLexicalInfo:
    """AST- or lexical-extracted local shadows, call offsets, and func_literal spans."""

    shadows: tuple[_GoLocalShadow, ...]
    call_bytes_by_key: Mapping[tuple[int, str, str], tuple[int, ...]]
    call_bytes_by_line_callee: Mapping[tuple[int, str], tuple[int, ...]]
    func_lit_bytes_by_line_range: Mapping[tuple[int, int], tuple[tuple[int, int], ...]]
    func_lit_spans_by_pos: Mapping[tuple[int, int], tuple[int, int]] = field(default_factory=dict)
    func_lit_assigned_names: Mapping[tuple[int, int], str] = field(default_factory=dict)
_GO_BUILTINS = frozenset(
    {
        # Predeclared built-in functions
        "append",
        "cap",
        "clear",
        "close",
        "complex",
        "copy",
        "delete",
        "imag",
        "len",
        "make",
        "max",
        "min",
        "new",
        "panic",
        "print",
        "println",
        "real",
        "recover",
        # Predeclared scalar/interface types usable in conversion expressions
        "any",
        "bool",
        "byte",
        "complex64",
        "complex128",
        "error",
        "float32",
        "float64",
        "int",
        "int8",
        "int16",
        "int32",
        "int64",
        "rune",
        "string",
        "uint",
        "uint8",
        "uint16",
        "uint32",
        "uint64",
        "uintptr",
    }
)


def _is_go_exported(name: str) -> bool:
    """Return True if a Go identifier is exported (Unicode category Lu)."""
    return bool(name) and unicodedata.category(name[0]) == "Lu"


def _derive_go_import_local_name(import_path: str) -> str:
    """Derive default local package name for a Go import path, stripping /v2+ suffixes."""
    parts = [p for p in import_path.strip().split("/") if p]
    if not parts:
        return ""
    if len(parts) >= 2 and _GO_MAJOR_VERSION_SUFFIX_RE.match(parts[-1]):
        return parts[-2]
    return parts[-1]


def _strip_go_type_modifiers(type_str: str) -> str:
    """Strip pointer stars and generic type arguments from a Go type expression.

    Returns an empty string for unnamed composite/slice/map/chan/func types.
    """
    cleaned = type_str.strip().lstrip("*").strip()
    if not cleaned:
        return ""
    if cleaned.startswith(
        (
            "[]",
            "[",
            "map[",
            "chan ",
            "chan<-",
            "<-chan",
            "func(",
            "func (",
            "struct{",
            "struct {",
            "interface{",
            "interface {",
        )
    ):
        return ""
    bracket_idx = cleaned.find("[")
    if bracket_idx != -1:
        cleaned = cleaned[:bracket_idx].strip()
    return cleaned


def _read_go_package_name_static(file_path: Path) -> str | None:
    """Read the declared Go package identifier from a .go file on disk without running Go."""
    try:
        if not file_path.is_file() or file_path.stat().st_size > _MAX_GO_FILE_BYTES:
            return None
        raw = file_path.read_bytes()
    except OSError:
        return None
    if len(raw) > _MAX_GO_FILE_BYTES:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1", errors="replace")
    if text.startswith("\ufeff"):
        text = text[1:]

    n = len(text)

    def _skip_ws_and_comments(pos: int) -> int:
        while pos < n:
            ch = text[pos]
            if ch.isspace():
                pos += 1
            elif text.startswith("//", pos):
                nl = text.find("\n", pos + 2)
                pos = n if nl == -1 else nl + 1
            elif text.startswith("/*", pos):
                end = text.find("*/", pos + 2)
                if end == -1:
                    return n
                pos = end + 2
            else:
                break
        return pos

    idx = _skip_ws_and_comments(0)
    if not text.startswith("package", idx):
        return None
    after_kw = idx + len("package")
    if after_kw < n and (text[after_kw] == "_" or text[after_kw].isalnum()):
        return None

    idx = _skip_ws_and_comments(after_kw)
    if idx >= n:
        return None
    first = text[idx]
    if not (first == "_" or first.isalpha()):
        return None
    end_idx = idx + 1
    while end_idx < n and (text[end_idx] == "_" or text[end_idx].isalnum()):
        end_idx += 1
    ident = text[idx:end_idx]
    return ident if ident and ident != "_" else None


def _normalize_go_source_bytes(source_bytes: bytes) -> tuple[str, bytes]:
    """Decode Go source bytes (UTF-8 with latin-1 fallback) and normalize to UTF-8 bytes."""
    try:
        text = source_bytes.decode("utf-8")
        return text, source_bytes
    except UnicodeDecodeError:
        text = source_bytes.decode("latin-1", errors="replace")
        return text, text.encode("utf-8", errors="replace")


def _collect_go_lexical_info_from_bytes(source_bytes: bytes) -> _GoFileLexicalInfo:
    """Extract local shadows, call byte offsets, and func_literal spans via Go AST."""
    empty = _GoFileLexicalInfo(
        shadows=(),
        call_bytes_by_key={},
        call_bytes_by_line_callee={},
        func_lit_bytes_by_line_range={},
    )
    if not _TREE_SITTER_AVAILABLE or _GO_LANGUAGE is None or _TS_Parser is None:
        return empty

    _, source_bytes = _normalize_go_source_bytes(source_bytes)
    try:
        parser = _TS_Parser(_GO_LANGUAGE)
        tree = parser.parse(source_bytes)
    except Exception:
        return empty

    shadows: list[_GoLocalShadow] = []
    call_bytes_by_key_mut: dict[tuple[int, str, str], list[int]] = {}
    call_bytes_by_lc_mut: dict[tuple[int, str], list[int]] = {}
    pending_value_refs: list[tuple[int, str, str, int]] = []
    func_lit_bytes_mut: dict[tuple[int, int], list[tuple[int, int]]] = {}
    func_lit_spans_by_pos_mut: dict[tuple[int, int], tuple[int, int]] = {}
    func_lit_assigned_names_mut: dict[tuple[int, int], str] = {}

    def _node_text(node: Any) -> str:
        return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace").strip()

    def _snippet(node: Any) -> str:
        return " ".join(_node_text(node).split())[:160]

    def _record_call_site(
        line_num: int,
        callee_name: str,
        snippet: str,
        start_byte: int,
        *,
        include_line_callee: bool = True,
    ) -> None:
        if not callee_name:
            return
        if not include_line_callee:
            if snippet:
                pending_value_refs.append((line_num, callee_name, snippet, start_byte))
            return
        if snippet:
            call_bytes_by_key_mut.setdefault((line_num, callee_name, snippet), []).append(
                start_byte
            )
        call_bytes_by_lc_mut.setdefault((line_num, callee_name), []).append(start_byte)

    def _selector_chain(node: Any) -> str | None:
        if node is None or node.is_missing or node.type == "ERROR":
            return None
        if node.type == "identifier":
            return _node_text(node)
        if node.type == "selector_expression":
            operand = node.child_by_field_name("operand")
            field = node.child_by_field_name("field")
            if operand is None or field is None or field.is_missing:
                return None
            prefix = _selector_chain(operand)
            field_name = _node_text(field)
            if prefix and field_name:
                return f"{prefix}.{field_name}"
        return None

    def _unwrap_call_target(fn_node: Any) -> Any:
        curr = fn_node
        while curr is not None and not curr.is_missing and curr.type != "ERROR":
            if curr.type == "parenthesized_expression":
                inner = None
                for ch in curr.children:
                    if ch.type not in ("(", ")"):
                        inner = ch
                        break
                curr = inner
            elif curr.type == "index_expression":
                curr = curr.child_by_field_name("operand")
            else:
                break
        return curr

    def _extract_call_expr_callee(call_node: Any) -> str:
        target = _unwrap_call_target(call_node.child_by_field_name("function"))
        if target is None or target.is_missing or target.type == "ERROR":
            return ""
        if target.type == "identifier":
            return _node_text(target)
        if target.type == "selector_expression":
            chain = _selector_chain(target)
            if chain:
                return chain
            field = target.child_by_field_name("field")
            if field is not None and not field.is_missing:
                return _node_text(field)
            return ""
        if target.type == "call_expression":
            return "<returned_callable>"
        return ""

    def _collect_lhs_idents(node: Any) -> list[str]:
        if node is None or node.is_missing or node.type == "ERROR":
            return []
        if node.type == "identifier":
            name = _node_text(node)
            return [name] if name and name != "_" else []
        if node.type == "expression_list":
            out: list[str] = []
            for ch in node.children:
                if ch.type == "identifier" and not ch.is_missing:
                    name = _node_text(ch)
                    if name and name != "_":
                        out.append(name)
            return out
        return []

    def _unwrap_paren(node: Any) -> Any:
        curr = node
        while (
            curr is not None
            and not curr.is_missing
            and curr.type == "parenthesized_expression"
        ):
            inner = None
            for ch in curr.children:
                if ch.type not in ("(", ")"):
                    inner = ch
                    break
            curr = inner
        return curr

    def _is_lhs_expr(expr_node: Any) -> bool:
        curr = expr_node
        while curr is not None and curr.parent is not None:
            anc = curr.parent
            if anc.type in ("short_var_declaration", "assignment_statement"):
                return bool(anc.child_by_field_name("left") == curr)
            if anc.type in ("parenthesized_expression", "expression_list"):
                curr = anc
            else:
                break
        return False

    def _collect_raw_lhs_idents(node: Any) -> list[str]:
        node = _unwrap_paren(node)
        if node is None or node.is_missing or node.type == "ERROR":
            return []
        if node.type in ("identifier", "blank_identifier"):
            return [_node_text(node)]
        if node.type == "expression_list":
            out: list[str] = []
            for ch in node.children:
                if ch.type == "," or ch.is_missing or ch.type == "ERROR":
                    continue
                unwrapped = _unwrap_paren(ch)
                if (
                    unwrapped is not None
                    and not unwrapped.is_missing
                    and unwrapped.type in ("identifier", "blank_identifier")
                ):
                    out.append(_node_text(unwrapped))
                else:
                    out.append("")
            return out
        return []

    def _record_rhs_func_lit_assignments(raw_lhs: list[str], val_node: Any) -> None:
        if not raw_lhs or val_node is None or val_node.is_missing or val_node.type == "ERROR":
            return
        unwrapped_val = _unwrap_paren(val_node)
        if unwrapped_val is not None and unwrapped_val.type == "func_literal":
            if len(raw_lhs) == 1 and raw_lhs[0] and raw_lhs[0] != "_":
                func_lit_assigned_names_mut[(unwrapped_val.start_byte, unwrapped_val.end_byte)] = (
                    raw_lhs[0]
                )
            return
        if val_node.type == "expression_list":
            rhs_exprs = [
                ch
                for ch in val_node.children
                if ch.type != "," and not ch.is_missing and ch.type != "ERROR"
            ]
            if len(rhs_exprs) == len(raw_lhs):
                for lhs_nm, expr in zip(raw_lhs, rhs_exprs):
                    unwrapped_expr = _unwrap_paren(expr)
                    if (
                        unwrapped_expr is not None
                        and unwrapped_expr.type == "func_literal"
                        and lhs_nm
                        and lhs_nm != "_"
                    ):
                        func_lit_assigned_names_mut[
                            (unwrapped_expr.start_byte, unwrapped_expr.end_byte)
                        ] = lhs_nm

    def _iter_decl_specs(decl_node: Any, spec_type: str, list_type: str) -> list[Any]:
        specs: list[Any] = []
        for ch in decl_node.children:
            if ch.is_missing or ch.type == "ERROR":
                continue
            if ch.type == spec_type:
                specs.append(ch)
            elif ch.type == list_type:
                for sub in ch.children:
                    if sub.type == spec_type and not sub.is_missing:
                        specs.append(sub)
        return specs

    def _collect_call_sites(node: Any) -> None:
        if node is None or node.is_missing or node.type == "ERROR":
            return
        ntype = node.type

        if ntype == "func_literal":
            lr = (node.start_point.row + 1, node.end_point.row + 1)
            span = (node.start_byte, node.end_byte)
            func_lit_bytes_mut.setdefault(lr, []).append(span)
            func_lit_spans_by_pos_mut[(node.start_point.row + 1, node.start_point.column + 1)] = span
        elif ntype == "call_expression":
            callee = _extract_call_expr_callee(node)
            if callee:
                parent = node.parent
                snippet_node = node
                if parent is not None and parent.type in ("go_statement", "defer_statement"):
                    for ch in parent.children:
                        if ch.type not in ("go", "defer") and not ch.is_missing and ch.type != "ERROR":
                            if ch == node:
                                snippet_node = parent
                            break
                _record_call_site(
                    node.start_point.row + 1,
                    callee,
                    _snippet(snippet_node),
                    node.start_byte,
                )
        elif ntype in ("go_statement", "defer_statement"):
            expr_child = None
            for ch in node.children:
                if ch.type not in ("go", "defer") and not ch.is_missing and ch.type != "ERROR":
                    expr_child = ch
                    break
            if expr_child is not None:
                if expr_child.type == "identifier":
                    _record_call_site(
                        node.start_point.row + 1,
                        _node_text(expr_child),
                        _snippet(node),
                        node.start_byte,
                    )
                elif expr_child.type == "selector_expression":
                    chain = _selector_chain(expr_child)
                    callee = chain or ""
                    if not callee:
                        field = expr_child.child_by_field_name("field")
                        if field is not None and not field.is_missing:
                            callee = _node_text(field)
                    _record_call_site(
                        node.start_point.row + 1,
                        callee,
                        _snippet(node),
                        node.start_byte,
                    )
        elif ntype == "type_conversion_expression":
            type_node = node.child_by_field_name("type")
            if type_node is not None and type_node.type == "generic_type" and not type_node.is_missing:
                parent = node.parent
                snippet_node = node
                if parent is not None and parent.type in ("go_statement", "defer_statement"):
                    for ch in parent.children:
                        if ch.type not in ("go", "defer") and not ch.is_missing and ch.type != "ERROR":
                            if ch == node:
                                snippet_node = parent
                            break
                inner_type = type_node.child_by_field_name("type")
                if inner_type is not None and not inner_type.is_missing:
                    if inner_type.type == "type_identifier":
                        _record_call_site(
                            node.start_point.row + 1,
                            _node_text(inner_type),
                            _snippet(snippet_node),
                            node.start_byte,
                        )
                    elif inner_type.type == "qualified_type":
                        pkg_node = inner_type.child_by_field_name("package")
                        name_node = inner_type.child_by_field_name("name")
                        if (
                            pkg_node is not None
                            and name_node is not None
                            and not pkg_node.is_missing
                            and not name_node.is_missing
                        ):
                            pkg_ident = _node_text(pkg_node)
                            fn_ident = _node_text(name_node)
                            if pkg_ident and fn_ident:
                                _record_call_site(
                                    node.start_point.row + 1,
                                    f"{pkg_ident}.{fn_ident}",
                                    _snippet(snippet_node),
                                    node.start_byte,
                                )
        elif ntype == "identifier" and node.parent is not None:
            parent = node.parent
            ptype = parent.type
            gp = parent.parent
            is_value_ref = (
                ptype in ("return_statement", "argument_list")
                or (ptype == "parenthesized_expression" and not _is_lhs_expr(parent))
                or (
                    ptype == "literal_element"
                    and not (
                        gp is not None
                        and gp.type == "keyed_element"
                        and gp.child_by_field_name("key") == parent
                    )
                )
                or (ptype == "keyed_element" and parent.child_by_field_name("value") == node)
                or (
                    ptype == "type_conversion_expression"
                    and parent.child_by_field_name("operand") == node
                )
                or (
                    ptype == "expression_list"
                    and gp is not None
                    and (
                        gp.type == "return_statement"
                        or (
                            gp.type in ("short_var_declaration", "assignment_statement")
                            and gp.child_by_field_name("right") == parent
                        )
                        or (gp.type == "var_spec" and gp.child_by_field_name("value") == parent)
                    )
                )
            )
            if is_value_ref:
                ident_name = _node_text(node)
                if ident_name and ident_name != "_":
                    _record_call_site(
                        node.start_point.row + 1,
                        ident_name,
                        _snippet(parent),
                        node.start_byte,
                        include_line_callee=False,
                    )

        for ch in node.children:
            _collect_call_sites(ch)

    def _visit(
        node: Any,
        callable_depth: int,
        scope_stack: list[tuple[int, int, int, int]],
    ) -> None:
        if node is None or node.is_missing or node.type == "ERROR":
            return
        ntype = node.type

        if ntype in _GO_CALLABLE_NODES:
            scope_stack.append(
                (
                    node.start_point.row + 1,
                    node.end_point.row + 1,
                    node.start_byte,
                    node.end_byte,
                )
            )
            try:
                for ch in node.children:
                    _visit(ch, callable_depth + 1, scope_stack)
            finally:
                scope_stack.pop()
            return

        if callable_depth > 0 and ntype in _GO_LOCAL_SCOPE_NODES:
            span = (
                node.start_point.row + 1,
                node.end_point.row + 1,
                node.start_byte,
                node.end_byte,
            )
            scope_stack.append(span)
            try:
                if ntype == "type_switch_statement":
                    alias_node = node.child_by_field_name("alias")
                    val_node = node.child_by_field_name("value")
                    eff_node = val_node if val_node is not None else (alias_node or node)
                    decl_line = node.start_point.row + 1
                    decl_end_line = eff_node.end_point.row + 1
                    for name in _collect_lhs_idents(alias_node):
                        shadows.append(
                            _GoLocalShadow(
                                name=name,
                                decl_line=decl_line,
                                scope_start_line=span[0],
                                scope_end_line=span[1],
                                decl_end_line=decl_end_line,
                                decl_start_byte=node.start_byte,
                                effective_byte=eff_node.end_byte,
                                scope_start_byte=span[2],
                                scope_end_byte=span[3],
                            )
                        )
                for ch in node.children:
                    _visit(ch, callable_depth, scope_stack)
            finally:
                scope_stack.pop()
            return

        if callable_depth > 0 and scope_stack:
            cur_scope = scope_stack[-1]
            if ntype == "short_var_declaration":
                decl_line = node.start_point.row + 1
                decl_end_line = node.end_point.row + 1
                left_node = node.child_by_field_name("left")
                right_node = node.child_by_field_name("right")
                _record_rhs_func_lit_assignments(_collect_raw_lhs_idents(left_node), right_node)
                for name in _collect_lhs_idents(left_node):
                    shadows.append(
                        _GoLocalShadow(
                            name=name,
                            decl_line=decl_line,
                            scope_start_line=cur_scope[0],
                            scope_end_line=cur_scope[1],
                            decl_end_line=decl_end_line,
                            decl_start_byte=node.start_byte,
                            effective_byte=node.end_byte,
                            scope_start_byte=cur_scope[2],
                            scope_end_byte=cur_scope[3],
                        )
                    )
                if right_node is not None:
                    _visit(right_node, callable_depth, scope_stack)
                return

            if ntype == "assignment_statement":
                left_node = node.child_by_field_name("left")
                right_node = node.child_by_field_name("right")
                _record_rhs_func_lit_assignments(_collect_raw_lhs_idents(left_node), right_node)
                for ch in node.children:
                    _visit(ch, callable_depth, scope_stack)
                return

            if ntype in ("range_clause", "receive_statement"):
                if any(ch.type == ":=" for ch in node.children):
                    decl_line = node.start_point.row + 1
                    decl_end_line = node.end_point.row + 1
                    for name in _collect_lhs_idents(node.child_by_field_name("left")):
                        shadows.append(
                            _GoLocalShadow(
                                name=name,
                                decl_line=decl_line,
                                scope_start_line=cur_scope[0],
                                scope_end_line=cur_scope[1],
                                decl_end_line=decl_end_line,
                                decl_start_byte=node.start_byte,
                                effective_byte=node.end_byte,
                                scope_start_byte=cur_scope[2],
                                scope_end_byte=cur_scope[3],
                            )
                        )
                for ch in node.children:
                    _visit(ch, callable_depth, scope_stack)
                return

            if ntype == "var_declaration":
                for spec in _iter_decl_specs(node, "var_spec", "var_spec_list"):
                    decl_line = spec.start_point.row + 1
                    decl_end_line = spec.end_point.row + 1
                    spec_raw_lhs: list[str] = []
                    for ch in spec.children:
                        if ch.type in ("identifier", "blank_identifier") and not ch.is_missing:
                            name = _node_text(ch)
                            spec_raw_lhs.append(name)
                            if name and name != "_":
                                shadows.append(
                                    _GoLocalShadow(
                                        name=name,
                                        decl_line=decl_line,
                                        scope_start_line=cur_scope[0],
                                        scope_end_line=cur_scope[1],
                                        decl_end_line=decl_end_line,
                                        decl_start_byte=spec.start_byte,
                                        effective_byte=spec.end_byte,
                                        scope_start_byte=cur_scope[2],
                                        scope_end_byte=cur_scope[3],
                                    )
                                )
                    val_node = spec.child_by_field_name("value")
                    if val_node is not None:
                        _record_rhs_func_lit_assignments(spec_raw_lhs, val_node)
                        _visit(val_node, callable_depth, scope_stack)
                return

            if ntype == "const_declaration":
                for spec in _iter_decl_specs(node, "const_spec", "const_spec_list"):
                    decl_line = spec.start_point.row + 1
                    decl_end_line = spec.end_point.row + 1
                    for ch in spec.children:
                        if ch.type == "identifier" and not ch.is_missing:
                            name = _node_text(ch)
                            if name and name != "_":
                                shadows.append(
                                    _GoLocalShadow(
                                        name=name,
                                        decl_line=decl_line,
                                        scope_start_line=cur_scope[0],
                                        scope_end_line=cur_scope[1],
                                        decl_end_line=decl_end_line,
                                        decl_start_byte=spec.start_byte,
                                        effective_byte=spec.end_byte,
                                        scope_start_byte=cur_scope[2],
                                        scope_end_byte=cur_scope[3],
                                    )
                                )
                    val_node = spec.child_by_field_name("value")
                    if val_node is not None:
                        _visit(val_node, callable_depth, scope_stack)
                return

            if ntype == "type_declaration":
                for ch in node.children:
                    if ch.type in ("type_spec", "type_alias") and not ch.is_missing:
                        name_node = ch.child_by_field_name("name")
                        if name_node is not None and not name_node.is_missing:
                            name = _node_text(name_node)
                            if name and name != "_":
                                shadows.append(
                                    _GoLocalShadow(
                                        name=name,
                                        decl_line=ch.start_point.row + 1,
                                        scope_start_line=cur_scope[0],
                                        scope_end_line=cur_scope[1],
                                        decl_end_line=ch.end_point.row + 1,
                                        decl_start_byte=ch.start_byte,
                                        effective_byte=ch.end_byte,
                                        scope_start_byte=cur_scope[2],
                                        scope_end_byte=cur_scope[3],
                                    )
                                )
                    elif ch.type == "type_spec_list" and not ch.is_missing:
                        for sub in ch.children:
                            if sub.type in ("type_spec", "type_alias") and not sub.is_missing:
                                name_node = sub.child_by_field_name("name")
                                if name_node is not None and not name_node.is_missing:
                                    name = _node_text(name_node)
                                    if name and name != "_":
                                        shadows.append(
                                            _GoLocalShadow(
                                                name=name,
                                                decl_line=sub.start_point.row + 1,
                                                scope_start_line=cur_scope[0],
                                                scope_end_line=cur_scope[1],
                                                decl_end_line=sub.end_point.row + 1,
                                                decl_start_byte=sub.start_byte,
                                                effective_byte=sub.end_byte,
                                                scope_start_byte=cur_scope[2],
                                                scope_end_byte=cur_scope[3],
                                            )
                                        )
                return

        for ch in node.children:
            _visit(ch, callable_depth, scope_stack)

    _collect_call_sites(tree.root_node)
    _visit(tree.root_node, 0, [])
    for line_num, callee_name, snippet, start_byte in pending_value_refs:
        if not any(
            s.name == callee_name
            and s.scope_start_byte <= start_byte <= s.scope_end_byte
            and start_byte >= s.effective_byte
            for s in shadows
        ):
            call_bytes_by_key_mut.setdefault((line_num, callee_name, snippet), []).append(
                start_byte
            )
    return _GoFileLexicalInfo(
        shadows=tuple(shadows),
        call_bytes_by_key={k: tuple(v) for k, v in call_bytes_by_key_mut.items()},
        call_bytes_by_line_callee={k: tuple(v) for k, v in call_bytes_by_lc_mut.items()},
        func_lit_bytes_by_line_range={k: tuple(v) for k, v in func_lit_bytes_mut.items()},
        func_lit_spans_by_pos=func_lit_spans_by_pos_mut,
        func_lit_assigned_names=func_lit_assigned_names_mut,
    )


def _tokenize_go_fallback(text: str) -> list[_GoLexToken]:
    """Tokenize Go source text with comment/string stripping and Go ASI semicolons."""
    n = len(text)
    pos = 0
    line = 1
    line_start = 0
    byte_line_pos = 0
    byte_line_col = 0
    is_ascii = text.isascii()
    last_byte_char_pos = 0
    total_byte_pos = 0
    tokens: list[_GoLexToken] = []
    last_sig: _GoLexToken | None = None

    def _utf8_col(char_pos: int) -> int:
        nonlocal byte_line_pos, byte_line_col
        if char_pos > byte_line_pos:
            if is_ascii:
                byte_line_col += char_pos - byte_line_pos
            else:
                byte_line_col += len(
                    text[byte_line_pos:char_pos].encode("utf-8", errors="replace")
                )
            byte_line_pos = char_pos
        return byte_line_col + 1

    def _utf8_byte(char_pos: int) -> int:
        nonlocal last_byte_char_pos, total_byte_pos
        if is_ascii:
            return char_pos
        if char_pos > last_byte_char_pos:
            total_byte_pos += len(
                text[last_byte_char_pos:char_pos].encode("utf-8", errors="replace")
            )
            last_byte_char_pos = char_pos
        elif char_pos < last_byte_char_pos:
            total_byte_pos = len(text[:char_pos].encode("utf-8", errors="replace"))
            last_byte_char_pos = char_pos
        return total_byte_pos

    def _emit_asi(nl_pos: int, nl_line: int, nl_col: int) -> None:
        nonlocal last_sig
        if last_sig is not None and (
            last_sig.kind in ("LIT", "NUM")
            or (last_sig.kind == "IDENT" and last_sig.text not in _GO_NON_ASI_KEYWORDS)
            or last_sig.text in (")", "]", "}", "++", "--")
        ):
            nl_byte = _utf8_byte(nl_pos)
            tokens.append(
                _GoLexToken("SEMI", ";", nl_pos, nl_pos, nl_line, nl_col, nl_byte, nl_byte)
            )
        last_sig = None

    while pos < n:
        ch = text[pos]
        if ch == "\n":
            _emit_asi(pos, line, _utf8_col(pos))
            pos += 1
            line += 1
            line_start = pos
            byte_line_pos = line_start
            byte_line_col = 0
            continue
        if ch == "\ufeff" or ch.isspace():
            pos += 1
            continue

        # Line comment: stop before '\n' so ASI triggers at end of line
        if text.startswith("//", pos):
            nl = text.find("\n", pos + 2)
            pos = n if nl == -1 else nl
            continue

        # Block comment: if it spans newlines, Go treats it as a newline for ASI
        if text.startswith("/*", pos):
            end = text.find("*/", pos + 2)
            end_pos = n if end == -1 else end + 2
            seg = text[pos:end_pos]
            nl_count = seg.count("\n")
            if nl_count > 0:
                first_nl = seg.find("\n")
                _emit_asi(pos + first_nl, line, _utf8_col(pos + first_nl))
                last_nl_rel = seg.rfind("\n")
                line += nl_count
                line_start = pos + last_nl_rel + 1
                byte_line_pos = line_start
                byte_line_col = 0
            pos = end_pos
            continue

        tok_line = line
        tok_col = _utf8_col(pos)

        # Raw string literal
        if ch == "`":
            start = pos
            start_byte = _utf8_byte(start)
            pos += 1
            while pos < n and text[pos] != "`":
                if text[pos] == "\n":
                    line += 1
                    line_start = pos + 1
                    byte_line_pos = line_start
                    byte_line_col = 0
                pos += 1
            if pos < n:
                pos += 1
            tok = _GoLexToken(
                "LIT",
                text[start:pos],
                start,
                pos,
                tok_line,
                tok_col,
                start_byte,
                _utf8_byte(pos),
            )
            tokens.append(tok)
            last_sig = tok
            continue

        # Interpreted string or rune literal
        if ch in ('"', "'"):
            quote = ch
            start = pos
            start_byte = _utf8_byte(start)
            pos += 1
            while pos < n:
                c = text[pos]
                if c == "\\":
                    pos = min(n, pos + 2)
                    continue
                if c == quote:
                    pos += 1
                    break
                if c == "\n":
                    break
                pos += 1
            tok = _GoLexToken(
                "LIT",
                text[start:pos],
                start,
                pos,
                tok_line,
                tok_col,
                start_byte,
                _utf8_byte(pos),
            )
            tokens.append(tok)
            last_sig = tok
            continue

        # Numeric literal
        if ch.isdigit() or (ch == "." and pos + 1 < n and text[pos + 1].isdigit()):
            start = pos
            start_byte = _utf8_byte(start)
            pos += 1
            while pos < n:
                c = text[pos]
                if c == "_" or c.isalnum() or c == ".":
                    pos += 1
                elif c in ("+", "-") and text[pos - 1] in ("e", "E", "p", "P"):
                    pos += 1
                else:
                    break
            tok = _GoLexToken(
                "NUM",
                text[start:pos],
                start,
                pos,
                tok_line,
                tok_col,
                start_byte,
                _utf8_byte(pos),
            )
            tokens.append(tok)
            last_sig = tok
            continue

        # Identifier or keyword
        if ch == "_" or ch.isalpha():
            start = pos
            start_byte = _utf8_byte(start)
            pos += 1
            while pos < n and (text[pos] == "_" or text[pos].isalnum()):
                pos += 1
            tok = _GoLexToken(
                "IDENT",
                text[start:pos],
                start,
                pos,
                tok_line,
                tok_col,
                start_byte,
                _utf8_byte(pos),
            )
            tokens.append(tok)
            last_sig = tok
            continue

        # Multi-character operators / punctuation
        matched_op: str | None = None
        if pos + 3 <= n and text[pos : pos + 3] in _GO_THREE_CHAR_OPS:
            matched_op = text[pos : pos + 3]
        elif pos + 2 <= n and text[pos : pos + 2] in _GO_TWO_CHAR_OPS:
            matched_op = text[pos : pos + 2]

        if matched_op is not None:
            end = pos + len(matched_op)
            tok = _GoLexToken(
                "OP",
                matched_op,
                pos,
                end,
                tok_line,
                tok_col,
                _utf8_byte(pos),
                _utf8_byte(end),
            )
            tokens.append(tok)
            last_sig = tok
            pos = end
            continue

        kind = "SEMI" if ch == ";" else "OP"
        tok = _GoLexToken(
            kind,
            ch,
            pos,
            pos + 1,
            tok_line,
            tok_col,
            _utf8_byte(pos),
            _utf8_byte(pos + 1),
        )
        tokens.append(tok)
        last_sig = None if kind == "SEMI" else tok
        pos += 1

    _emit_asi(n, line, _utf8_col(n))
    return tokens


def _is_go_chained_receiver_call_snippet(call_snippet: str, callee: str) -> bool:
    """Return True if call_snippet invokes .callee on a chained non-identifier receiver."""
    if not call_snippet or not callee:
        return False
    stripped = re.sub(r"^(?:go|defer)\b\s*", "", call_snippet.strip())
    if not stripped:
        return False
    tokens = [t for t in _tokenize_go_fallback(stripped) if t.kind != "SEMI"]
    if not tokens:
        return False

    def _build_delim_maps(
        toks: list[_GoLexToken],
    ) -> tuple[dict[int, int], dict[int, int], dict[int, int], dict[int, int]]:
        mp: dict[int, int] = {}
        mb: dict[int, int] = {}
        mc: dict[int, int] = {}
        ps: list[int] = []
        bs: list[int] = []
        cs: list[int] = []
        for idx_t, tk in enumerate(toks):
            if tk.text == "(":
                ps.append(idx_t)
            elif tk.text == ")" and ps:
                mp[ps.pop()] = idx_t
            elif tk.text == "[":
                bs.append(idx_t)
            elif tk.text == "]" and bs:
                mb[bs.pop()] = idx_t
            elif tk.text == "{":
                cs.append(idx_t)
            elif tk.text == "}" and cs:
                mc[cs.pop()] = idx_t
        rmb = {v: k for k, v in mb.items()}
        return mp, mb, mc, rmb

    mp, mb, mc, _ = _build_delim_maps(tokens)
    n = len(tokens)
    last_call_open = -1
    if not (tokens[0].text == "(" and mp.get(0) == n - 1):
        i = 0
        while i < n:
            tk = tokens[i]
            if tk.text == "(":
                is_call_pos = (
                    i > 0
                    and tokens[i - 1].text not in (".", "func")
                    and (tokens[i - 1].kind != "OP" or tokens[i - 1].text in (")", "]", "}"))
                )
                cp = mp.get(i, -1)
                if is_call_pos and (cp == n - 1 or cp == -1):
                    last_call_open = i
                    break
                if cp != -1:
                    i = cp + 1
                    continue
                break
            if tk.text == "[":
                cbr = mb.get(i, -1)
                if cbr == -1:
                    break
                i = cbr + 1
                continue
            if tk.text == "{":
                cb = mc.get(i, -1)
                if cb == -1:
                    break
                i = cb + 1
                continue
            if tk.text == ",":
                return False
            i += 1

    if last_call_open != -1:
        target = tokens[:last_call_open]
    elif tokens[0].text == "(" and mp.get(0) == n - 1:
        inner = tokens[1 : n - 1]
        imp, imb, imc, _ = _build_delim_maps(inner)
        i = 0
        while i < len(inner):
            tk = inner[i]
            if tk.text == "(":
                cp = imp.get(i, -1)
                if cp == -1:
                    break
                i = cp + 1
                continue
            if tk.text == "[":
                cbr = imb.get(i, -1)
                if cbr == -1:
                    break
                i = cbr + 1
                continue
            if tk.text == "{":
                cb = imc.get(i, -1)
                if cb == -1:
                    break
                i = cb + 1
                continue
            if tk.text == ",":
                return False
            i += 1
        target = inner
    else:
        target = tokens

    t_start = 0
    t_end = len(target)
    tmp, _, _, trmb = _build_delim_maps(target)
    while t_start < t_end:
        if target[t_start].text == "(" and tmp.get(t_start) == t_end - 1:
            t_start += 1
            t_end -= 1
            continue
        if target[t_end - 1].text == "]":
            bo = trmb.get(t_end - 1, -1)
            if bo > t_start:
                t_end = bo
                continue
        break

    unwrapped = target[t_start:t_end]
    if (
        len(unwrapped) < 3
        or unwrapped[-2].text != "."
        or unwrapped[-1].kind != "IDENT"
        or unwrapped[-1].text != callee
    ):
        return False

    recv = unwrapped[:-2]
    has_non_ident_delim = False
    rmp, rmb, rmc, _ = _build_delim_maps(recv)
    j = 0
    while j < len(recv):
        tk = recv[j]
        if tk.text == "(":
            has_non_ident_delim = True
            cp = rmp.get(j, -1)
            if cp == -1:
                return False
            j = cp + 1
            continue
        if tk.text == "[":
            has_non_ident_delim = True
            cbr = rmb.get(j, -1)
            if cbr == -1:
                return False
            j = cbr + 1
            continue
        if tk.text == "{":
            has_non_ident_delim = True
            cb = rmc.get(j, -1)
            if cb == -1:
                return False
            j = cb + 1
            continue
        if tk.kind == "OP" and tk.text != ".":
            return False
        if (
            tk.kind == "IDENT"
            and tk.text in _GO_KEYWORDS
            and tk.text not in ("func", "struct", "interface", "map", "chan")
        ):
            return False
        j += 1
    return has_non_ident_delim


def _collect_go_lexical_info_fallback(source_bytes: bytes) -> _GoFileLexicalInfo:
    """Lightweight comment/string/brace-aware Go lexical scanner when tree-sitter is absent."""
    text, _ = _normalize_go_source_bytes(source_bytes)

    tokens = _tokenize_go_fallback(text)
    if not tokens:
        return _GoFileLexicalInfo(
            shadows=(),
            call_bytes_by_key={},
            call_bytes_by_line_callee={},
            func_lit_bytes_by_line_range={},
        )

    num_tokens = len(tokens)
    match_paren: dict[int, int] = {}
    match_bracket: dict[int, int] = {}
    match_brace: dict[int, int] = {}
    p_stack: list[int] = []
    b_stack: list[int] = []
    c_stack: list[int] = []
    for idx, tok in enumerate(tokens):
        if tok.text == "(":
            p_stack.append(idx)
        elif tok.text == ")" and p_stack:
            match_paren[p_stack.pop()] = idx
        elif tok.text == "[":
            b_stack.append(idx)
        elif tok.text == "]" and b_stack:
            match_bracket[b_stack.pop()] = idx
        elif tok.text == "{":
            c_stack.append(idx)
        elif tok.text == "}" and c_stack:
            match_brace[c_stack.pop()] = idx
    rev_bracket: dict[int, int] = {v: k for k, v in match_bracket.items()}

    shadows: list[_GoLocalShadow] = []
    call_bytes_by_key_mut: dict[tuple[int, str, str], list[int]] = {}
    call_bytes_by_lc_mut: dict[tuple[int, str], list[int]] = {}
    pending_value_refs: list[tuple[int, str, str, int]] = []
    func_lit_bytes_mut: dict[tuple[int, int], list[tuple[int, int]]] = {}
    func_lit_spans_by_pos_mut: dict[tuple[int, int], tuple[int, int]] = {}
    func_lit_assigned_names_mut: dict[tuple[int, int], str] = {}

    def _record_call_site(
        line_num: int,
        callee_name: str,
        snippet: str,
        start_byte: int,
        *,
        include_line_callee: bool = True,
    ) -> None:
        if not callee_name:
            return
        if not include_line_callee:
            if snippet:
                pending_value_refs.append((line_num, callee_name, snippet, start_byte))
            return
        if snippet:
            call_bytes_by_key_mut.setdefault((line_num, callee_name, snippet), []).append(
                start_byte
            )
        call_bytes_by_lc_mut.setdefault((line_num, callee_name), []).append(start_byte)

    def _find_func_body(func_idx: int, limit_idx: int) -> tuple[int, int] | None:
        j = func_idx + 1
        paren = 0
        bracket = 0
        while j < limit_idx:
            t = tokens[j]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                if paren == 0:
                    return None
                paren -= 1
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                if bracket == 0:
                    return None
                bracket -= 1
            elif paren == 0 and bracket == 0:
                if t.kind == "SEMI" or t.text in ("=", ":=", ",", "}"):
                    return None
                if t.text in ("struct", "interface"):
                    if j + 1 < limit_idx and tokens[j + 1].text == "{":
                        cb = match_brace.get(j + 1, -1)
                        if cb != -1 and cb < limit_idx:
                            j = cb + 1
                            continue
                if t.text == "{":
                    cb = match_brace.get(j, -1)
                    if cb != -1 and cb < limit_idx:
                        return (j, cb)
                    return None
            j += 1
        return None

    def _try_parse_func_literal(func_idx: int, limit_idx: int) -> tuple[int, int] | None:
        if func_idx + 1 >= limit_idx or tokens[func_idx + 1].text != "(":
            return None
        if func_idx > 0 and tokens[func_idx - 1].text == "]":
            return None
        return _find_func_body(func_idx, limit_idx)

    def _find_stmt_end(start_idx: int, limit_idx: int) -> int:
        k = start_idx
        paren = 0
        bracket = 0
        brace = 0
        while k < limit_idx:
            t = tokens[k]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                bracket = max(0, bracket - 1)
            elif t.text == "{":
                brace += 1
            elif t.text == "}":
                if brace == 0:
                    return k
                brace -= 1
            elif paren == 0 and bracket == 0 and brace == 0 and t.kind == "SEMI":
                return k
            k += 1
        return limit_idx

    def _find_header_body_open(start_idx: int, limit_idx: int, stmt_kw: str = "") -> int:
        if not stmt_kw and start_idx > 0:
            stmt_kw = tokens[start_idx - 1].text
        k = start_idx
        paren = 0
        bracket = 0
        header_semis = 0
        seen_assign_or_send = False
        seen_range = False
        while k < limit_idx:
            t = tokens[k]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                bracket = max(0, bracket - 1)
            elif paren == 0 and bracket == 0:
                if t.text == "}":
                    return -1
                if stmt_kw == "select" and t.text == "{":
                    cb = match_brace.get(k, -1)
                    return k if cb != -1 and cb < limit_idx else -1
                if t.kind == "SEMI":
                    header_semis += 1
                    seen_assign_or_send = False
                    k += 1
                    continue
                if t.text == "range":
                    seen_range = True
                elif t.text in _GO_ASSIGN_OR_SEND_OPS:
                    seen_assign_or_send = True
                elif t.text == "func":
                    lit = _try_parse_func_literal(k, limit_idx)
                    if lit is not None:
                        k = lit[1] + 1
                        continue
                elif t.text in ("struct", "interface"):
                    if k + 1 < limit_idx and tokens[k + 1].text == "{":
                        cb = match_brace.get(k + 1, -1)
                        if cb != -1 and cb < limit_idx:
                            k = cb + 1
                            continue
                elif t.text == "{":
                    cb = match_brace.get(k, -1)
                    if cb == -1 or cb >= limit_idx:
                        return -1
                    nxt = tokens[cb + 1] if cb + 1 < limit_idx else None
                    if (
                        nxt is not None
                        and nxt.text not in ("else", "}", "case", "default")
                        and nxt.kind != "SEMI"
                    ):
                        k = cb + 1
                        continue
                    is_type_switch_guard = (
                        stmt_kw == "switch"
                        and k - 4 >= start_idx
                        and tokens[k - 4].text == "."
                        and tokens[k - 3].text == "("
                        and tokens[k - 2].text == "type"
                        and tokens[k - 1].text == ")"
                    )
                    if (
                        (stmt_kw == "if" and header_semis == 0 and seen_assign_or_send)
                        or (
                            stmt_kw == "switch"
                            and header_semis == 0
                            and seen_assign_or_send
                            and not is_type_switch_guard
                        )
                        or (
                            stmt_kw == "for"
                            and not seen_range
                            and seen_assign_or_send
                            and header_semis < 2
                        )
                    ):
                        k = cb + 1
                        continue
                    return k
            k += 1
        return -1

    def _find_if_chain_end(first_close_idx: int, limit_idx: int) -> int:
        cur_close = first_close_idx
        while cur_close + 1 < limit_idx and tokens[cur_close + 1].text == "else":
            else_idx = cur_close + 1
            if else_idx + 1 < limit_idx and tokens[else_idx + 1].text == "{":
                cb = match_brace.get(else_idx + 1, -1)
                if cb == -1 or cb >= limit_idx:
                    break
                cur_close = cb
            elif else_idx + 1 < limit_idx and tokens[else_idx + 1].text == "if":
                nxt_open = _find_header_body_open(else_idx + 2, limit_idx, "if")
                if nxt_open == -1:
                    break
                cb = match_brace.get(nxt_open, -1)
                if cb == -1 or cb >= limit_idx:
                    break
                cur_close = cb
            else:
                break
        return cur_close

    def _unwrap_paren_tokens(p_start: int, p_end: int) -> tuple[int, int]:
        s_i, e_i = p_start, p_end
        while s_i + 1 < e_i and tokens[s_i].text == "(" and match_paren.get(s_i) == e_i - 1:
            s_i += 1
            e_i -= 1
        return s_i, e_i

    def _unwrap_paren_and_index(
        s_i: int, e_i: int
    ) -> tuple[int, int, list[tuple[int, int]]]:
        inner_brackets: list[tuple[int, int]] = []
        while s_i < e_i:
            if tokens[s_i].text == "(" and match_paren.get(s_i) == e_i - 1:
                s_i += 1
                e_i -= 1
                continue
            if tokens[e_i - 1].text == "]":
                b_open = rev_bracket.get(e_i - 1, -1)
                if b_open > s_i:
                    inner_brackets.append((b_open, e_i - 1))
                    e_i = b_open
                    continue
            break
        inner_brackets.reverse()
        return s_i, e_i, inner_brackets

    def _has_no_top_level_binop(s_i: int, e_i: int) -> bool:
        k_i = s_i
        while k_i < e_i:
            tk = tokens[k_i]
            if tk.text == "(":
                cp = match_paren.get(k_i, -1)
                if cp == -1 or cp >= e_i:
                    return False
                k_i = cp + 1
                continue
            if tk.text == "[":
                cbr = match_bracket.get(k_i, -1)
                if cbr == -1 or cbr >= e_i:
                    return False
                k_i = cbr + 1
                continue
            if tk.text == "{":
                cb = match_brace.get(k_i, -1)
                if cb == -1 or cb >= e_i:
                    return False
                k_i = cb + 1
                continue
            if tk.kind == "SEMI" or (tk.kind == "OP" and tk.text != "."):
                return False
            k_i += 1
        return True

    def _match_ident_chain(s_i: int, e_i: int) -> list[str] | None:
        if s_i >= e_i:
            return None
        first = tokens[s_i]
        if (
            first.kind != "IDENT"
            or first.text in _GO_KEYWORDS
            or first.text in _GO_PREDECLARED_LITERALS
        ):
            return None
        parts = [first.text]
        pos_i = s_i + 1
        while (
            pos_i + 1 < e_i
            and tokens[pos_i].text == "."
            and tokens[pos_i + 1].kind == "IDENT"
        ):
            parts.append(tokens[pos_i + 1].text)
            pos_i += 2
        while pos_i < e_i and tokens[pos_i].text == "[":
            cbr = match_bracket.get(pos_i, -1)
            if cbr == -1 or cbr >= e_i:
                return None
            pos_i = cbr + 1
        return parts if pos_i == e_i else None

    def _extract_ident_list(s_idx: int, e_idx: int) -> tuple[list[str], int] | None:
        names: list[str] = []
        k = s_idx
        while k < e_idx:
            t = tokens[k]
            if t.kind != "IDENT" or t.text in _GO_KEYWORDS:
                return None
            names.append(t.text)
            k += 1
            if k < e_idx and tokens[k].text == ",":
                k += 1
                continue
            break
        return (names, k) if names else None

    def _extract_assign_lhs_idents(s_idx: int, e_idx: int) -> list[str]:
        if s_idx >= e_idx:
            return []
        slices: list[tuple[int, int]] = []
        cur = s_idx
        paren = 0
        bracket = 0
        brace = 0
        k = s_idx
        while k < e_idx:
            t = tokens[k]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                bracket = max(0, bracket - 1)
            elif t.text == "{":
                brace += 1
            elif t.text == "}":
                brace = max(0, brace - 1)
            elif paren == 0 and bracket == 0 and brace == 0 and t.text == ",":
                slices.append((cur, k))
                cur = k + 1
            k += 1
        slices.append((cur, e_idx))
        out: list[str] = []
        for ls, le in slices:
            in_s, in_e = _unwrap_paren_tokens(ls, le)
            if (
                in_e - in_s == 1
                and tokens[in_s].kind == "IDENT"
                and tokens[in_s].text not in _GO_KEYWORDS
            ):
                out.append(tokens[in_s].text)
            else:
                out.append("")
        return out

    def _check_rhs_func_literals(raw_lhs: list[str], rhs_start: int, rhs_end: int) -> None:
        if not raw_lhs or rhs_start >= rhs_end:
            return
        slices: list[tuple[int, int]] = []
        cur = rhs_start
        paren = 0
        bracket = 0
        brace = 0
        k = rhs_start
        while k < rhs_end:
            t = tokens[k]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                bracket = max(0, bracket - 1)
            elif t.text == "{":
                brace += 1
            elif t.text == "}":
                brace = max(0, brace - 1)
            elif paren == 0 and bracket == 0 and brace == 0 and t.text == ",":
                slices.append((cur, k))
                cur = k + 1
            k += 1
        slices.append((cur, rhs_end))
        if len(slices) != len(raw_lhs):
            return
        for lhs_nm, (rs, re_idx) in zip(raw_lhs, slices):
            while rs < re_idx and tokens[rs].kind == "SEMI":
                rs += 1
            while re_idx > rs and tokens[re_idx - 1].kind == "SEMI":
                re_idx -= 1
            rs, re_idx = _unwrap_paren_tokens(rs, re_idx)
            if (
                rs < re_idx
                and lhs_nm
                and lhs_nm != "_"
                and lhs_nm not in _GO_PREDECLARED_LITERALS
                and tokens[rs].text == "func"
            ):
                lit = _try_parse_func_literal(rs, re_idx)
                if lit is not None and lit[1] + 1 == re_idx:
                    lit_span = (tokens[rs].start_byte, tokens[lit[1]].end_byte)
                    func_lit_assigned_names_mut[lit_span] = lhs_nm

    def _record_and_scan_func_literal(func_idx: int, body_open: int, body_close: int) -> None:
        func_tok = tokens[func_idx]
        close_tok = tokens[body_close]
        lr = (func_tok.line, close_tok.line)
        span = (func_tok.start_byte, close_tok.end_byte)
        func_lit_bytes_mut.setdefault(lr, []).append(span)
        func_lit_spans_by_pos_mut[(func_tok.line, func_tok.col)] = span
        lit_scope = (func_tok.line, close_tok.line, func_tok.start_byte, close_tok.end_byte)
        _scan_expr_tokens(func_idx + 1, body_open, in_type_expr=True)
        _scan_range(body_open + 1, body_close, lit_scope)

    def _is_single_conversion_operand(open_p: int, close_p: int) -> bool:
        if open_p + 1 >= close_p:
            return False
        p_d = 0
        b_d = 0
        c_d = 0
        seen_tok = False
        seen_comma = False
        for idx_t in range(open_p + 1, close_p):
            tk = tokens[idx_t]
            if tk.kind == "SEMI":
                continue
            if tk.text == "(":
                p_d += 1
            elif tk.text == ")":
                p_d = max(0, p_d - 1)
            elif tk.text == "[":
                b_d += 1
            elif tk.text == "]":
                b_d = max(0, b_d - 1)
            elif tk.text == "{":
                c_d += 1
            elif tk.text == "}":
                c_d = max(0, c_d - 1)
            elif p_d == 0 and b_d == 0 and c_d == 0:
                if tk.text == "...":
                    return False
                if tk.text == ",":
                    if not seen_tok or seen_comma:
                        return False
                    seen_comma = True
                    continue
                if seen_comma:
                    return False
                seen_tok = True
        return seen_tok

    def _parse_go_type(pos: int, limit: int) -> int | None:
        if pos >= limit:
            return None
        tok = tokens[pos]
        if tok.text == "(":
            cp = match_paren.get(pos, -1)
            if cp == -1 or cp >= limit:
                return None
            inner_end = _parse_go_type(pos + 1, cp)
            if inner_end is None or inner_end != cp:
                return None
            return cp + 1
        if tok.text == "*":
            return _parse_go_type(pos + 1, limit)
        if tok.text == "[":
            cbr = match_bracket.get(pos, -1)
            if cbr == -1 or cbr >= limit:
                return None
            if cbr == pos + 2 and tokens[pos + 1].text == "...":
                return None
            return _parse_go_type(cbr + 1, limit)
        if tok.text == "map":
            if pos + 1 >= limit or tokens[pos + 1].text != "[":
                return None
            cbr = match_bracket.get(pos + 1, -1)
            if cbr == -1 or cbr >= limit:
                return None
            key_end = _parse_go_type(pos + 2, cbr)
            if key_end is None or key_end != cbr:
                return None
            return _parse_go_type(cbr + 1, limit)
        if tok.text == "chan":
            nxt = pos + 1
            if nxt < limit and tokens[nxt].text == "<-":
                nxt += 1
            return _parse_go_type(nxt, limit)
        if tok.text == "<-":
            if pos + 1 >= limit or tokens[pos + 1].text != "chan":
                return None
            return _parse_go_type(pos + 2, limit)
        if tok.text in ("struct", "interface"):
            if pos + 1 >= limit or tokens[pos + 1].text != "{":
                return None
            cb = match_brace.get(pos + 1, -1)
            if cb == -1 or cb >= limit:
                return None
            return cb + 1
        if tok.text == "func":
            if pos + 1 >= limit or tokens[pos + 1].text != "(":
                return None
            cp = match_paren.get(pos + 1, -1)
            if cp == -1 or cp >= limit:
                return None
            after_params = cp + 1
            if after_params < limit and tokens[after_params].text == "(":
                cp2 = match_paren.get(after_params, -1)
                if cp2 != -1 and cp2 < limit:
                    return cp2 + 1
                return None
            if after_params < limit and tokens[after_params].text not in (
                ",",
                "|",
                ")",
                "]",
                "}",
                "{",
                ";",
            ):
                res_end = _parse_go_type(after_params, limit)
                if res_end is not None:
                    return res_end
            return after_params
        if tok.kind == "IDENT" and tok.text not in _GO_KEYWORDS:
            cur = pos + 1
            if (
                cur + 1 < limit
                and tokens[cur].text == "."
                and tokens[cur + 1].kind == "IDENT"
                and tokens[cur + 1].text not in _GO_KEYWORDS
            ):
                cur += 2
            if cur < limit and tokens[cur].text == "[":
                cbr = match_bracket.get(cur, -1)
                if cbr == -1 or cbr >= limit:
                    return None
                if not _parse_type_arg_list(cur + 1, cbr):
                    return None
                cur = cbr + 1
            return cur
        return None

    def _parse_type_arg_list(start: int, end: int) -> bool:
        pos = start
        while pos < end and tokens[pos].kind == "SEMI":
            pos += 1
        while end > pos and tokens[end - 1].kind == "SEMI":
            end -= 1
        if pos >= end:
            return False

        elem_count = 0
        while pos < end:
            while pos < end and tokens[pos].kind == "SEMI":
                pos += 1
            if pos >= end:
                break
            term_count = 0
            has_tilde = False
            has_type_only = False
            while True:
                if pos >= end:
                    return False
                if tokens[pos].text == "~":
                    has_tilde = True
                    pos += 1
                    if pos >= end:
                        return False
                if tokens[pos].text in (
                    "[",
                    "struct",
                    "interface",
                    "map",
                    "func",
                    "chan",
                    "<-",
                ):
                    has_type_only = True
                nxt = _parse_go_type(pos, end)
                if nxt is None:
                    return False
                term_count += 1
                pos = nxt
                if pos < end and tokens[pos].text == "|":
                    pos += 1
                    continue
                break
            elem_count += 1
            if pos < end:
                if tokens[pos].text != ",":
                    return False
                pos += 1
                while pos < end and tokens[pos].kind == "SEMI":
                    pos += 1
                if pos >= end:
                    return True
            else:
                if (
                    elem_count == 1
                    and term_count > 1
                    and not has_tilde
                    and not has_type_only
                ):
                    return False
        return elem_count > 0

    def _is_generic_type_args(br_open: int, br_close: int) -> bool:
        if br_open + 1 >= br_close:
            return False
        if tokens[br_open].text != "[" or tokens[br_close].text != "]":
            return False
        return _parse_type_arg_list(br_open + 1, br_close)

    def _is_paren_type_conversion(
        open_p: int, close_p: int, arg_open_p: int, arg_close_p: int
    ) -> bool:
        in_s, in_e = _unwrap_paren_tokens(open_p, close_p + 1)
        t_idx = in_s
        while t_idx < in_e:
            if tokens[t_idx].text == "*":
                t_idx += 1
                continue
            if tokens[t_idx].text == "(" and match_paren.get(t_idx) == in_e - 1:
                t_idx, in_e = _unwrap_paren_tokens(t_idx, in_e)
                continue
            break
        if t_idx >= in_e:
            return False
        first = tokens[t_idx]
        if first.text == "func":
            if _try_parse_func_literal(t_idx, in_e) is not None:
                return False
            return (
                _parse_go_type(t_idx, in_e) == in_e
                and _is_single_conversion_operand(arg_open_p, arg_close_p)
            )
        if (
            first.text in ("[", "map", "chan", "struct", "interface")
            or (first.text == "<-" and t_idx + 1 < in_e and tokens[t_idx + 1].text == "chan")
        ):
            return (
                _parse_go_type(t_idx, in_e) == in_e
                and _is_single_conversion_operand(arg_open_p, arg_close_p)
            )
        parts = _match_ident_chain(t_idx, in_e)
        if parts is not None and len(parts) <= 2 and tokens[in_e - 1].text == "]":
            br_open = t_idx + 2 * len(parts) - 1
            if match_bracket.get(br_open) == in_e - 1 and _is_generic_type_args(br_open, in_e - 1):
                return _is_single_conversion_operand(arg_open_p, arg_close_p)
        return False

    def _scan_expr_tokens(
        e_start: int,
        e_end: int,
        *,
        value_snippet: str | None = None,
        in_composite_lit: bool = False,
        in_type_expr: bool = False,
        go_prefix_tok: _GoLexToken | None = None,
    ) -> bool:
        eff_start = e_start
        while eff_start < e_end and tokens[eff_start].kind == "SEMI":
            eff_start += 1
        eff_end = e_end
        while eff_end > eff_start and tokens[eff_end - 1].kind == "SEMI":
            eff_end -= 1

        def _is_end_of_expr(idx: int) -> bool:
            while idx < e_end and tokens[idx].kind == "SEMI":
                idx += 1
            return idx >= e_end

        def _is_outermost_go(p_start: int, end_tok_idx: int) -> bool:
            if go_prefix_tok is None or p_start != eff_start:
                return False
            return _is_end_of_expr(end_tok_idx + 1)

        def _scan_postfix(p_start: int, pos: int, last_was_call: bool) -> tuple[int, bool]:
            cur = pos
            is_call = last_was_call
            while cur < e_end:
                pt = tokens[cur]
                if pt.text == "." and cur + 1 < e_end:
                    nxt_pt = tokens[cur + 1]
                    if nxt_pt.text == "(":
                        cp = match_paren.get(cur + 1, -1)
                        if cp != -1 and cp < e_end:
                            _scan_expr_tokens(cur + 2, cp, in_type_expr=True)
                            is_call = False
                            cur = cp + 1
                            continue
                    if nxt_pt.kind == "IDENT" and nxt_pt.text not in _GO_KEYWORDS:
                        sel_end = cur + 2
                        last_field = nxt_pt.text
                        while (
                            sel_end + 1 < e_end
                            and tokens[sel_end].text == "."
                            and tokens[sel_end + 1].kind == "IDENT"
                            and tokens[sel_end + 1].text not in _GO_KEYWORDS
                        ):
                            last_field = tokens[sel_end + 1].text
                            sel_end += 2
                        idx_spans: list[tuple[int, int]] = []
                        after_sel = sel_end
                        while after_sel < e_end and tokens[after_sel].text == "[":
                            cbr = match_bracket.get(after_sel, -1)
                            if cbr == -1 or cbr >= e_end:
                                break
                            idx_spans.append((after_sel, cbr))
                            after_sel = cbr + 1
                        if after_sel < e_end and tokens[after_sel].text == "(":
                            cp = match_paren.get(after_sel, -1)
                            if cp != -1 and cp < e_end:
                                snip_start = (
                                    go_prefix_tok.start_pos
                                    if _is_outermost_go(p_start, cp) and go_prefix_tok is not None
                                    else tokens[p_start].start_pos
                                )
                                snippet = " ".join(
                                    text[snip_start : tokens[cp].end_pos].split()
                                )[:160]
                                _record_call_site(
                                    tokens[p_start].line,
                                    last_field,
                                    snippet,
                                    tokens[p_start].start_byte,
                                )
                                for io, ic in idx_spans:
                                    _scan_expr_tokens(io + 1, ic)
                                args_snip = " ".join(
                                    text[tokens[after_sel].start_pos : tokens[cp].end_pos].split()
                                )[:160]
                                _scan_expr_tokens(after_sel + 1, cp, value_snippet=args_snip)
                                is_call = True
                                cur = cp + 1
                                continue
                        if idx_spans:
                            for io, ic in idx_spans:
                                _scan_expr_tokens(io + 1, ic)
                            is_call = False
                            cur = after_sel
                            continue
                        is_call = False
                        cur = sel_end
                        continue
                elif pt.text == "[":
                    cbr = match_bracket.get(cur, -1)
                    if cbr != -1 and cbr < e_end:
                        _scan_expr_tokens(cur + 1, cbr)
                        cur = cbr + 1
                        continue
                elif pt.text == "(":
                    cp = match_paren.get(cur, -1)
                    if cp != -1 and cp < e_end:
                        if is_call:
                            snip_start = (
                                go_prefix_tok.start_pos
                                if _is_outermost_go(p_start, cp) and go_prefix_tok is not None
                                else tokens[p_start].start_pos
                            )
                            snippet = " ".join(
                                text[snip_start : tokens[cp].end_pos].split()
                            )[:160]
                            _record_call_site(
                                tokens[p_start].line,
                                "<returned_callable>",
                                snippet,
                                tokens[p_start].start_byte,
                            )
                        args_snip = " ".join(
                            text[pt.start_pos : tokens[cp].end_pos].split()
                        )[:160]
                        _scan_expr_tokens(cur + 1, cp, value_snippet=args_snip)
                        is_call = True
                        cur = cp + 1
                        continue
                break
            return cur, is_call

        ended_as_call = False
        k = e_start
        while k < e_end:
            tok = tokens[k]
            if tok.kind == "SEMI":
                k += 1
                continue
            if not in_type_expr and tok.text == "return":
                ret_end = k + 1
                p_dep = 0
                b_dep = 0
                c_dep = 0
                while ret_end < e_end:
                    rt = tokens[ret_end]
                    if rt.text == "(":
                        p_dep += 1
                    elif rt.text == ")":
                        p_dep = max(0, p_dep - 1)
                    elif rt.text == "[":
                        b_dep += 1
                    elif rt.text == "]":
                        b_dep = max(0, b_dep - 1)
                    elif rt.text == "{":
                        c_dep += 1
                    elif rt.text == "}":
                        c_dep = max(0, c_dep - 1)
                    elif p_dep == 0 and b_dep == 0 and c_dep == 0 and rt.kind == "SEMI":
                        break
                    ret_end += 1
                if k + 1 < ret_end:
                    ret_snip = " ".join(
                        text[tokens[k + 1].start_pos : tokens[ret_end - 1].end_pos].split()
                    )[:160]
                    _scan_expr_tokens(k + 1, ret_end, value_snippet=ret_snip)
                k = ret_end
                ended_as_call = False
                continue
            if not in_type_expr and tok.text in ("go", "defer") and k + 1 < e_end:
                go_end = _find_stmt_end(k + 1, e_end)
                _scan_expr_tokens(k + 1, go_end, go_prefix_tok=tok)
                k = go_end
                ended_as_call = False
                continue
            if tok.text == "func":
                if not in_type_expr and (
                    k == e_start or tokens[k - 1].text not in ("]", "*", "chan", "<-")
                ):
                    lit = _try_parse_func_literal(k, e_end)
                    if lit is not None:
                        _record_and_scan_func_literal(k, lit[0], lit[1])
                        nxt_k, is_call = _scan_postfix(k, lit[1] + 1, False)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                type_end = _parse_go_type(k, e_end)
                if type_end is not None and type_end > k:
                    _scan_expr_tokens(k + 1, type_end, in_type_expr=True)
                    k = type_end
                    ended_as_call = False
                    continue
                j = k + 1
                if j < e_end and tokens[j].text == "(":
                    cp = match_paren.get(j, -1)
                    if cp != -1 and cp < e_end:
                        _scan_expr_tokens(j + 1, cp, in_type_expr=True)
                        j = cp + 1
                        if j < e_end and tokens[j].text == "(":
                            cp2 = match_paren.get(j, -1)
                            if cp2 != -1 and cp2 < e_end:
                                _scan_expr_tokens(j + 1, cp2, in_type_expr=True)
                                j = cp2 + 1
                k = j
                ended_as_call = False
                continue
            if tok.text in ("struct", "interface"):
                if k + 1 < e_end and tokens[k + 1].text == "{":
                    cb = match_brace.get(k + 1, -1)
                    if cb != -1 and cb < e_end:
                        _scan_expr_tokens(k + 2, cb, in_type_expr=True)
                        if not in_type_expr and cb + 1 < e_end and tokens[cb + 1].text == "{":
                            cb2 = match_brace.get(cb + 1, -1)
                            if cb2 != -1 and cb2 < e_end:
                                _scan_expr_tokens(cb + 2, cb2, in_composite_lit=True)
                                nxt_k, is_call = _scan_postfix(k, cb2 + 1, False)
                                ended_as_call = (
                                    k == eff_start and is_call and _is_end_of_expr(nxt_k)
                                )
                                k = nxt_k
                                continue
                        k = cb + 1
                        ended_as_call = False
                        continue
            if tok.text == "{":
                cb = match_brace.get(k, -1)
                if cb != -1 and cb < e_end:
                    _scan_expr_tokens(
                        k + 1,
                        cb,
                        in_composite_lit=not in_type_expr,
                        in_type_expr=in_type_expr,
                    )
                    if not in_type_expr:
                        nxt_k, is_call = _scan_postfix(k, cb + 1, False)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                    k = cb + 1
                    ended_as_call = False
                    continue
            if tok.text == "[":
                cbr = match_bracket.get(k, -1)
                if cbr != -1 and cbr < e_end:
                    if in_type_expr:
                        is_map_key = k > e_start and tokens[k - 1].text == "map"
                        _scan_expr_tokens(k + 1, cbr, in_type_expr=is_map_key)
                    else:
                        _scan_expr_tokens(k + 1, cbr)
                    k = cbr + 1
                    ended_as_call = False
                    continue
            if tok.text == "(":
                cp = match_paren.get(k, -1)
                if cp != -1 and cp < e_end:
                    if in_type_expr:
                        _scan_expr_tokens(k + 1, cp, in_type_expr=True)
                        k = cp + 1
                        ended_as_call = False
                        continue
                    is_type_assert = k > e_start and tokens[k - 1].text == "."
                    is_chained_arg_list = k > e_start and tokens[k - 1].text in (")", "]", "}")
                    after_p = cp + 1
                    if (
                        not is_type_assert
                        and not is_chained_arg_list
                        and after_p < e_end
                        and tokens[after_p].text == "("
                    ):
                        call_cp = match_paren.get(after_p, -1)
                        if call_cp != -1 and call_cp < e_end:
                            if _is_paren_type_conversion(k, cp, after_p, call_cp):
                                _scan_expr_tokens(k + 1, cp, in_type_expr=True)
                                if _is_single_conversion_operand(after_p, call_cp):
                                    conv_snip = " ".join(
                                        text[tok.start_pos : tokens[call_cp].end_pos].split()
                                    )[:160]
                                else:
                                    conv_snip = " ".join(
                                        text[
                                            tokens[after_p].start_pos : tokens[call_cp].end_pos
                                        ].split()
                                    )[:160]
                                _scan_expr_tokens(after_p + 1, call_cp, value_snippet=conv_snip)
                                nxt_k, is_call = _scan_postfix(k, call_cp + 1, False)
                                ended_as_call = (
                                    k == eff_start and is_call and _is_end_of_expr(nxt_k)
                                )
                                k = nxt_k
                                continue
                    outer_idx_spans: list[tuple[int, int]] = []
                    if not is_type_assert and not is_chained_arg_list:
                        while after_p < e_end and tokens[after_p].text == "[":
                            cbr = match_bracket.get(after_p, -1)
                            if cbr == -1 or cbr >= e_end:
                                break
                            outer_idx_spans.append((after_p, cbr))
                            after_p = cbr + 1
                    if (
                        not is_type_assert
                        and not is_chained_arg_list
                        and after_p < e_end
                        and tokens[after_p].text == "("
                    ):
                        call_cp = match_paren.get(after_p, -1)
                        if call_cp != -1 and call_cp < e_end:
                            in_s, in_e, inner_idx_spans = _unwrap_paren_and_index(k, cp + 1)
                            parts = _match_ident_chain(in_s, in_e)
                            if parts is not None:
                                snip_start = (
                                    go_prefix_tok.start_pos
                                    if _is_outermost_go(k, call_cp) and go_prefix_tok is not None
                                    else tok.start_pos
                                )
                                snippet = " ".join(
                                    text[snip_start : tokens[call_cp].end_pos].split()
                                )[:160]
                                _record_call_site(
                                    tok.line, ".".join(parts), snippet, tok.start_byte
                                )
                                if inner_idx_spans:
                                    is_gen_inner = (
                                        len(inner_idx_spans) == 1
                                        and not outer_idx_spans
                                        and _is_generic_type_args(
                                            inner_idx_spans[0][0], inner_idx_spans[0][1]
                                        )
                                    )
                                    for bo, bc in inner_idx_spans:
                                        _scan_expr_tokens(
                                            bo + 1, bc, in_type_expr=is_gen_inner
                                        )
                                if (
                                    len(parts) == 1
                                    and parts[0] != "_"
                                    and tokens[in_s - 1].text == "("
                                    and tokens[in_e].text == ")"
                                ):
                                    inner_paren_snip = " ".join(
                                        text[
                                            tokens[in_s - 1].start_pos : tokens[in_e].end_pos
                                        ].split()
                                    )[:160]
                                    _scan_expr_tokens(
                                        in_s, in_e, value_snippet=inner_paren_snip
                                    )
                                for io, ic in outer_idx_spans:
                                    _scan_expr_tokens(io + 1, ic)
                                args_snip = " ".join(
                                    text[
                                        tokens[after_p].start_pos : tokens[call_cp].end_pos
                                    ].split()
                                )[:160]
                                _scan_expr_tokens(
                                    after_p + 1, call_cp, value_snippet=args_snip
                                )
                                nxt_k, is_call = _scan_postfix(k, call_cp + 1, True)
                                ended_as_call = (
                                    k == eff_start and is_call and _is_end_of_expr(nxt_k)
                                )
                                k = nxt_k
                                continue
                            if (
                                in_e - in_s >= 3
                                and tokens[in_e - 2].text == "."
                                and tokens[in_e - 1].kind == "IDENT"
                                and tokens[in_e - 1].text not in _GO_KEYWORDS
                                and _has_no_top_level_binop(in_s, in_e)
                            ):
                                snip_start = (
                                    go_prefix_tok.start_pos
                                    if _is_outermost_go(k, call_cp) and go_prefix_tok is not None
                                    else tok.start_pos
                                )
                                snippet = " ".join(
                                    text[snip_start : tokens[call_cp].end_pos].split()
                                )[:160]
                                _record_call_site(
                                    tok.line,
                                    tokens[in_e - 1].text,
                                    snippet,
                                    tok.start_byte,
                                )
                                _scan_expr_tokens(in_s, in_e - 2)
                                for bo, bc in inner_idx_spans:
                                    _scan_expr_tokens(bo + 1, bc)
                                for io, ic in outer_idx_spans:
                                    _scan_expr_tokens(io + 1, ic)
                                args_snip = " ".join(
                                    text[
                                        tokens[after_p].start_pos : tokens[call_cp].end_pos
                                    ].split()
                                )[:160]
                                _scan_expr_tokens(
                                    after_p + 1, call_cp, value_snippet=args_snip
                                )
                                nxt_k, is_call = _scan_postfix(k, call_cp + 1, True)
                                ended_as_call = (
                                    k == eff_start and is_call and _is_end_of_expr(nxt_k)
                                )
                                k = nxt_k
                                continue
                    if is_type_assert:
                        _scan_expr_tokens(k + 1, cp, in_type_expr=True)
                        nxt_k, is_call = _scan_postfix(k, cp + 1, False)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                    if is_chained_arg_list:
                        args_snip = " ".join(
                            text[tok.start_pos : tokens[cp].end_pos].split()
                        )[:160]
                        _scan_expr_tokens(k + 1, cp, value_snippet=args_snip)
                        nxt_k, is_call = _scan_postfix(k, cp + 1, True)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                    in_s, in_e = _unwrap_paren_tokens(k, cp + 1)
                    is_bare_ident = (
                        in_e - in_s == 1
                        and tokens[in_s].kind == "IDENT"
                        and tokens[in_s].text not in _GO_KEYWORDS
                        and tokens[in_s].text not in _GO_PREDECLARED_LITERALS
                    )
                    if is_bare_ident:
                        inner_paren_snip = " ".join(
                            text[tokens[in_s - 1].start_pos : tokens[in_e].end_pos].split()
                        )[:160]
                        _scan_expr_tokens(k + 1, cp, value_snippet=inner_paren_snip)
                        inner_is_call = False
                    else:
                        inner_is_call = _scan_expr_tokens(k + 1, cp)
                    nxt_k, is_call = _scan_postfix(k, cp + 1, inner_is_call)
                    ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                    k = nxt_k
                    continue
            if tok.kind == "IDENT" and tok.text not in _GO_KEYWORDS:
                if tok.text in _GO_PREDECLARED_LITERALS and (
                    k == e_start or tokens[k - 1].text != "."
                ):
                    nxt_k, is_call = _scan_postfix(k, k + 1, False)
                    ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                    k = nxt_k
                    continue
                parts = [tok.text]
                c_end = k + 1
                while (
                    c_end + 1 < e_end
                    and tokens[c_end].text == "."
                    and tokens[c_end + 1].kind == "IDENT"
                    and tokens[c_end + 1].text not in _GO_KEYWORDS
                ):
                    parts.append(tokens[c_end + 1].text)
                    c_end += 2
                bracket_spans: list[tuple[int, int]] = []
                after_gen = c_end
                while after_gen < e_end and tokens[after_gen].text == "[":
                    cbr = match_bracket.get(after_gen, -1)
                    if cbr == -1 or cbr >= e_end:
                        break
                    bracket_spans.append((after_gen, cbr))
                    after_gen = cbr + 1
                if in_type_expr:
                    is_gen = len(bracket_spans) == 1 and _is_generic_type_args(
                        bracket_spans[0][0], bracket_spans[0][1]
                    )
                    for bo, bc in bracket_spans:
                        _scan_expr_tokens(bo + 1, bc, in_type_expr=is_gen)
                    if after_gen < e_end and tokens[after_gen].text == "(":
                        cp = match_paren.get(after_gen, -1)
                        if cp != -1 and cp < e_end:
                            _scan_expr_tokens(after_gen + 1, cp, in_type_expr=True)
                            k = cp + 1
                            ended_as_call = False
                            continue
                    k = after_gen
                    ended_as_call = False
                    continue
                if after_gen < e_end and tokens[after_gen].text == "(":
                    cp = match_paren.get(after_gen, -1)
                    if cp != -1 and cp < e_end:
                        snip_start = (
                            go_prefix_tok.start_pos
                            if _is_outermost_go(k, cp) and go_prefix_tok is not None
                            else tok.start_pos
                        )
                        snippet = " ".join(text[snip_start : tokens[cp].end_pos].split())[:160]
                        _record_call_site(tok.line, ".".join(parts), snippet, tok.start_byte)
                        is_generic_args = (
                            len(bracket_spans) == 1
                            and _is_generic_type_args(bracket_spans[0][0], bracket_spans[0][1])
                        )
                        is_generic_conv = (
                            is_generic_args
                            and len(parts) <= 2
                            and _is_single_conversion_operand(after_gen, cp)
                        )
                        for bo, bc in bracket_spans:
                            _scan_expr_tokens(bo + 1, bc, in_type_expr=is_generic_args)
                        is_make_or_new = (
                            not bracket_spans
                            and len(parts) == 1
                            and parts[0] in ("make", "new")
                            and (k == e_start or tokens[k - 1].text != ".")
                        )
                        if is_make_or_new:
                            first_comma = _find_top_level_op(after_gen + 1, cp, ",")
                            type_arg_end = first_comma if first_comma != -1 else cp
                            _scan_expr_tokens(after_gen + 1, type_arg_end, in_type_expr=True)
                            if first_comma != -1:
                                args_snip = " ".join(
                                    text[
                                        tokens[after_gen].start_pos : tokens[cp].end_pos
                                    ].split()
                                )[:160]
                                _scan_expr_tokens(first_comma + 1, cp, value_snippet=args_snip)
                        else:
                            if is_generic_conv:
                                args_snip = " ".join(
                                    text[tok.start_pos : tokens[cp].end_pos].split()
                                )[:160]
                            else:
                                args_snip = " ".join(
                                    text[
                                        tokens[after_gen].start_pos : tokens[cp].end_pos
                                    ].split()
                                )[:160]
                            _scan_expr_tokens(after_gen + 1, cp, value_snippet=args_snip)
                        nxt_k, is_call = _scan_postfix(k, cp + 1, not is_generic_conv)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                if bracket_spans:
                    is_comp = after_gen < e_end and tokens[after_gen].text == "{"
                    is_gen_comp = (
                        is_comp
                        and len(bracket_spans) == 1
                        and _is_generic_type_args(bracket_spans[0][0], bracket_spans[0][1])
                    )
                    for bo, bc in bracket_spans:
                        _scan_expr_tokens(bo + 1, bc, in_type_expr=is_gen_comp)
                    if is_comp:
                        cb = match_brace.get(after_gen, -1)
                        if cb != -1 and cb < e_end:
                            _scan_expr_tokens(after_gen + 1, cb, in_composite_lit=True)
                            nxt_k, is_call = _scan_postfix(k, cb + 1, False)
                            ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                            k = nxt_k
                            continue
                    nxt_k, is_call = _scan_postfix(k, after_gen, False)
                    ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                    k = nxt_k
                    continue
                if c_end < e_end and tokens[c_end].text == "{":
                    cb = match_brace.get(c_end, -1)
                    if cb != -1 and cb < e_end:
                        _scan_expr_tokens(c_end + 1, cb, in_composite_lit=True)
                        nxt_k, is_call = _scan_postfix(k, cb + 1, False)
                        ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                        k = nxt_k
                        continue
                if (
                    c_end + 1 < e_end
                    and tokens[c_end].text == "."
                    and tokens[c_end + 1].text == "("
                ):
                    nxt_k, is_call = _scan_postfix(k, c_end, False)
                    ended_as_call = k == eff_start and is_call and _is_end_of_expr(nxt_k)
                    k = nxt_k
                    continue
                if go_prefix_tok is not None and k == eff_start and _is_end_of_expr(c_end):
                    snippet = " ".join(
                        text[go_prefix_tok.start_pos : tokens[c_end - 1].end_pos].split()
                    )[:160]
                    _record_call_site(
                        go_prefix_tok.line, ".".join(parts), snippet, go_prefix_tok.start_byte
                    )
                    k = c_end
                    ended_as_call = False
                    continue
                if (
                    len(parts) == 1
                    and (k == e_start or tokens[k - 1].text != ".")
                    and tok.text not in ("_", "nil", "true", "false", "iota")
                    and (c_end >= e_end or tokens[c_end].text not in ("{", ":"))
                ):
                    ref_snip = tok.text if in_composite_lit else (value_snippet or "")
                    if ref_snip:
                        _record_call_site(
                            tok.line,
                            tok.text,
                            ref_snip,
                            tok.start_byte,
                            include_line_callee=False,
                        )
                k = c_end
                ended_as_call = False
                continue
            ended_as_call = False
            k += 1
        return ended_as_call

    def _find_top_level_op(s_idx: int, e_idx: int, target_op: str) -> int:
        paren = 0
        bracket = 0
        brace = 0
        k = s_idx
        while k < e_idx:
            t = tokens[k]
            if t.text == "(":
                paren += 1
            elif t.text == ")":
                paren = max(0, paren - 1)
            elif t.text == "[":
                bracket += 1
            elif t.text == "]":
                bracket = max(0, bracket - 1)
            elif t.text == "{":
                brace += 1
            elif t.text == "}":
                brace = max(0, brace - 1)
            elif paren == 0 and bracket == 0 and brace == 0 and t.text == target_op:
                return k
            k += 1
        return -1

    def _scan_simple_stmt(
        s_idx: int,
        e_idx: int,
        scope_span: tuple[int, int, int, int],
        *,
        effective_pos_override: int | None = None,
        allow_plain_assign: bool = True,
    ) -> None:
        while s_idx < e_idx and tokens[s_idx].kind == "SEMI":
            s_idx += 1
        while e_idx > s_idx and tokens[e_idx - 1].kind == "SEMI":
            e_idx -= 1
        if s_idx >= e_idx:
            return

        colon_eq = _find_top_level_op(s_idx, e_idx, ":=")
        if colon_eq != -1:
            lhs_res = _extract_ident_list(s_idx, colon_eq)
            if lhs_res is not None and lhs_res[1] == colon_eq:
                raw_lhs = lhs_res[0]
                rhs_start = colon_eq + 1
                rhs_snip = (
                    " ".join(
                        text[tokens[rhs_start].start_pos : tokens[e_idx - 1].end_pos].split()
                    )[:160]
                    if rhs_start < e_idx
                    else None
                )
                _check_rhs_func_literals(raw_lhs, rhs_start, e_idx)
                _scan_expr_tokens(rhs_start, e_idx, value_snippet=rhs_snip)
                eff_pos = (
                    effective_pos_override
                    if effective_pos_override is not None
                    else tokens[e_idx - 1].end_byte
                )
                decl_line = tokens[s_idx].line
                decl_end_line = tokens[e_idx - 1].line
                decl_start_byte = tokens[s_idx].start_byte
                for nm in raw_lhs:
                    if nm and nm != "_" and nm not in _GO_PREDECLARED_LITERALS:
                        shadows.append(
                            _GoLocalShadow(
                                name=nm,
                                decl_line=decl_line,
                                scope_start_line=scope_span[0],
                                scope_end_line=scope_span[1],
                                decl_end_line=decl_end_line,
                                decl_start_byte=decl_start_byte,
                                effective_byte=eff_pos,
                                scope_start_byte=scope_span[2],
                                scope_end_byte=scope_span[3],
                            )
                        )
                return

        if allow_plain_assign:
            eq_idx = _find_top_level_op(s_idx, e_idx, "=")
            if eq_idx != -1:
                raw_lhs = _extract_assign_lhs_idents(s_idx, eq_idx)
                rhs_start = eq_idx + 1
                rhs_snip = (
                    " ".join(
                        text[tokens[rhs_start].start_pos : tokens[e_idx - 1].end_pos].split()
                    )[:160]
                    if rhs_start < e_idx
                    else None
                )
                if any(raw_lhs):
                    _check_rhs_func_literals(raw_lhs, rhs_start, e_idx)
                if any(not nm for nm in raw_lhs):
                    _scan_expr_tokens(s_idx, eq_idx)
                _scan_expr_tokens(rhs_start, e_idx, value_snippet=rhs_snip)
                return

        _scan_expr_tokens(s_idx, e_idx)

    def _handle_decl_spec(
        decl_kw: str,
        s_idx: int,
        e_idx: int,
        scope_span: tuple[int, int, int, int],
        *,
        record_shadow: bool = True,
    ) -> None:
        while s_idx < e_idx and tokens[s_idx].kind == "SEMI":
            s_idx += 1
        while e_idx > s_idx and tokens[e_idx - 1].kind == "SEMI":
            e_idx -= 1
        if s_idx >= e_idx:
            return
        lhs_res = _extract_ident_list(s_idx, e_idx)
        if lhs_res is None:
            _scan_expr_tokens(s_idx, e_idx, in_type_expr=(decl_kw == "type"))
            return
        raw_lhs, after_lhs = lhs_res
        if decl_kw in ("var", "const"):
            eq_idx = _find_top_level_op(after_lhs, e_idx, "=")
            type_end = eq_idx if eq_idx != -1 else e_idx
            if after_lhs < type_end:
                _scan_expr_tokens(after_lhs, type_end, in_type_expr=True)
            if eq_idx != -1:
                rhs_start = eq_idx + 1
                rhs_snip = (
                    " ".join(
                        text[tokens[rhs_start].start_pos : tokens[e_idx - 1].end_pos].split()
                    )[:160]
                    if rhs_start < e_idx
                    else None
                )
                if decl_kw == "var" and record_shadow:
                    _check_rhs_func_literals(raw_lhs, rhs_start, e_idx)
                _scan_expr_tokens(
                    rhs_start,
                    e_idx,
                    value_snippet=(rhs_snip if decl_kw == "var" else None),
                )
        else:
            _scan_expr_tokens(after_lhs, e_idx, in_type_expr=True)

        if record_shadow:
            decl_line = tokens[s_idx].line
            decl_end_line = tokens[e_idx - 1].line
            decl_start_byte = tokens[s_idx].start_byte
            eff_pos = tokens[e_idx - 1].end_byte
            names = raw_lhs if decl_kw in ("var", "const") else raw_lhs[:1]
            for nm in names:
                if nm and nm != "_" and nm not in _GO_PREDECLARED_LITERALS:
                    shadows.append(
                        _GoLocalShadow(
                            name=nm,
                            decl_line=decl_line,
                            scope_start_line=scope_span[0],
                            scope_end_line=scope_span[1],
                            decl_end_line=decl_end_line,
                            decl_start_byte=decl_start_byte,
                            effective_byte=eff_pos,
                            scope_start_byte=scope_span[2],
                            scope_end_byte=scope_span[3],
                        )
                    )

    def _scan_if_stmt(if_idx: int, limit_idx: int) -> int:
        body_open = _find_header_body_open(if_idx + 1, limit_idx, "if")
        if body_open == -1:
            stmt_end = _find_stmt_end(if_idx, limit_idx)
            _scan_expr_tokens(if_idx + 1, stmt_end)
            return stmt_end + 1
        body_close = match_brace[body_open]
        chain_close = _find_if_chain_end(body_close, limit_idx)
        if_scope = (
            tokens[if_idx].line,
            tokens[chain_close].line,
            tokens[if_idx].start_byte,
            tokens[chain_close].end_byte,
        )
        semi_idx = _find_top_level_op(if_idx + 1, body_open, ";")
        if semi_idx != -1:
            _scan_simple_stmt(
                if_idx + 1,
                semi_idx,
                if_scope,
                effective_pos_override=tokens[semi_idx].end_byte,
                allow_plain_assign=False,
            )
            _scan_expr_tokens(semi_idx + 1, body_open)
        else:
            _scan_expr_tokens(if_idx + 1, body_open)

        body_scope = (
            tokens[body_open].line,
            tokens[body_close].line,
            tokens[body_open].start_byte,
            tokens[body_close].end_byte,
        )
        _scan_range(body_open + 1, body_close, body_scope)

        cur_close = body_close
        while cur_close < chain_close and cur_close + 1 < limit_idx:
            if tokens[cur_close + 1].text != "else":
                break
            else_idx = cur_close + 1
            if else_idx + 1 < limit_idx and tokens[else_idx + 1].text == "{":
                eb_open = else_idx + 1
                eb_close = match_brace.get(eb_open, -1)
                if eb_close == -1 or eb_close > chain_close:
                    break
                else_scope = (
                    tokens[eb_open].line,
                    tokens[eb_close].line,
                    tokens[eb_open].start_byte,
                    tokens[eb_close].end_byte,
                )
                _scan_range(eb_open + 1, eb_close, else_scope)
                cur_close = eb_close
            elif else_idx + 1 < limit_idx and tokens[else_idx + 1].text == "if":
                cur_close = _scan_if_stmt(else_idx + 1, chain_close + 1) - 1
            else:
                break
        return chain_close + 1

    def _scan_range(
        start_idx: int,
        end_idx: int,
        scope_span: tuple[int, int, int, int],
    ) -> None:
        i = start_idx
        while i < end_idx:
            tok = tokens[i]
            if tok.kind == "SEMI":
                i += 1
                continue

            if tok.text == "{":
                cb = match_brace.get(i, -1)
                if cb != -1 and cb < end_idx:
                    inner_scope = (tok.line, tokens[cb].line, tok.start_byte, tokens[cb].end_byte)
                    _scan_range(i + 1, cb, inner_scope)
                    i = cb + 1
                    continue

            if tok.text == "if":
                i = _scan_if_stmt(i, end_idx)
                continue

            if tok.text == "for":
                body_open = _find_header_body_open(i + 1, end_idx)
                if body_open == -1:
                    stmt_end = _find_stmt_end(i, end_idx)
                    _scan_expr_tokens(i + 1, stmt_end)
                    i = stmt_end + 1
                    continue
                body_close = match_brace[body_open]
                for_scope = (
                    tok.line,
                    tokens[body_close].line,
                    tok.start_byte,
                    tokens[body_close].end_byte,
                )
                range_idx = _find_top_level_op(i + 1, body_open, "range")
                if range_idx != -1:
                    colon_eq = _find_top_level_op(i + 1, range_idx, ":=")
                    _scan_expr_tokens(range_idx + 1, body_open)
                    if colon_eq != -1:
                        lhs_res = _extract_ident_list(i + 1, colon_eq)
                        if lhs_res is not None and lhs_res[1] == colon_eq:
                            for nm in lhs_res[0]:
                                if nm and nm != "_" and nm not in _GO_PREDECLARED_LITERALS:
                                    shadows.append(
                                        _GoLocalShadow(
                                            name=nm,
                                            decl_line=tok.line,
                                            scope_start_line=for_scope[0],
                                            scope_end_line=for_scope[1],
                                            decl_end_line=tokens[body_open].line,
                                            decl_start_byte=tok.start_byte,
                                            effective_byte=tokens[body_open].start_byte,
                                            scope_start_byte=for_scope[2],
                                            scope_end_byte=for_scope[3],
                                        )
                                    )
                else:
                    semi_idx = _find_top_level_op(i + 1, body_open, ";")
                    if semi_idx != -1:
                        _scan_simple_stmt(
                            i + 1,
                            semi_idx,
                            for_scope,
                            effective_pos_override=tokens[semi_idx].end_byte,
                            allow_plain_assign=False,
                        )
                        _scan_expr_tokens(semi_idx + 1, body_open)
                    else:
                        _scan_expr_tokens(i + 1, body_open)

                body_scope = (
                    tokens[body_open].line,
                    tokens[body_close].line,
                    tokens[body_open].start_byte,
                    tokens[body_close].end_byte,
                )
                _scan_range(body_open + 1, body_close, body_scope)
                i = body_close + 1
                continue

            if tok.text in ("switch", "select"):
                body_open = _find_header_body_open(i + 1, end_idx)
                if body_open == -1:
                    stmt_end = _find_stmt_end(i, end_idx)
                    _scan_expr_tokens(i + 1, stmt_end)
                    i = stmt_end + 1
                    continue
                body_close = match_brace[body_open]
                sw_scope = (
                    tok.line,
                    tokens[body_close].line,
                    tok.start_byte,
                    tokens[body_close].end_byte,
                )
                if tok.text == "switch":
                    semi_idx = _find_top_level_op(i + 1, body_open, ";")
                    if semi_idx != -1:
                        _scan_simple_stmt(
                            i + 1,
                            semi_idx,
                            sw_scope,
                            effective_pos_override=tokens[semi_idx].end_byte,
                            allow_plain_assign=False,
                        )
                        _scan_simple_stmt(
                            semi_idx + 1,
                            body_open,
                            sw_scope,
                            effective_pos_override=tokens[body_open].start_byte,
                            allow_plain_assign=False,
                        )
                    else:
                        _scan_simple_stmt(
                            i + 1,
                            body_open,
                            sw_scope,
                            effective_pos_override=tokens[body_open].start_byte,
                            allow_plain_assign=False,
                        )

                # Partition switch/select body into case/default clauses
                case_indices: list[int] = []
                ck = body_open + 1
                while ck < body_close:
                    ct = tokens[ck]
                    if ct.text == "{":
                        cb = match_brace.get(ck, -1)
                        if cb != -1 and cb < body_close:
                            ck = cb + 1
                            continue
                    elif ct.text in ("case", "default"):
                        case_indices.append(ck)
                    ck += 1

                for idx_c, c_idx in enumerate(case_indices):
                    c_end = (
                        case_indices[idx_c + 1] if idx_c + 1 < len(case_indices) else body_close
                    )
                    end_tok = tokens[c_end - 1] if c_end > c_idx else tokens[c_idx]
                    clause_scope = (
                        tokens[c_idx].line,
                        end_tok.line,
                        tokens[c_idx].start_byte,
                        end_tok.end_byte,
                    )
                    colon_idx = _find_top_level_op(c_idx + 1, c_end, ":")
                    if colon_idx != -1:
                        if tokens[c_idx].text == "case":
                            _scan_simple_stmt(
                                c_idx + 1,
                                colon_idx,
                                clause_scope,
                                effective_pos_override=tokens[colon_idx].end_byte,
                                allow_plain_assign=False,
                            )
                        _scan_range(colon_idx + 1, c_end, clause_scope)
                i = body_close + 1
                continue

            if tok.text in ("var", "const", "type"):
                if i + 1 < end_idx and tokens[i + 1].text == "(":
                    cp = match_paren.get(i + 1, -1)
                    if cp != -1 and cp < end_idx:
                        spec_start = i + 2
                        while spec_start < cp:
                            spec_end = _find_stmt_end(spec_start, cp)
                            _handle_decl_spec(tok.text, spec_start, spec_end, scope_span)
                            spec_start = spec_end + 1
                        i = cp + 1
                        continue
                stmt_end = _find_stmt_end(i + 1, end_idx)
                _handle_decl_spec(tok.text, i + 1, stmt_end, scope_span)
                i = stmt_end + 1
                continue

            stmt_end = _find_stmt_end(i, end_idx)
            _scan_simple_stmt(i, stmt_end, scope_span)
            i = stmt_end + 1

    # Walk top-level file tokens: enter function/method bodies and top-level var/const/type decls
    file_scope = (1, tokens[-1].line, 0, tokens[-1].end_byte)
    idx = 0
    while idx < num_tokens:
        tok = tokens[idx]
        if tok.kind == "SEMI":
            idx += 1
            continue
        if tok.text == "func":
            body = _find_func_body(idx, num_tokens)
            if body is not None:
                b_open, b_close = body
                fn_scope = (
                    tok.line,
                    tokens[b_close].line,
                    tok.start_byte,
                    tokens[b_close].end_byte,
                )
                _scan_expr_tokens(idx + 1, b_open, in_type_expr=True)
                _scan_range(b_open + 1, b_close, fn_scope)
                idx = b_close + 1
                continue
            stmt_end = _find_stmt_end(idx + 1, num_tokens)
            _scan_expr_tokens(idx + 1, stmt_end, in_type_expr=True)
            idx = stmt_end + 1
            continue
        if tok.text in ("var", "const", "type"):
            if idx + 1 < num_tokens and tokens[idx + 1].text == "(":
                cp = match_paren.get(idx + 1, -1)
                if cp != -1:
                    spec_start = idx + 2
                    while spec_start < cp:
                        spec_end = _find_stmt_end(spec_start, cp)
                        _handle_decl_spec(
                            tok.text, spec_start, spec_end, file_scope, record_shadow=False
                        )
                        spec_start = spec_end + 1
                    idx = cp + 1
                    continue
            stmt_end = _find_stmt_end(idx + 1, num_tokens)
            _handle_decl_spec(tok.text, idx + 1, stmt_end, file_scope, record_shadow=False)
            idx = stmt_end + 1
            continue
        if tok.text == "{":
            cb = match_brace.get(idx, -1)
            if cb != -1:
                idx = cb + 1
                continue
        idx += 1

    for line_num, callee_name, snippet, start_byte in pending_value_refs:
        if not any(
            s.name == callee_name
            and s.scope_start_byte <= start_byte <= s.scope_end_byte
            and start_byte >= s.effective_byte
            for s in shadows
        ):
            call_bytes_by_key_mut.setdefault((line_num, callee_name, snippet), []).append(
                start_byte
            )

    return _GoFileLexicalInfo(
        shadows=tuple(shadows),
        call_bytes_by_key={k: tuple(v) for k, v in call_bytes_by_key_mut.items()},
        call_bytes_by_line_callee={k: tuple(v) for k, v in call_bytes_by_lc_mut.items()},
        func_lit_bytes_by_line_range={k: tuple(v) for k, v in func_lit_bytes_mut.items()},
        func_lit_spans_by_pos=func_lit_spans_by_pos_mut,
        func_lit_assigned_names=func_lit_assigned_names_mut,
    )


def _collect_go_local_shadows_from_bytes(source_bytes: bytes) -> tuple[_GoLocalShadow, ...]:
    """Extract locally declared Go variables/constants/types with lexical scopes."""
    if _TREE_SITTER_AVAILABLE:
        return _collect_go_lexical_info_from_bytes(source_bytes).shadows
    return _collect_go_lexical_info_fallback(source_bytes).shadows


def _embedded_field_name(base_cls: str) -> str:
    """Return the implicit Go embedded field name for an embedded type expression."""
    stripped = _strip_go_type_modifiers(base_cls)
    if not stripped:
        return ""
    if "." in stripped:
        return stripped.rsplit(".", 1)[-1]
    return stripped


class CallResolutionStatus(str, Enum):
    """Categorization of a call resolution outcome."""

    RESOLVED_INTERNAL = "resolved_internal"
    RESOLVED_EXTERNAL = "resolved_external"
    RESOLVED_LOCAL = "resolved_local"
    RESOLVED_CLASS_METHOD = "resolved_class_method"
    AMBIGUOUS = "ambiguous"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class ResolvedCall:
    """The verified outcome of resolving a CallEdge."""

    call: CallEdge
    status: CallResolutionStatus
    target_symbol: SymbolDefinition | None = None
    target_fqn: str | None = None
    target_file: Path | None = None
    resolution_path: str = ""
    candidate_symbols: tuple[SymbolDefinition, ...] = ()


class CallResolver:
    """Connects CallEdge records to concrete SymbolDefinition declarations."""

    def __init__(
        self,
        module_resolver: ModuleResolver,
        known_symbols: Sequence[SymbolDefinition] | Mapping[str, SymbolDefinition] | None = None,
        file_dependencies: Mapping[Path, Sequence[DependencyEdge]] | None = None,
    ) -> None:
        self.module_resolver = module_resolver

        if isinstance(known_symbols, Mapping):
            self._symbols_by_fqn: dict[str, SymbolDefinition] = dict(known_symbols)
        elif known_symbols:
            self._symbols_by_fqn = {s.fully_qualified_name: s for s in known_symbols}
        else:
            self._symbols_by_fqn = {}

        self._symbols_by_file: dict[Path, list[SymbolDefinition]] = {}
        self._symbols_by_name: dict[str, list[SymbolDefinition]] = {}
        for sym in self._symbols_by_fqn.values():
            self._symbols_by_file.setdefault(sym.file_path.resolve(), []).append(sym)
            self._symbols_by_name.setdefault(sym.name, []).append(sym)

        self._dependencies_by_file: dict[Path, list[DependencyEdge]] = {}
        if file_dependencies:
            for fpath, deps in file_dependencies.items():
                self._dependencies_by_file[fpath.resolve()] = list(deps)

        # Cache of file-level resolved imports
        self._file_import_map: dict[Path, dict[str, ResolvedImport]] = {}
        self._go_dot_imports: dict[Path, list[ResolvedImport]] = {}
        self._go_receiver_ident_cache: dict[str, str | None] = {}
        self._go_file_package_cache: dict[Path, str | None] = {}
        self._go_local_shadows_cache: dict[Path, tuple[_GoLocalShadow, ...]] = {}
        self._go_lexical_info_cache: dict[Path, _GoFileLexicalInfo] = {}

    def _get_go_package_files_for_import(self, res_imp: ResolvedImport) -> tuple[Path, ...]:
        """Return resolved non-test .go files for an internal ResolvedImport."""
        if not res_imp.is_internal:
            return ()
        files: tuple[Path, ...] = ()
        if hasattr(self.module_resolver, "resolve_go_package_files"):
            files = self.module_resolver.resolve_go_package_files(
                res_imp.dependency.imported_symbol,
                source_file=res_imp.dependency.source_file,
            )
        if files:
            return tuple(p.resolve() for p in files if not p.name.endswith("_test.go"))
        if res_imp.target_file is not None:
            target_dir = res_imp.target_file.resolve().parent
            fallback = [
                p
                for p in self._symbols_by_file
                if p.parent == target_dir
                and p.suffix.lower() == ".go"
                and not p.name.endswith("_test.go")
            ]
            return tuple(sorted(fallback, key=lambda p: str(p)))
        return ()

    def _get_go_package_name_for_file(self, norm_file: Path) -> str | None:
        """Return the declared Go package identifier for norm_file (index or static disk read)."""
        for sym in self._symbols_by_file.get(norm_file, ()):
            if sym.kind == SymbolKind.MODULE and sym.name:
                return sym.name
        if norm_file in self._go_file_package_cache:
            return self._go_file_package_cache[norm_file]
        pkg_name = _read_go_package_name_static(norm_file)
        self._go_file_package_cache[norm_file] = pkg_name
        return pkg_name

    def _get_go_lexical_info(self, norm_file: Path) -> _GoFileLexicalInfo:
        """Return cached AST/lexical local shadows, call offsets, and func_literal spans."""
        if norm_file in self._go_lexical_info_cache:
            return self._go_lexical_info_cache[norm_file]
        info = _GoFileLexicalInfo(
            shadows=(),
            call_bytes_by_key={},
            call_bytes_by_line_callee={},
            func_lit_bytes_by_line_range={},
        )
        try:
            if norm_file.is_file() and norm_file.stat().st_size <= _MAX_GO_FILE_BYTES:
                raw = norm_file.read_bytes()
                if len(raw) <= _MAX_GO_FILE_BYTES:
                    if _TREE_SITTER_AVAILABLE:
                        info = _collect_go_lexical_info_from_bytes(raw)
                    else:
                        info = _collect_go_lexical_info_fallback(raw)
        except OSError:
            pass
        self._go_lexical_info_cache[norm_file] = info
        self._go_local_shadows_cache[norm_file] = info.shadows
        return info

    def _get_go_local_shadows(self, norm_file: Path) -> tuple[_GoLocalShadow, ...]:
        """Return cached AST/lexical local variable shadows inside callables for norm_file."""
        if norm_file in self._go_local_shadows_cache:
            return self._go_local_shadows_cache[norm_file]
        return self._get_go_lexical_info(norm_file).shadows

    def _filter_bytes_by_enclosing(
        self,
        lexical_info: _GoFileLexicalInfo,
        call_bytes: tuple[int, ...],
        enclosing_symbol: SymbolDefinition | None,
    ) -> tuple[int, ...]:
        """Filter call byte offsets to those directly within enclosing_symbol's func_literal scope."""
        if not call_bytes or enclosing_symbol is None:
            return call_bytes
        all_lits = tuple(lexical_info.func_lit_spans_by_pos.values())
        if not all_lits:
            return call_bytes
        if "func_literal" in enclosing_symbol.decorators:
            enc_span = self._resolve_func_lit_span(lexical_info, enclosing_symbol, None)
            if enc_span is None:
                return call_bytes
            child_lits = [
                ls
                for ls in all_lits
                if ls != enc_span and enc_span[0] <= ls[0] and ls[1] <= enc_span[1]
            ]
            filtered = tuple(
                b
                for b in call_bytes
                if enc_span[0] <= b <= enc_span[1]
                and not any(c[0] < b <= c[1] for c in child_lits)
            )
            return filtered if filtered else ()
        filtered = tuple(b for b in call_bytes if not any(c[0] < b <= c[1] for c in all_lits))
        return filtered if filtered else ()

    def _lookup_go_call_bytes(
        self,
        lexical_info: _GoFileLexicalInfo,
        call: CallEdge | None,
        enclosing_symbol: SymbolDefinition | None = None,
    ) -> tuple[int, ...]:
        """Find AST/lexical byte offsets for a Go CallEdge in lexical_info."""
        if call is None:
            return ()
        snippet = " ".join(call.call_snippet.split())[:160]
        callee = call.callee_name.strip()
        if snippet:
            by_key = lexical_info.call_bytes_by_key.get((call.line_number, callee, snippet))
            if by_key:
                return self._filter_bytes_by_enclosing(lexical_info, by_key, enclosing_symbol)
        by_lc = lexical_info.call_bytes_by_line_callee.get((call.line_number, callee))
        if by_lc:
            return self._filter_bytes_by_enclosing(lexical_info, by_lc, enclosing_symbol)
        return ()

    def _resolve_func_lit_span(
        self,
        lexical_info: _GoFileLexicalInfo,
        target: SymbolDefinition,
        target_shadow: _GoLocalShadow | None,
        var_name: str | None = None,
        _visited: frozenset[str] = frozenset(),
    ) -> tuple[int, int] | None:
        """Resolve the exact (start, end) byte/char span for a nested Go func_literal symbol."""
        pos_match = _GO_FUNC_LIT_POS_RE.match(target.name)
        if pos_match is not None:
            pos = (int(pos_match.group(1)), int(pos_match.group(2)))
            by_pos = lexical_info.func_lit_spans_by_pos.get(pos)
            if by_pos is not None:
                return by_pos

        lit_spans = lexical_info.func_lit_bytes_by_line_range.get(target.line_range, ())
        if not lit_spans:
            return None

        if len(lit_spans) > 1 and target.scope:
            parent_sym = self._symbols_by_fqn.get(target.scope)
            if parent_sym is not None:
                has_parent_constraint = False
                expected_parent_span: tuple[int, int] | None = None
                if "func_literal" in parent_sym.decorators:
                    if parent_sym.fully_qualified_name not in _visited:
                        expected_parent_span = self._resolve_func_lit_span(
                            lexical_info,
                            parent_sym,
                            None,
                            _visited=_visited | {target.fully_qualified_name},
                        )
                        if expected_parent_span is not None:
                            has_parent_constraint = True
                else:
                    has_parent_constraint = True

                if has_parent_constraint:
                    all_lits = tuple(lexical_info.func_lit_spans_by_pos.values())

                    def _direct_enclosing_lit(span: tuple[int, int]) -> tuple[int, int] | None:
                        enclosing = [
                            p
                            for p in all_lits
                            if p != span and p[0] < span[0] and span[1] <= p[1]
                        ]
                        return max(enclosing, key=lambda p: (p[0], -p[1])) if enclosing else None

                    scoped_spans = tuple(
                        ls for ls in lit_spans if _direct_enclosing_lit(ls) == expected_parent_span
                    )
                    if scoped_spans:
                        lit_spans = scoped_spans

        if target_shadow is not None:
            for ls in lit_spans:
                if target_shadow.decl_start_byte <= ls[0] <= target_shadow.effective_byte:
                    return ls
        lookup_name = var_name or ("" if target.name.startswith("<func_literal>@") else target.name)
        if lookup_name and len(lit_spans) > 1:
            for ls in lit_spans:
                if lexical_info.func_lit_assigned_names.get(ls) == lookup_name:
                    return ls
        return lit_spans[0]

    def _func_literal_matches_name(
        self,
        lexical_info: _GoFileLexicalInfo,
        target: SymbolDefinition,
        callee: str,
    ) -> bool:
        """Return True if a renamed <func_literal>@L.._C.. symbol is assigned to `callee`."""
        lit_span = self._resolve_func_lit_span(lexical_info, target, None, var_name=callee)
        if lit_span is not None:
            assigned = lexical_info.func_lit_assigned_names.get(lit_span)
            if assigned is not None:
                return assigned == callee
        return False

    def _find_nested_func_shadow(
        self,
        lexical_info: _GoFileLexicalInfo,
        target: SymbolDefinition,
        var_name: str | None = None,
    ) -> _GoLocalShadow | None:
        """Locate the _GoLocalShadow corresponding to a nested Go func_literal symbol."""
        lookup_name = var_name or target.name
        lit_span = self._resolve_func_lit_span(lexical_info, target, None, var_name=lookup_name)
        lit_start = lit_span[0] if lit_span is not None else -1
        candidates = [s for s in lexical_info.shadows if s.name == lookup_name]
        if not candidates:
            return None

        if lit_start >= 0:
            enclosing_by_byte = [
                s
                for s in candidates
                if s.scope_start_byte >= 0
                and s.decl_start_byte >= 0
                and s.scope_start_byte <= lit_start <= s.scope_end_byte
                and s.decl_start_byte <= lit_start
            ]
            if enclosing_by_byte:
                return max(
                    enclosing_by_byte,
                    key=lambda s: (
                        s.scope_start_byte,
                        s.decl_start_byte,
                        -s.effective_byte,
                    ),
                )

        scoped_by_line = [
            s
            for s in candidates
            if s.decl_line <= target.line_range[0]
            and s.scope_start_line <= target.line_range[0] <= s.scope_end_line
        ]
        if scoped_by_line:
            return max(
                scoped_by_line,
                key=lambda s: (
                    s.scope_start_line,
                    s.decl_line,
                    -s.decl_end_line,
                    s.decl_start_byte,
                    -s.effective_byte,
                ),
            )
        return None

    def _is_nested_func_visible_at_call(
        self,
        lexical_info: _GoFileLexicalInfo | None,
        target: SymbolDefinition,
        target_shadow: _GoLocalShadow | None,
        call: CallEdge,
        call_bytes: tuple[int, ...],
        var_name: str | None = None,
    ) -> bool:
        """Return True if a nested func_literal variable is declared and in scope at call."""
        if call.line_number < target.line_range[0]:
            return False

        if lexical_info is None:
            return True

        matched_lit = self._resolve_func_lit_span(
            lexical_info, target, target_shadow, var_name=var_name
        )

        if call_bytes:
            if (
                target_shadow is not None
                and matched_lit is not None
                and target_shadow.decl_start_byte >= 0
                and target_shadow.effective_byte >= 0
            ):
                is_init_shadow = (
                    target_shadow.decl_start_byte
                    <= matched_lit[0]
                    <= target_shadow.effective_byte
                )
            else:
                is_init_shadow = bool(
                    target_shadow is not None
                    and target_shadow.decl_line <= target.line_range[0] <= target_shadow.decl_end_line
                )
            for b in call_bytes:
                if matched_lit is not None and matched_lit[0] <= b <= matched_lit[1]:
                    if target_shadow is None or (
                        target_shadow.scope_start_byte <= b <= target_shadow.scope_end_byte
                    ):
                        return True
                    continue
                if target_shadow is not None:
                    if not (target_shadow.scope_start_byte <= b <= target_shadow.scope_end_byte):
                        continue
                    if is_init_shadow:
                        if b >= target_shadow.effective_byte:
                            return True
                    elif matched_lit is not None:
                        if b > matched_lit[1] and b >= target_shadow.effective_byte:
                            return True
                    elif b >= target_shadow.effective_byte:
                        return True
                elif matched_lit is not None:
                    if b > matched_lit[1]:
                        return True
                else:
                    return True
            return False

        if target_shadow is not None:
            return target_shadow.scope_start_line <= call.line_number <= target_shadow.scope_end_line
        return True

    def _is_go_locally_shadowed(
        self,
        ident: str,
        norm_file: Path,
        call_line: int,
        enclosing_symbol: SymbolDefinition | None,
        *,
        min_decl_line: int = 0,
        call: CallEdge | None = None,
        min_decl_start_byte: int = -1,
    ) -> bool:
        """Return True if ident is shadowed by a local non-param declaration in scope."""
        if not ident or call_line <= 0:
            return False

        lexical_info = self._get_go_lexical_info(norm_file)
        call_bytes = self._lookup_go_call_bytes(
            lexical_info, call, enclosing_symbol=enclosing_symbol
        )
        for shadow in lexical_info.shadows:
            if shadow.name != ident:
                continue
            if min_decl_start_byte >= 0 and shadow.decl_start_byte >= 0:
                if shadow.decl_start_byte <= min_decl_start_byte:
                    continue
            elif shadow.decl_line <= min_decl_line:
                continue

            if call_bytes and shadow.effective_byte >= 0:
                if any(
                    shadow.scope_start_byte <= b <= shadow.scope_end_byte
                    and b >= shadow.effective_byte
                    for b in call_bytes
                ):
                    return True
            elif (
                shadow.decl_line <= call_line
                and shadow.scope_start_line <= call_line <= shadow.scope_end_line
            ):
                return True
        return False

    def _get_go_same_package_files(self, norm_file: Path) -> list[Path]:
        """Return sibling .go files in the same Go package as norm_file."""
        caller_pkg = self._get_go_package_name_for_file(norm_file)
        is_caller_test_file = norm_file.name.endswith("_test.go")
        has_non_test_same_pkg = bool(
            is_caller_test_file
            and caller_pkg
            and any(
                not p.name.endswith("_test.go")
                and p.parent == norm_file.parent
                and p.suffix.lower() == ".go"
                and self._get_go_package_name_for_file(p) == caller_pkg
                for p in self._symbols_by_file
            )
        )
        is_external_test_pkg = bool(
            is_caller_test_file
            and caller_pkg
            and caller_pkg.endswith("_test")
            and not has_non_test_same_pkg
        )
        siblings: list[Path] = []
        for p in self._symbols_by_file:
            if p == norm_file or p.parent != norm_file.parent or p.suffix.lower() != ".go":
                continue
            other_pkg = self._get_go_package_name_for_file(p)
            if is_external_test_pkg:
                if p.name.endswith("_test.go") and other_pkg == caller_pkg:
                    siblings.append(p)
            elif p.name.endswith("_test.go"):
                if not is_caller_test_file:
                    continue
                if other_pkg is not None and caller_pkg is not None and other_pkg != caller_pkg:
                    continue
                if (
                    other_pkg is not None
                    and other_pkg.endswith("_test")
                    and other_pkg != caller_pkg
                ):
                    continue
                siblings.append(p)
            else:
                if caller_pkg is not None and other_pkg is not None and other_pkg != caller_pkg:
                    continue
                siblings.append(p)
        return sorted(siblings, key=lambda p: str(p))

    def _get_file_imports(self, file_path: Path) -> dict[str, ResolvedImport]:
        """Return a mapping of accessible imported symbol/alias names to their ResolvedImport."""
        norm_file = file_path.resolve()
        if norm_file in self._file_import_map:
            return self._file_import_map[norm_file]

        import_map: dict[str, ResolvedImport] = {}
        deps = self._dependencies_by_file.get(norm_file, [])

        if norm_file.suffix.lower() == ".go":
            dot_imports: list[ResolvedImport] = []
            for dep in deps:
                resolved = self.module_resolver.resolve_import(dep)
                if dep.import_alias == "_":
                    continue
                if dep.import_alias == ".":
                    dot_imports.append(resolved)
                    continue

                if dep.import_alias:
                    local_name = dep.import_alias
                elif resolved.is_internal:
                    pkg_files = self._get_go_package_files_for_import(resolved)
                    mod_names: set[str] = set()
                    for pkg_file in pkg_files:
                        pkg_name = self._get_go_package_name_for_file(pkg_file)
                        if pkg_name and pkg_name != "main":
                            mod_names.add(pkg_name)
                    if len(mod_names) == 1:
                        local_name = next(iter(mod_names))
                    else:
                        local_name = _derive_go_import_local_name(dep.imported_symbol)
                else:
                    local_name = _derive_go_import_local_name(dep.imported_symbol)

                if local_name:
                    import_map[local_name] = resolved

            self._go_dot_imports[norm_file] = dot_imports
            self._file_import_map[norm_file] = import_map
            return import_map

        for dep in deps:
            resolved = self.module_resolver.resolve_import(dep)
            # The local name is either the alias or the terminal name
            local_name = dep.import_alias or dep.imported_symbol.split(".")[-1]
            import_map[local_name] = resolved

        self._file_import_map[norm_file] = import_map
        return import_map

    def _get_go_method_receiver_ident(self, method_sym: SymbolDefinition) -> str | None:
        """Read the receiver identifier name for a Go SymbolKind.METHOD from its header line."""
        if method_sym.kind != SymbolKind.METHOD:
            return None
        cache_key = method_sym.fully_qualified_name
        if cache_key in self._go_receiver_ident_cache:
            return self._go_receiver_ident_cache[cache_key]

        ident: str | None = None
        fpath = method_sym.file_path
        try:
            if fpath.is_file() and fpath.stat().st_size <= _MAX_GO_FILE_BYTES:
                raw = fpath.read_bytes()
                if len(raw) <= _MAX_GO_FILE_BYTES:
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        text = raw.decode("latin-1", errors="replace")
                    lines = text.splitlines()
                    start_idx = max(0, method_sym.line_range[0] - 1)
                    end_idx = min(len(lines), start_idx + 6)
                    header = " ".join(lines[start_idx:end_idx])
                    match = _GO_METHOD_RECEIVER_RE.match(header)
                    if match:
                        ident = match.group(1)
        except OSError:
            ident = None

        self._go_receiver_ident_cache[cache_key] = ident
        return ident

    def _is_go_callable_var(self, sym: SymbolDefinition) -> bool:
        """Return True if a SymbolKind.VARIABLE has a static Go func type annotation."""
        if sym.kind != SymbolKind.VARIABLE or sym.is_nested:
            return False
        ret = (sym.return_annotation or "").strip()
        return ret.startswith("func(") or ret.startswith("func (")

    def _resolve_go_local_binding_type(
        self,
        ident: str,
        enclosing_symbol: SymbolDefinition | None,
    ) -> tuple[bool, str | None, Path | None]:
        """Resolve an identifier against enclosing Go parameters and method receiver.

        Returns `(matched, type_annotation, declaring_file)`.
        """
        curr = enclosing_symbol
        visited: set[str] = set()
        while curr is not None and curr.fully_qualified_name not in visited:
            visited.add(curr.fully_qualified_name)
            for param in curr.parameters:
                if param.name == ident:
                    if param.is_args:
                        return True, None, curr.file_path.resolve()
                    return True, param.type_annotation, curr.file_path.resolve()

            if curr.kind == SymbolKind.METHOD:
                recv_type: str | None = None
                for dec in curr.decorators:
                    if dec.startswith("receiver:"):
                        recv_type = dec[len("receiver:") :]
                        break
                if recv_type:
                    recv_ident = self._get_go_method_receiver_ident(curr)
                    if recv_ident == ident:
                        return True, recv_type, curr.file_path.resolve()

            if "func_literal" in curr.decorators and curr.scope:
                curr = self._symbols_by_fqn.get(curr.scope)
            else:
                break

        return False, None, None

    def _lookup_go_type_in_context(
        self,
        type_expr: str,
        context_file: Path,
    ) -> tuple[str, SymbolDefinition | tuple[str, str] | tuple[SymbolDefinition, ...] | None]:
        """Look up a Go type expression within context_file's package or imports.

        Returns:
          ("internal", SymbolDefinition)
          ("external", (import_path, type_name))
          ("ambiguous", tuple[SymbolDefinition, ...])
          ("unresolvable", None)
        """
        base = _strip_go_type_modifiers(type_expr)
        if not base:
            return "unresolvable", None

        norm_ctx = context_file.resolve()
        if "." in base:
            pkg_ident, type_name = base.split(".", 1)
            if not pkg_ident or not type_name or "." in type_name:
                return "unresolvable", None
            file_imports = self._get_file_imports(norm_ctx)
            res_imp = file_imports.get(pkg_ident)
            if res_imp is None:
                return "unresolvable", None
            if not res_imp.is_internal:
                return "external", (res_imp.dependency.imported_symbol, type_name)
            if not _is_go_exported(type_name):
                return "unresolvable", None
            matches: list[SymbolDefinition] = []
            for pkg_file in self._get_go_package_files_for_import(res_imp):
                for sym in self._symbols_by_file.get(pkg_file, ()):
                    if (
                        not sym.is_nested
                        and sym.kind in (SymbolKind.CLASS, SymbolKind.INTERFACE)
                        and sym.name == type_name
                    ):
                        matches.append(sym)
            if len(matches) == 1:
                return "internal", matches[0]
            if len(matches) > 1:
                return "ambiguous", tuple(matches)
            return "unresolvable", None

        pkg_files = [norm_ctx, *self._get_go_same_package_files(norm_ctx)]
        local_matches: list[SymbolDefinition] = []
        for pkg_file in pkg_files:
            for sym in self._symbols_by_file.get(pkg_file, ()):
                if (
                    not sym.is_nested
                    and sym.kind in (SymbolKind.CLASS, SymbolKind.INTERFACE)
                    and sym.name == base
                ):
                    local_matches.append(sym)
        if len(local_matches) == 1:
            return "internal", local_matches[0]
        if len(local_matches) > 1:
            return "ambiguous", tuple(local_matches)

        if _is_go_exported(base):
            self._get_file_imports(norm_ctx)
            dot_internal: list[SymbolDefinition] = []
            dot_external: list[str] = []
            for dot_imp in self._go_dot_imports.get(norm_ctx, ()):
                if dot_imp.is_internal:
                    for pkg_file in self._get_go_package_files_for_import(dot_imp):
                        for sym in self._symbols_by_file.get(pkg_file, ()):
                            if (
                                not sym.is_nested
                                and sym.kind in (SymbolKind.CLASS, SymbolKind.INTERFACE)
                                and sym.name == base
                            ):
                                dot_internal.append(sym)
                else:
                    dot_external.append(dot_imp.dependency.imported_symbol)
            if len(dot_internal) == 1 and not dot_external:
                return "internal", dot_internal[0]
            if len(dot_internal) > 1 or (dot_internal and dot_external):
                return "ambiguous", tuple(dot_internal)
            if not dot_internal and len(dot_external) == 1:
                return "external", (dot_external[0], base)
            if not dot_internal and len(dot_external) > 1:
                return "ambiguous", ()

        return "unresolvable", None

    def _follow_go_type_alias(
        self,
        sym: SymbolDefinition,
        visited_fqns: set[str],
    ) -> tuple[str, SymbolDefinition | tuple[str, str]] | None:
        """Follow a chain of Go `type_alias` declarations with cycle protection.

        Returns:
          ("internal", SymbolDefinition)
          ("external", (import_path, type_name))
          None if unresolvable, ambiguous, or cyclic.
        """
        curr = sym
        while curr.kind == SymbolKind.CLASS and "type_alias" in curr.decorators:
            if not curr.base_classes:
                return None
            kind, target = self._lookup_go_type_in_context(
                curr.base_classes[0], curr.file_path.resolve()
            )
            if (
                kind == "external"
                and isinstance(target, tuple)
                and len(target) == 2
                and isinstance(target[0], str)
                and isinstance(target[1], str)
            ):
                return "external", (target[0], target[1])
            if kind != "internal" or not isinstance(target, SymbolDefinition):
                return None
            if target.fully_qualified_name in visited_fqns:
                return None
            visited_fqns.add(target.fully_qualified_name)
            curr = target
        return "internal", curr

    def _resolve_go_method_on_type(
        self,
        call: CallEdge,
        type_str: str | None,
        tail_parts: list[str],
        caller_file: Path,
        decl_file: Path,
    ) -> ResolvedCall:
        """Resolve a Go method call chain on a statically known receiver type."""
        if not type_str or not tail_parts:
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path="Receiver type is not statically known",
            )

        kind, target = self._lookup_go_type_in_context(type_str, decl_file)
        if kind == "external" and isinstance(target, tuple) and len(target) == 2:
            ext_pkg, ext_type = target
            if len(tail_parts) == 1 and _is_go_exported(tail_parts[0]):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_fqn=f"{ext_pkg}.{ext_type}.{tail_parts[0]}",
                    resolution_path=f"External Go receiver type {ext_pkg}.{ext_type}",
                )
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Cannot statically resolve chained/unexported call on external type {ext_pkg}.{ext_type}",
            )
        if kind == "ambiguous":
            cands = target if isinstance(target, tuple) else ()
            typed_cands = tuple(c for c in cands if isinstance(c, SymbolDefinition))
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.AMBIGUOUS,
                candidate_symbols=typed_cands,
                resolution_path=f"Ambiguous Go receiver type '{type_str}'",
            )
        if kind != "internal" or not isinstance(target, SymbolDefinition):
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Receiver type '{type_str}' could not be resolved",
            )

        caller_pkg_files = {caller_file, *self._get_go_same_package_files(caller_file)}
        curr_sym = target
        alias_visited: set[str] = {curr_sym.fully_qualified_name}
        alias_outcome = self._follow_go_type_alias(curr_sym, alias_visited)
        if alias_outcome is None:
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Unresolvable Go type alias '{curr_sym.name}'",
            )
        alias_kind, alias_target = alias_outcome
        if alias_kind == "external" and isinstance(alias_target, tuple):
            ext_pkg, ext_type = alias_target
            if len(tail_parts) == 1 and _is_go_exported(tail_parts[0]):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_fqn=f"{ext_pkg}.{ext_type}.{tail_parts[0]}",
                    resolution_path=f"External Go type alias target {ext_pkg}.{ext_type}",
                )
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Cannot statically resolve chained/unexported call on external type {ext_pkg}.{ext_type}",
            )
        if not isinstance(alias_target, SymbolDefinition):
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Unresolvable Go type alias '{curr_sym.name}'",
            )
        curr_sym = alias_target

        # Traverse explicit intermediate embedded field selections (e.g. s.Embedded.Method())
        for seg in tail_parts[:-1]:
            if curr_sym.kind == SymbolKind.CLASS and "type_def" in curr_sym.decorators:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Defined Go type '{curr_sym.name}' has no embedded field '{seg}'",
                )
            matched_base: str | None = None
            for base_cls in curr_sym.base_classes:
                if "|" in base_cls or "~" in base_cls:
                    continue
                if _embedded_field_name(base_cls) == seg:
                    matched_base = base_cls
                    break
            if matched_base is None:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Field '{seg}' on '{curr_sym.name}' is not an embedded type",
                )
            next_kind, next_target = self._lookup_go_type_in_context(
                matched_base, curr_sym.file_path.resolve()
            )
            if next_kind == "external" and isinstance(next_target, tuple) and len(next_target) == 2:
                ext_pkg, ext_type = next_target
                if (
                    seg == tail_parts[-2]
                    and len(tail_parts) == 2
                    and _is_go_exported(tail_parts[-1])
                ):
                    if curr_sym.file_path.resolve() in caller_pkg_files or _is_go_exported(seg):
                        return ResolvedCall(
                            call=call,
                            status=CallResolutionStatus.RESOLVED_EXTERNAL,
                            target_fqn=f"{ext_pkg}.{ext_type}.{tail_parts[-1]}",
                            resolution_path=f"Embedded external Go type {ext_pkg}.{ext_type}",
                        )
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Cannot statically resolve through external embedded type {ext_pkg}.{ext_type}",
                )
            if next_kind != "internal" or not isinstance(next_target, SymbolDefinition):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Embedded type '{seg}' could not be resolved",
                )
            if next_target.file_path.resolve() not in caller_pkg_files and not _is_go_exported(seg):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Embedded field '{seg}' is unexported",
                )
            sub_visited: set[str] = {next_target.fully_qualified_name}
            next_outcome = self._follow_go_type_alias(next_target, sub_visited)
            if next_outcome is None:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Unresolvable Go type alias '{next_target.name}'",
                )
            next_res_kind, next_res_target = next_outcome
            if next_res_kind == "external" and isinstance(next_res_target, tuple):
                ext_pkg, ext_type = next_res_target
                if (
                    seg == tail_parts[-2]
                    and len(tail_parts) == 2
                    and _is_go_exported(tail_parts[-1])
                ):
                    if curr_sym.file_path.resolve() in caller_pkg_files or _is_go_exported(seg):
                        return ResolvedCall(
                            call=call,
                            status=CallResolutionStatus.RESOLVED_EXTERNAL,
                            target_fqn=f"{ext_pkg}.{ext_type}.{tail_parts[-1]}",
                            resolution_path=f"Embedded external Go type alias {ext_pkg}.{ext_type}",
                        )
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Cannot statically resolve through external embedded type {ext_pkg}.{ext_type}",
                )
            if not isinstance(next_res_target, SymbolDefinition):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Unresolvable Go type alias '{next_target.name}'",
                )
            curr_sym = next_res_target

        method_name = tail_parts[-1]
        visited_fqns: set[str] = set()
        current_level_fqns: set[str] = {curr_sym.fully_qualified_name}
        visited_externals: set[tuple[str, str]] = set()
        current_level_externals: set[tuple[str, str]] = set()
        queue: deque[tuple[str, SymbolDefinition | tuple[str, str]]] = deque(
            [("internal", curr_sym)]
        )

        depth = 0
        while queue:
            level_size = len(queue)
            level_internal_matches: list[SymbolDefinition] = []
            level_external_embeds: list[tuple[str, str]] = []
            next_embeds: list[tuple[str, Path]] = []
            level_alias_fqns: set[str] = set()

            for _ in range(level_size):
                item_kind, item_val = queue.popleft()
                if item_kind == "external" and isinstance(item_val, tuple):
                    if _is_go_exported(method_name):
                        level_external_embeds.append(item_val)
                    continue
                if item_kind != "internal" or not isinstance(item_val, SymbolDefinition):
                    continue

                item_alias_visited = set(visited_fqns)
                item_alias_visited.add(item_val.fully_qualified_name)
                item_alias_outcome = self._follow_go_type_alias(item_val, item_alias_visited)
                if item_alias_outcome is None:
                    continue
                level_alias_fqns.update(item_alias_visited - visited_fqns)
                item_res_kind, item_res_target = item_alias_outcome
                if item_res_kind == "external" and isinstance(item_res_target, tuple):
                    if _is_go_exported(method_name):
                        level_external_embeds.append(item_res_target)
                    continue
                if not isinstance(item_res_target, SymbolDefinition):
                    continue
                sym = item_res_target
                sym_file = sym.file_path.resolve()

                seen_in_item: set[str] = set()
                sym_pkg_files = [sym_file, *self._get_go_same_package_files(sym_file)]
                for pkg_file in sym_pkg_files:
                    for cand in self._symbols_by_file.get(pkg_file, ()):
                        if (
                            cand.kind == SymbolKind.METHOD
                            and cand.scope == sym.fully_qualified_name
                            and cand.name == method_name
                        ):
                            cand_file = cand.file_path.resolve()
                            if cand_file not in caller_pkg_files and not _is_go_exported(
                                method_name
                            ):
                                continue
                            if cand.fully_qualified_name not in seen_in_item:
                                seen_in_item.add(cand.fully_qualified_name)
                                level_internal_matches.append(cand)

                # Defined types (`type MyInt int`) do NOT inherit methods from underlying types
                if sym.kind == SymbolKind.CLASS and "type_def" in sym.decorators:
                    continue

                for base_cls in sym.base_classes:
                    if "|" in base_cls or "~" in base_cls:
                        continue
                    next_embeds.append((base_cls, sym_file))

            if len(level_internal_matches) == 1:
                m = level_internal_matches[0]
                m_file = m.file_path.resolve()
                status = (
                    CallResolutionStatus.RESOLVED_CLASS_METHOD
                    if m_file == caller_file
                    else CallResolutionStatus.RESOLVED_INTERNAL
                )
                return ResolvedCall(
                    call=call,
                    status=status,
                    target_symbol=m,
                    target_fqn=m.fully_qualified_name,
                    target_file=m_file,
                    resolution_path=(
                        f"Go receiver method on {curr_sym.fully_qualified_name}"
                        if depth == 0
                        else f"Promoted Go method from embedded type {m.scope}"
                    ),
                )

            if len(level_internal_matches) > 1:
                unique_cands: list[SymbolDefinition] = []
                seen_cand_fqns: set[str] = set()
                for cand_sym in level_internal_matches:
                    if cand_sym.fully_qualified_name not in seen_cand_fqns:
                        seen_cand_fqns.add(cand_sym.fully_qualified_name)
                        unique_cands.append(cand_sym)
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.AMBIGUOUS,
                    candidate_symbols=tuple(unique_cands),
                    resolution_path=f"Ambiguous promoted Go method '{method_name}' at depth {depth}",
                )

            if len(level_external_embeds) == 1:
                ext_pkg, ext_type = level_external_embeds[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_fqn=f"{ext_pkg}.{ext_type}.{method_name}",
                    resolution_path=f"Promoted method from embedded external Go type {ext_pkg}.{ext_type}",
                )

            if len(level_external_embeds) > 1:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.AMBIGUOUS,
                    resolution_path=(
                        f"Ambiguous promoted method '{method_name}' across "
                        f"{len(level_external_embeds)} external embeds"
                    ),
                )

            visited_fqns.update(current_level_fqns)
            visited_fqns.update(level_alias_fqns)
            visited_externals.update(current_level_externals)
            next_internal_counts: dict[str, int] = {}
            next_external_counts: dict[tuple[str, str], int] = {}
            for base_cls, ctx_file in next_embeds:
                b_kind, b_target = self._lookup_go_type_in_context(base_cls, ctx_file)
                if b_kind == "internal" and isinstance(b_target, SymbolDefinition):
                    b_fqn = b_target.fully_qualified_name
                    if b_fqn not in visited_fqns:
                        cnt = next_internal_counts.get(b_fqn, 0)
                        if cnt < 2:
                            next_internal_counts[b_fqn] = cnt + 1
                            queue.append(("internal", b_target))
                elif (
                    b_kind == "external"
                    and isinstance(b_target, tuple)
                    and len(b_target) == 2
                    and isinstance(b_target[0], str)
                    and isinstance(b_target[1], str)
                ):
                    ext_pair: tuple[str, str] = (b_target[0], b_target[1])
                    if ext_pair not in visited_externals:
                        ecnt = next_external_counts.get(ext_pair, 0)
                        if ecnt < 2:
                            next_external_counts[ext_pair] = ecnt + 1
                            queue.append(("external", ext_pair))

            current_level_fqns = set(next_internal_counts.keys())
            current_level_externals = set(next_external_counts.keys())
            depth += 1

        return ResolvedCall(
            call=call,
            status=CallResolutionStatus.UNRESOLVED,
            resolution_path=f"Method '{method_name}' not found on Go type '{curr_sym.name}'",
        )

    def _resolve_go_call(
        self,
        call: CallEdge,
        norm_file: Path,
        enclosing_symbol: SymbolDefinition | None,
    ) -> ResolvedCall:
        """Resolve a Go CallEdge using Go package, import, receiver, and builtin rules."""
        callee = call.callee_name.strip()
        file_symbols = self._symbols_by_file.get(norm_file, [])

        # 0. Guard sentinels and anonymous/deferred func_literals
        if not callee or callee == "<returned_callable>":
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path="Returned callable expression cannot be resolved statically",
            )

        if callee.startswith("<func_literal>@"):
            lit_matches = [
                s
                for s in file_symbols
                if s.kind == SymbolKind.FUNCTION and s.name == callee
            ]
            if lit_matches:
                preferred = [s for s in lit_matches if s.scope == call.caller_fqn]
                target = preferred[0] if preferred else lit_matches[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_LOCAL,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=norm_file,
                    resolution_path="Anonymous/deferred Go function literal",
                )
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Unresolved Go function literal {callee}",
            )

        # 1. Unqualified callee (no '.')
        if "." not in callee:
            # A. Chained non-identifier receiver guard: e.g. `getSvc().Run()` or `arr[0].Run()`
            if _is_go_chained_receiver_call_snippet(call.call_snippet, callee):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path="Chained call expression receiver type is not statically known",
                )

            # B. Enclosing func_literal scopes: parameter shadowing & assigned func_literal lookup
            lexical_info = self._get_go_lexical_info(norm_file)
            call_bytes = self._lookup_go_call_bytes(
                lexical_info, call, enclosing_symbol=enclosing_symbol
            )
            curr = enclosing_symbol
            visited_scopes: set[str] = set()
            while curr is not None and curr.fully_qualified_name not in visited_scopes:
                visited_scopes.add(curr.fully_qualified_name)
                for param in curr.parameters:
                    if param.name == callee:
                        return ResolvedCall(
                            call=call,
                            status=CallResolutionStatus.UNRESOLVED,
                            resolution_path=f"Callee '{callee}' is a function parameter (dynamic dispatch)",
                        )
                if curr.kind == SymbolKind.METHOD:
                    if self._get_go_method_receiver_ident(curr) == callee:
                        return ResolvedCall(
                            call=call,
                            status=CallResolutionStatus.UNRESOLVED,
                            resolution_path=f"Callee '{callee}' is a receiver value (dynamic dispatch)",
                        )
                nested_matches = [
                    s
                    for s in file_symbols
                    if s.is_nested
                    and s.kind == SymbolKind.FUNCTION
                    and s.scope == curr.fully_qualified_name
                    and (
                        s.name == callee
                        or (
                            s.name.startswith("<func_literal>@")
                            and self._func_literal_matches_name(lexical_info, s, callee)
                        )
                    )
                ]
                if nested_matches:
                    visible_candidates: list[
                        tuple[
                            tuple[int, int, int],
                            SymbolDefinition,
                            _GoLocalShadow | None,
                            tuple[int, int] | None,
                        ]
                    ] = []
                    for cand in nested_matches:
                        cand_shadow = self._find_nested_func_shadow(
                            lexical_info, cand, var_name=callee
                        )
                        if not self._is_nested_func_visible_at_call(
                            lexical_info, cand, cand_shadow, call, call_bytes, var_name=callee
                        ):
                            continue
                        lit_span = self._resolve_func_lit_span(
                            lexical_info, cand, cand_shadow, var_name=callee
                        )
                        rank = (
                            lit_span[0] if lit_span is not None else -1,
                            cand_shadow.decl_start_byte if cand_shadow is not None else -1,
                            cand.line_range[0],
                        )
                        visible_candidates.append((rank, cand, cand_shadow, lit_span))

                    if visible_candidates:
                        _, target, target_shadow, target_lit_span = max(
                            visible_candidates, key=lambda item: item[0]
                        )
                        min_byte = (
                            target_shadow.decl_start_byte
                            if target_shadow is not None
                            else (target_lit_span[0] if target_lit_span is not None else -1)
                        )
                        if not self._is_go_locally_shadowed(
                            callee,
                            norm_file,
                            call.line_number,
                            enclosing_symbol,
                            min_decl_line=target.line_range[0],
                            call=call,
                            min_decl_start_byte=min_byte,
                        ):
                            return ResolvedCall(
                                call=call,
                                status=CallResolutionStatus.RESOLVED_LOCAL,
                                target_symbol=target,
                                target_fqn=target.fully_qualified_name,
                                target_file=norm_file,
                                resolution_path="Local Go function literal variable",
                            )
                        break
                if "func_literal" in curr.decorators and curr.scope:
                    curr = self._symbols_by_fqn.get(curr.scope)
                else:
                    break

            if self._is_go_locally_shadowed(
                callee, norm_file, call.line_number, enclosing_symbol, call=call
            ):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Callee '{callee}' is shadowed by a local variable",
                )

            # C. Same-file top-level function (or callable package-level var)
            same_file_funcs = [
                s
                for s in file_symbols
                if not s.is_nested and s.kind == SymbolKind.FUNCTION and s.name == callee
            ]
            if same_file_funcs:
                target = same_file_funcs[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_LOCAL,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=norm_file,
                    resolution_path="Same-file Go function definition",
                )

            same_file_callable_vars = [
                s for s in file_symbols if self._is_go_callable_var(s) and s.name == callee
            ]
            if same_file_callable_vars:
                target = same_file_callable_vars[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_LOCAL,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=norm_file,
                    resolution_path="Same-file Go callable package variable",
                )

            # D. Same-package sibling .go files
            sibling_files = self._get_go_same_package_files(norm_file)
            sib_funcs: list[SymbolDefinition] = []
            sib_vars: list[SymbolDefinition] = []
            for sib in sibling_files:
                for sym in self._symbols_by_file.get(sib, ()):
                    if sym.name != callee:
                        continue
                    if not sym.is_nested and sym.kind == SymbolKind.FUNCTION:
                        sib_funcs.append(sym)
                    elif self._is_go_callable_var(sym):
                        sib_vars.append(sym)

            if len(sib_funcs) == 1:
                target = sib_funcs[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_INTERNAL,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=target.file_path.resolve(),
                    resolution_path=f"Same-package Go function in {target.file_path.name}",
                )
            if len(sib_funcs) > 1:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.AMBIGUOUS,
                    candidate_symbols=tuple(sib_funcs),
                    resolution_path=f"Ambiguous same-package Go function '{callee}'",
                )
            if len(sib_vars) == 1:
                target = sib_vars[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_INTERNAL,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=target.file_path.resolve(),
                    resolution_path=f"Same-package Go callable variable in {target.file_path.name}",
                )
            if len(sib_vars) > 1:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.AMBIGUOUS,
                    candidate_symbols=tuple(sib_vars),
                    resolution_path=f"Ambiguous same-package Go variable '{callee}'",
                )

            # E. Dot-imported packages (exported identifiers only)
            self._get_file_imports(norm_file)
            dot_imports = self._go_dot_imports.get(norm_file, [])
            if dot_imports and _is_go_exported(callee):
                dot_internal_matches: list[tuple[ResolvedImport, SymbolDefinition]] = []
                dot_external_imports: list[ResolvedImport] = []
                for dot_imp in dot_imports:
                    if dot_imp.is_internal:
                        for pkg_file in self._get_go_package_files_for_import(dot_imp):
                            for sym in self._symbols_by_file.get(pkg_file, ()):
                                if (
                                    not sym.is_nested
                                    and sym.name == callee
                                    and _is_go_exported(sym.name)
                                    and (
                                        sym.kind == SymbolKind.FUNCTION
                                        or self._is_go_callable_var(sym)
                                    )
                                ):
                                    dot_internal_matches.append((dot_imp, sym))
                    else:
                        dot_external_imports.append(dot_imp)

                if len(dot_internal_matches) == 1 and not dot_external_imports:
                    matched_imp, target = dot_internal_matches[0]
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.RESOLVED_INTERNAL,
                        target_symbol=target,
                        target_fqn=target.fully_qualified_name,
                        target_file=target.file_path.resolve(),
                        resolution_path=f"Dot-imported internal Go package: {matched_imp.dependency.imported_symbol}",
                    )
                if len(dot_internal_matches) > 1 or (
                    dot_internal_matches and dot_external_imports
                ):
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.AMBIGUOUS,
                        candidate_symbols=tuple(m for _, m in dot_internal_matches),
                        resolution_path=f"Ambiguous dot-imported Go symbol '{callee}'",
                    )
                if not dot_internal_matches and len(dot_external_imports) == 1:
                    ext_imp = dot_external_imports[0]
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.RESOLVED_EXTERNAL,
                        target_fqn=f"{ext_imp.dependency.imported_symbol}.{callee}",
                        resolution_path=f"Dot-imported external Go package: {ext_imp.dependency.imported_symbol}",
                    )
                if not dot_internal_matches and len(dot_external_imports) > 1:
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.AMBIGUOUS,
                        resolution_path=f"Ambiguous across {len(dot_external_imports)} external dot-imports",
                    )

            # F. Go predeclared built-in functions / type conversions
            if callee in _GO_BUILTINS:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_fqn=f"builtin.{callee}",
                    resolution_path="Go built-in function",
                )

            # G. Unimported project functions remain UNRESOLVED / AMBIGUOUS
            project_candidates = [
                s
                for s in self._symbols_by_name.get(callee, ())
                if not s.is_nested and s.kind == SymbolKind.FUNCTION
            ]
            if len(project_candidates) == 1:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    candidate_symbols=(project_candidates[0],),
                    resolution_path="Go function exists in project but is not imported in caller file",
                )
            if len(project_candidates) > 1:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.AMBIGUOUS,
                    candidate_symbols=tuple(project_candidates),
                    resolution_path=f"Ambiguous unimported Go function '{callee}' across {len(project_candidates)} files",
                )
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path="Unresolved Go callee without local or imported definition",
            )

        # 2. Dotted callee (`pkg.Func`, `alias.Func`, `recv.Method`, `pkg.Var.Method`, etc.)
        parts = [p for p in callee.split(".") if p]
        if len(parts) < 2:
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Malformed Go selector call '{callee}'",
            )

        root_ident = parts[0]
        tail_parts = parts[1:]
        member_name = parts[-1]

        # A0. Local non-parameter variable shadowing (e.g. `svc := getLocal(); svc.Run()`)
        if self._is_go_locally_shadowed(
            root_ident, norm_file, call.line_number, enclosing_symbol, call=call
        ):
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=(
                    f"Receiver '{root_ident}' is shadowed by a local variable "
                    "whose type is not statically inferred"
                ),
            )

        # A. Local parameter or enclosing method receiver (shadows file imports)
        matched_local, local_type, local_decl_file = self._resolve_go_local_binding_type(
            root_ident, enclosing_symbol
        )
        if matched_local:
            return self._resolve_go_method_on_type(
                call=call,
                type_str=local_type,
                tail_parts=tail_parts,
                caller_file=norm_file,
                decl_file=local_decl_file or norm_file,
            )

        # B. File imports (`pkg.Func`, `alias.Func`, `pkg.Var.Method`)
        file_imports = self._get_file_imports(norm_file)
        if root_ident in file_imports:
            res_imp = file_imports[root_ident]
            if len(tail_parts) == 1:
                if not res_imp.is_internal:
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.RESOLVED_EXTERNAL,
                        target_fqn=f"{res_imp.dependency.imported_symbol}.{member_name}",
                        resolution_path=f"External Go package call: {res_imp.dependency.imported_symbol}",
                    )
                if not _is_go_exported(member_name):
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.UNRESOLVED,
                        resolution_path=(
                            f"Cannot call unexported Go symbol '{member_name}' "
                            f"in package '{res_imp.dependency.imported_symbol}'"
                        ),
                    )
                pkg_files = self._get_go_package_files_for_import(res_imp)
                matches: list[SymbolDefinition] = []
                var_matches: list[SymbolDefinition] = []
                for pkg_file in pkg_files:
                    for sym in self._symbols_by_file.get(pkg_file, ()):
                        if sym.name != member_name:
                            continue
                        if (
                            not sym.is_nested
                            and sym.kind == SymbolKind.FUNCTION
                            and (_is_go_exported(sym.name) or "exported" in sym.decorators)
                        ):
                            matches.append(sym)
                        elif self._is_go_callable_var(sym):
                            var_matches.append(sym)

                resolved_list = matches if matches else var_matches
                if len(resolved_list) == 1:
                    target = resolved_list[0]
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.RESOLVED_INTERNAL,
                        target_symbol=target,
                        target_fqn=target.fully_qualified_name,
                        target_file=target.file_path.resolve(),
                        resolution_path=(
                            f"Cross-package Go call: "
                            f"{res_imp.dependency.imported_symbol}.{member_name}"
                        ),
                    )
                if len(resolved_list) > 1:
                    return ResolvedCall(
                        call=call,
                        status=CallResolutionStatus.AMBIGUOUS,
                        candidate_symbols=tuple(resolved_list),
                        resolution_path=(
                            f"Ambiguous symbol '{member_name}' in Go package "
                            f"'{res_imp.dependency.imported_symbol}'"
                        ),
                    )
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=(
                        f"Exported symbol '{member_name}' not found in internal Go package "
                        f"'{res_imp.dependency.imported_symbol}'"
                    ),
                )

            # len(tail_parts) >= 2: e.g. `http.DefaultClient.Do()` or `pkg.DefaultSvc.Run()`
            if not res_imp.is_internal:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_fqn=f"{res_imp.dependency.imported_symbol}.{'.'.join(tail_parts)}",
                    resolution_path=f"External Go package member call: {res_imp.dependency.imported_symbol}",
                )
            var_ident = tail_parts[0]
            if not _is_go_exported(var_ident):
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.UNRESOLVED,
                    resolution_path=f"Unexported package variable '{var_ident}' cannot be accessed across packages",
                )
            pkg_var_matches: list[SymbolDefinition] = []
            for pkg_file in self._get_go_package_files_for_import(res_imp):
                for sym in self._symbols_by_file.get(pkg_file, ()):
                    if not sym.is_nested and sym.kind == SymbolKind.VARIABLE and sym.name == var_ident:
                        pkg_var_matches.append(sym)
            if len(pkg_var_matches) == 1 and pkg_var_matches[0].return_annotation:
                var_sym = pkg_var_matches[0]
                return self._resolve_go_method_on_type(
                    call=call,
                    type_str=var_sym.return_annotation,
                    tail_parts=tail_parts[1:],
                    caller_file=norm_file,
                    decl_file=var_sym.file_path.resolve(),
                )
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                resolution_path=f"Package variable '{var_ident}' type is not statically known",
            )

        # C. Package-level variable in same file / same package / dot-imports
        same_pkg_files = [norm_file, *self._get_go_same_package_files(norm_file)]
        local_var_matches: list[SymbolDefinition] = []
        for pkg_file in same_pkg_files:
            for sym in self._symbols_by_file.get(pkg_file, ()):
                if not sym.is_nested and sym.kind == SymbolKind.VARIABLE and sym.name == root_ident:
                    local_var_matches.append(sym)
        if len(local_var_matches) == 1 and local_var_matches[0].return_annotation:
            var_sym = local_var_matches[0]
            return self._resolve_go_method_on_type(
                call=call,
                type_str=var_sym.return_annotation,
                tail_parts=tail_parts,
                caller_file=norm_file,
                decl_file=var_sym.file_path.resolve(),
            )

        if _is_go_exported(root_ident):
            dot_vars: list[SymbolDefinition] = []
            for dot_imp in self._go_dot_imports.get(norm_file, ()):
                if dot_imp.is_internal:
                    for pkg_file in self._get_go_package_files_for_import(dot_imp):
                        for sym in self._symbols_by_file.get(pkg_file, ()):
                            if (
                                not sym.is_nested
                                and sym.kind == SymbolKind.VARIABLE
                                and sym.name == root_ident
                            ):
                                dot_vars.append(sym)
            if len(dot_vars) == 1 and dot_vars[0].return_annotation:
                var_sym = dot_vars[0]
                return self._resolve_go_method_on_type(
                    call=call,
                    type_str=var_sym.return_annotation,
                    tail_parts=tail_parts,
                    caller_file=norm_file,
                    decl_file=var_sym.file_path.resolve(),
                )

        return ResolvedCall(
            call=call,
            status=CallResolutionStatus.UNRESOLVED,
            resolution_path=f"Receiver '{root_ident}' type is not statically known",
        )

    def resolve_call(
        self,
        call: CallEdge,
        enclosing_symbol: SymbolDefinition | None = None,
    ) -> ResolvedCall:
        """Resolve a single CallEdge against known symbols and imports."""
        norm_file = call.caller_file.resolve()
        if norm_file.suffix.lower() == ".go":
            resolved_enclosing = (
                enclosing_symbol
                if enclosing_symbol is not None
                else self._symbols_by_fqn.get(call.caller_fqn)
            )
            return self._resolve_go_call(call, norm_file, resolved_enclosing)

        callee = call.callee_name.strip()

        # 1. Check for local / intra-file resolution
        file_symbols = self._symbols_by_file.get(norm_file, [])

        # A. Resolving `self.<method>` or `cls.<method>` if caller is inside a class
        if enclosing_symbol and enclosing_symbol.scope:
            # enclosing_symbol.scope is the class FQN (e.g. app.service.UserService)
            class_methods = [
                s for s in file_symbols
                if s.scope == enclosing_symbol.scope and s.name == callee
            ]
            if class_methods:
                target = class_methods[0]
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_CLASS_METHOD,
                    target_symbol=target,
                    target_fqn=target.fully_qualified_name,
                    target_file=norm_file,
                    resolution_path=f"Enclosing class method in {enclosing_symbol.scope}",
                )

        # B. Resolving intra-file function call
        local_funcs = [
            s for s in file_symbols
            if s.name == callee and s.kind in (SymbolKind.FUNCTION, SymbolKind.CLASS)
        ]
        if local_funcs:
            target = local_funcs[0]
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.RESOLVED_LOCAL,
                target_symbol=target,
                target_fqn=target.fully_qualified_name,
                target_file=norm_file,
                resolution_path="Intra-file local definition",
            )

        # 2. Check for imported function or class call
        file_imports = self._get_file_imports(norm_file)
        if callee in file_imports:
            res_imp = file_imports[callee]
            if res_imp.is_internal and res_imp.target_symbol:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_INTERNAL,
                    target_symbol=res_imp.target_symbol,
                    target_fqn=res_imp.target_symbol.fully_qualified_name,
                    target_file=res_imp.target_file,
                    resolution_path=f"Imported symbol: {res_imp.dependency.imported_symbol}",
                )
            elif not res_imp.is_internal:
                return ResolvedCall(
                    call=call,
                    status=CallResolutionStatus.RESOLVED_EXTERNAL,
                    target_symbol=None,
                    target_fqn=f"{res_imp.dependency.library_name}.{callee}",
                    target_file=None,
                    resolution_path=f"External library import: {res_imp.dependency.library_name}",
                )

        # 3. Check for standard library / built-in functions
        builtins = {
            "print", "len", "range", "int", "str", "float", "bool", "dict", "list",
            "set", "tuple", "isinstance", "issubclass", "getattr", "setattr",
            "hasattr", "enumerate", "zip", "map", "filter", "min", "max", "sum",
            "any", "all", "sorted", "reversed", "open", "super", "round",
        }
        if callee in builtins:
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.RESOLVED_EXTERNAL,
                target_symbol=None,
                target_fqn=f"builtins.{callee}",
                target_file=None,
                resolution_path="Python standard built-in function",
            )

        # 4. Check for ambiguous or unresolved calls
        candidates = self._symbols_by_name.get(callee, [])
        if len(candidates) == 1:
            # Single definition in entire project, but not imported
            cand = candidates[0]
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.UNRESOLVED,
                target_symbol=None,
                target_fqn=None,
                target_file=None,
                resolution_path="Symbol exists in project but is not imported in caller module",
                candidate_symbols=(cand,),
            )
        elif len(candidates) > 1:
            # Ambiguous: multiple matching names across files without an import
            return ResolvedCall(
                call=call,
                status=CallResolutionStatus.AMBIGUOUS,
                target_symbol=None,
                target_fqn=None,
                target_file=None,
                resolution_path=f"Ambiguous: {len(candidates)} definitions found across project",
                candidate_symbols=tuple(candidates),
            )

        # 5. Completely unresolved
        return ResolvedCall(
            call=call,
            status=CallResolutionStatus.UNRESOLVED,
            target_symbol=None,
            target_fqn=None,
            target_file=None,
            resolution_path="Unresolved callee name without project import or definition",
        )
