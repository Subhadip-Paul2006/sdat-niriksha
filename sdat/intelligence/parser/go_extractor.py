"""Deep Go AST Symbol, Call, and Dependency Extractor.

Conforms to the SymbolExtractor protocol using offline Tree-sitter Go AST parsing.
Supports:
- Package declarations and module-prefix scoping
- Structs (including embedded structs/pointers and generic type parameters)
- Interfaces (including embedded interfaces, union constraints, and method elements)
- Type aliases and named type definitions
- Top-level constants and variables (single and grouped)
- Functions, value/pointer receiver methods, generic functions, variadic/unnamed parameters
- Nested function literals (assigned and anonymous/IIFE)
- Imports (single, grouped, aliased, dot, blank, raw/interpreted literals)
- Calls (direct, package-qualified, receiver methods, chained, generic, goroutine `go`,
  `defer`, IIFEs, and statically identifiable local function references)
- File-size limits, UTF-8/latin-1 decoding, syntax error diagnostics with partial AST recovery,
  and graceful fallback if tree-sitter-go bindings are unavailable.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from ..models import (
    CallEdge,
    DependencyEdge,
    ParameterDefinition,
    SymbolDefinition,
    SymbolKind,
)
from .base import ExtractionError, ParsedFileResult

_TREE_SITTER_AVAILABLE = False
_GO_LANGUAGE: Any = None
_Parser: Any = None

try:
    import tree_sitter_go as tsgo
    from tree_sitter import Language, Parser

    if hasattr(tsgo, "language"):
        _GO_LANGUAGE = Language(tsgo.language())
    _Parser = Parser
    _TREE_SITTER_AVAILABLE = _GO_LANGUAGE is not None and _Parser is not None
except Exception:
    _TREE_SITTER_AVAILABLE = False
    _GO_LANGUAGE = None
    _Parser = None

_VERSION_SUFFIX_RE = re.compile(r"^v\d+$")
_SCOPE_CREATING_NODES = frozenset(
    {
        "block",
        "if_statement",
        "for_statement",
        "expression_switch_statement",
        "type_switch_statement",
        "select_statement",
        "communication_case",
        "expression_case",
        "default_case",
        "type_case",
    }
)


def _get_node_text(node: Any, source_bytes: bytes) -> str:
    """Return UTF-8 text slice of an AST node."""
    if node is None:
        return ""
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore").strip()


def _collapse_ws(text: str) -> str:
    """Collapse internal whitespace runs into single spaces."""
    return " ".join(text.split())


def _is_bad_node(node: Any) -> bool:
    """Return True if a Tree-sitter node represents a syntax error or missing token."""
    if node is None:
        return True
    return bool(node.is_error or node.is_missing or node.type == "ERROR")


def _export_tag(name: str) -> str:
    """Return Go export visibility tag using Unicode Lu category per Go spec."""
    if name and unicodedata.category(name[0]) == "Lu":
        return "exported"
    return "unexported"


def _clean_comment_text(raw: str) -> list[str]:
    """Strip Go comment delimiters from a comment node's raw text."""
    stripped = raw.strip()
    if stripped.startswith("//"):
        body = stripped[2:]
        if body.startswith(" "):
            body = body[1:]
        return [body.rstrip()]
    if stripped.startswith("/*") and stripped.endswith("*/"):
        inner = stripped[2:-2]
        lines: list[str] = []
        for line in inner.splitlines():
            clean = line.strip()
            if clean.startswith("*"):
                clean = clean[1:].lstrip()
            lines.append(clean)
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        return lines
    return []


def _extract_leading_doc(node: Any, source_bytes: bytes) -> str | None:
    """Collect contiguous leading Go doc comments immediately preceding a node."""
    if node is None:
        return None
    chunks: list[list[str]] = []
    expected_row = node.start_point.row
    prev = node.prev_sibling
    while prev is not None and prev.type == "comment":
        if prev.end_point.row + 1 < expected_row:
            break
        cleaned = _clean_comment_text(_get_node_text(prev, source_bytes))
        if cleaned:
            chunks.append(cleaned)
        expected_row = prev.start_point.row
        prev = prev.prev_sibling

    if not chunks:
        return None
    chunks.reverse()
    lines = [line for chunk in chunks for line in chunk]
    doc = "\n".join(lines).strip()
    return doc if doc else None


def _strip_import_quotes(raw_path: str) -> str:
    """Strip surrounding quotes or backticks from a Go import path literal."""
    s = raw_path.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "`" and s[-1] == "`")):
        return s[1:-1]
    return s


def _default_go_pkg_local_name(import_path: str) -> str:
    """Compute default local package identifier for a Go import path."""
    if not import_path:
        return ""
    parts = [p for p in import_path.split("/") if p]
    if not parts:
        return ""
    if len(parts) >= 2 and _VERSION_SUFFIX_RE.match(parts[-1]):
        return parts[-2]
    return parts[-1]


def _strip_receiver_base(recv_type: str) -> str:
    """Extract base struct/type name from a Go receiver type (e.g. '*Repo[T, K]' -> 'Repo')."""
    base = recv_type.strip().lstrip("*").strip()
    bracket_idx = base.find("[")
    if bracket_idx != -1:
        base = base[:bracket_idx].strip()
    if "." in base:
        base = base.rsplit(".", 1)[-1].strip()
    return base


def _get_snippet(node: Any, source_bytes: bytes, max_len: int = 160) -> str:
    """Return a single-line collapsed snippet of an AST node."""
    return _collapse_ws(_get_node_text(node, source_bytes))[:max_len]


def _collect_syntax_errors(
    root: Any,
    file_path: Path,
    source_bytes: bytes,
) -> list[ExtractionError]:
    """Walk the Tree-sitter AST to emit ExtractionErrors for ERROR and MISSING nodes."""
    errors: list[ExtractionError] = []

    def walk(node: Any) -> None:
        if node.is_error or node.type == "ERROR":
            snippet = _get_snippet(node, source_bytes, max_len=80)
            msg = f"Syntax error near '{snippet}'" if snippet else "Syntax error"
            errors.append(
                ExtractionError(
                    file_path=file_path,
                    message=msg,
                    line_number=node.start_point.row + 1,
                    column_number=node.start_point.column + 1,
                    severity="error",
                )
            )
            return
        if node.is_missing:
            errors.append(
                ExtractionError(
                    file_path=file_path,
                    message=f"Missing syntax element: {node.type}",
                    line_number=node.start_point.row + 1,
                    column_number=node.start_point.column + 1,
                    severity="error",
                )
            )
            return
        for child in node.children:
            walk(child)

    walk(root)
    if root.has_error and not errors:
        errors.append(
            ExtractionError(
                file_path=file_path,
                message="Go syntax error detected",
                line_number=1,
                column_number=1,
                severity="error",
            )
        )
    return errors


def _extract_parameters(param_list_node: Any, source_bytes: bytes) -> tuple[ParameterDefinition, ...]:
    """Extract ParameterDefinition records from a Go parameter_list node."""
    if param_list_node is None or _is_bad_node(param_list_node):
        return ()

    params: list[ParameterDefinition] = []
    for child in param_list_node.children:
        if _is_bad_node(child):
            continue
        if child.type == "parameter_declaration":
            type_node = child.child_by_field_name("type")
            type_str = _collapse_ws(_get_node_text(type_node, source_bytes)) if type_node else None
            name_nodes = [
                sub
                for idx, sub in enumerate(child.children)
                if child.field_name_for_child(idx) == "name"
                and sub.type == "identifier"
                and not _is_bad_node(sub)
            ]
            if name_nodes:
                for n_node in name_nodes:
                    params.append(
                        ParameterDefinition(
                            name=_get_node_text(n_node, source_bytes),
                            type_annotation=type_str or None,
                        )
                    )
            elif type_str:
                params.append(
                    ParameterDefinition(
                        name="",
                        type_annotation=type_str,
                    )
                )
        elif child.type == "variadic_parameter_declaration":
            type_node = child.child_by_field_name("type")
            type_str = _collapse_ws(_get_node_text(type_node, source_bytes)) if type_node else None
            name_node = child.child_by_field_name("name")
            p_name = (
                _get_node_text(name_node, source_bytes)
                if name_node is not None and name_node.type == "identifier" and not _is_bad_node(name_node)
                else ""
            )
            params.append(
                ParameterDefinition(
                    name=p_name,
                    type_annotation=type_str or None,
                    is_args=True,
                )
            )
    return tuple(params)


def _extract_result_annotation(result_node: Any, source_bytes: bytes) -> str | None:
    """Extract normalized return type annotation from a Go result node."""
    if result_node is None or _is_bad_node(result_node):
        return None
    text = _collapse_ws(_get_node_text(result_node, source_bytes))
    return text if text else None


def _selector_chain_name(node: Any, source_bytes: bytes) -> str | None:
    """Return dotted name if selector_expression is rooted at an identifier chain, else None."""
    if node is None or _is_bad_node(node):
        return None
    if node.type == "identifier":
        return _get_node_text(node, source_bytes)
    if node.type == "selector_expression":
        operand = node.child_by_field_name("operand")
        field = node.child_by_field_name("field")
        if operand is None or field is None or _is_bad_node(field):
            return None
        prefix = _selector_chain_name(operand, source_bytes)
        field_name = _get_node_text(field, source_bytes)
        if prefix and field_name:
            return f"{prefix}.{field_name}"
    return None


def _iter_specs(decl_node: Any, spec_type: str, list_type: str | None) -> list[Any]:
    """Iterate direct spec children or spec_list -> spec children of a Go declaration."""
    specs: list[Any] = []
    for child in decl_node.children:
        if _is_bad_node(child):
            continue
        if child.type == spec_type:
            specs.append(child)
        elif list_type is not None and child.type == list_type:
            for sub in child.children:
                if not _is_bad_node(sub) and sub.type == spec_type:
                    specs.append(sub)
    return specs


def _iter_type_specs(decl_node: Any) -> list[Any]:
    """Iterate type_spec and type_alias children of a type_declaration."""
    specs: list[Any] = []
    for child in decl_node.children:
        if not _is_bad_node(child) and child.type in ("type_spec", "type_alias"):
            specs.append(child)
    return specs


def _collect_lhs_identifiers(node: Any, source_bytes: bytes) -> list[str]:
    """Collect identifier names from an expression_list or single identifier node."""
    if node is None or _is_bad_node(node):
        return []
    if node.type == "identifier":
        name = _get_node_text(node, source_bytes)
        return [name] if name and name != "_" else []
    names: list[str] = []
    for child in node.children:
        if not _is_bad_node(child) and child.type == "identifier":
            name = _get_node_text(child, source_bytes)
            if name and name != "_":
                names.append(name)
    return names


class GoSymbolExtractor:
    """Production-grade Go AST extractor conforming to SymbolExtractor protocol."""

    language_id: str = "go"
    file_extensions: tuple[str, ...] = (".go",)

    def __init__(self, max_file_bytes: int = 5 * 1024 * 1024) -> None:
        self.max_file_bytes = max_file_bytes
        self.available: bool = _TREE_SITTER_AVAILABLE

    def extract_file(
        self,
        file_path: Path | str,
        content: str | None = None,
        module_prefix: str | None = None,
    ) -> ParsedFileResult:
        """Parse Go source code and extract structural symbols, calls, and dependencies."""
        path = Path(file_path)

        if content is None:
            try:
                stat_size = path.stat().st_size
            except OSError as exc:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(ExtractionError(file_path=path, message=f"OS error: {exc}"),),
                )

            if stat_size > self.max_file_bytes:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(
                        ExtractionError(
                            file_path=path,
                            message=(
                                f"File size ({stat_size} bytes) exceeds max_file_bytes "
                                f"({self.max_file_bytes})"
                            ),
                        ),
                    ),
                )

            try:
                raw = path.read_bytes()
            except OSError as exc:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(ExtractionError(file_path=path, message=f"OS error: {exc}"),),
                )

            if len(raw) > self.max_file_bytes:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(
                        ExtractionError(
                            file_path=path,
                            message=(
                                f"File size ({len(raw)} bytes) exceeds max_file_bytes "
                                f"({self.max_file_bytes})"
                            ),
                        ),
                    ),
                )

            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                try:
                    content = raw.decode("latin-1")
                except Exception as exc:
                    return ParsedFileResult(
                        file_path=path,
                        language_id=self.language_id,
                        errors=(ExtractionError(file_path=path, message=f"Read error: {exc}"),),
                    )
        else:
            content_bytes = content.encode("utf-8", errors="replace")
            if len(content_bytes) > self.max_file_bytes:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(
                        ExtractionError(
                            file_path=path,
                            message=(
                                f"Content size ({len(content_bytes)} bytes) exceeds "
                                f"max_file_bytes ({self.max_file_bytes})"
                            ),
                        ),
                    ),
                )

        if not content.strip():
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                symbols=(),
                calls=(),
                dependencies=(),
                errors=(),
            )

        if not self.available or _GO_LANGUAGE is None or _Parser is None:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                errors=(
                    ExtractionError(
                        file_path=path,
                        message="Tree-sitter parser unavailable for Go",
                    ),
                ),
            )

        source_bytes = content.encode("utf-8", errors="replace")
        try:
            parser = _Parser(_GO_LANGUAGE)
            tree = parser.parse(source_bytes)
        except Exception as exc:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                errors=(ExtractionError(file_path=path, message=f"Parser failure: {exc}"),),
            )

        root = tree.root_node
        errors: list[ExtractionError] = []
        if root.has_error:
            errors.extend(_collect_syntax_errors(root, path, source_bytes))

        # --- Pass 1: Lightweight file-level index (package, imports, local functions/types) ---
        pkg_name: str | None = None
        imported_pkg_names: set[str] = set()
        local_function_names: set[str] = set()
        local_type_names: set[str] = set()

        for child in root.children:
            if _is_bad_node(child):
                continue
            if child.type == "package_clause" and pkg_name is None:
                for sub in child.children:
                    if sub.type == "package_identifier" and not _is_bad_node(sub):
                        pkg_name = _get_node_text(sub, source_bytes) or None
                        break
            elif child.type == "import_declaration":
                for spec in _iter_specs(child, "import_spec", "import_spec_list"):
                    path_node = spec.child_by_field_name("path")
                    if path_node is None or _is_bad_node(path_node):
                        continue
                    imp_path = _strip_import_quotes(_get_node_text(path_node, source_bytes))
                    name_node = spec.child_by_field_name("name")
                    if name_node is None:
                        local_pkg = _default_go_pkg_local_name(imp_path)
                        if local_pkg:
                            imported_pkg_names.add(local_pkg)
                    elif name_node.type == "package_identifier" and not _is_bad_node(name_node):
                        alias = _get_node_text(name_node, source_bytes)
                        if alias:
                            imported_pkg_names.add(alias)
            elif child.type == "type_declaration":
                for spec in _iter_type_specs(child):
                    t_name_node = spec.child_by_field_name("name")
                    if t_name_node is not None and not _is_bad_node(t_name_node):
                        t_name = _get_node_text(t_name_node, source_bytes)
                        if t_name:
                            local_type_names.add(t_name)
            elif child.type == "function_declaration":
                f_name_node = child.child_by_field_name("name")
                if f_name_node is not None and not _is_bad_node(f_name_node):
                    f_name = _get_node_text(f_name_node, source_bytes)
                    if f_name:
                        local_function_names.add(f_name)

        pkg_prefix: str | None = module_prefix if module_prefix else pkg_name

        # --- Pass 2: Full AST extraction in deterministic source order ---
        symbols: list[SymbolDefinition] = []
        calls: list[CallEdge] = []
        dependencies: list[DependencyEdge] = []
        emitted_fqns: set[str] = set()
        callable_scope_stack: list[str] = []
        shadowed_names_stack: list[set[str]] = []

        def current_caller_fqn() -> str:
            if callable_scope_stack:
                return callable_scope_stack[-1]
            return pkg_prefix or "<module>"

        def is_shadowed(name: str) -> bool:
            return any(name in scope_names for scope_names in shadowed_names_stack)

        def record_shadow(names: list[str]) -> None:
            if shadowed_names_stack and names:
                shadowed_names_stack[-1].update(names)

        def register_fqn(candidate_fqn: str) -> str:
            emitted_fqns.add(candidate_fqn)
            return candidate_fqn

        def qual_name(name: str, scope: str | None) -> str:
            return f"{scope}.{name}" if scope else name

        def extract_func_literal(
            lit_node: Any,
            assigned_name: str | None = None,
        ) -> SymbolDefinition:
            enclosing_fqn = callable_scope_stack[-1] if callable_scope_stack else pkg_prefix
            line = lit_node.start_point.row + 1
            col = lit_node.start_point.column + 1
            end_line = lit_node.end_point.row + 1

            lit_name = f"<func_literal>@L{line}_C{col}"
            if assigned_name and assigned_name != "_":
                candidate = qual_name(assigned_name, enclosing_fqn)
                if candidate not in emitted_fqns:
                    lit_name = assigned_name

            fqn = register_fqn(qual_name(lit_name, enclosing_fqn))
            params = _extract_parameters(lit_node.child_by_field_name("parameters"), source_bytes)
            ret = _extract_result_annotation(lit_node.child_by_field_name("result"), source_bytes)

            sym = SymbolDefinition(
                name=lit_name,
                fully_qualified_name=fqn,
                kind=SymbolKind.FUNCTION,
                file_path=path,
                line_range=(line, end_line),
                scope=enclosing_fqn,
                docstring=None,
                parameters=params,
                return_annotation=ret,
                decorators=("func_literal",),
                is_nested=True,
            )
            symbols.append(sym)
            return sym

        def visit_func_literal_body(lit_node: Any, sym: SymbolDefinition) -> None:
            body_node = lit_node.child_by_field_name("body")
            if body_node is None or _is_bad_node(body_node):
                return
            param_names = [p.name for p in sym.parameters if p.name and p.name != "_"]
            callable_scope_stack.append(sym.fully_qualified_name)
            shadowed_names_stack.append(set(param_names))
            try:
                visit_node(body_node, in_value_pos=False)
            finally:
                shadowed_names_stack.pop()
                callable_scope_stack.pop()

        def emit_call_from_node(
            callee_name: str,
            call_node: Any,
            snippet_node: Any,
        ) -> None:
            if not callee_name:
                return
            calls.append(
                CallEdge(
                    caller_fqn=current_caller_fqn(),
                    callee_name=callee_name,
                    callee_fqn=None,
                    caller_file=path,
                    line_number=call_node.start_point.row + 1,
                    call_snippet=_get_snippet(snippet_node, source_bytes),
                )
            )

        def unwrap_callable_target(fn_node: Any) -> tuple[Any, list[Any]]:
            curr = fn_node
            index_nodes: list[Any] = []
            while curr is not None and not _is_bad_node(curr):
                if curr.type == "parenthesized_expression":
                    inner = None
                    for ch in curr.children:
                        if ch.type not in ("(", ")"):
                            inner = ch
                            break
                    curr = inner
                elif curr.type == "index_expression":
                    idx_node = curr.child_by_field_name("index")
                    if idx_node is not None and not _is_bad_node(idx_node):
                        index_nodes.append(idx_node)
                    curr = curr.child_by_field_name("operand")
                else:
                    break
            index_nodes.reverse()
            return curr, index_nodes

        def visit_call_expression(
            call_node: Any,
            snippet_override: Any | None = None,
            assigned_name: str | None = None,
        ) -> None:
            fn_node = call_node.child_by_field_name("function")
            args_node = call_node.child_by_field_name("arguments")
            snippet_node = snippet_override if snippet_override is not None else call_node

            target, index_nodes = unwrap_callable_target(fn_node)
            callee_name = ""
            deferred_func_literal: tuple[Any, SymbolDefinition] | None = None
            recurse_target_first = False

            if target is not None and not _is_bad_node(target):
                if target.type == "identifier":
                    callee_name = _get_node_text(target, source_bytes)
                elif target.type == "selector_expression":
                    chain = _selector_chain_name(target, source_bytes)
                    if chain:
                        callee_name = chain
                    else:
                        operand = target.child_by_field_name("operand")
                        field = target.child_by_field_name("field")
                        if operand is not None and not _is_bad_node(operand):
                            recurse_target_first = True
                        if field is not None and not _is_bad_node(field):
                            callee_name = _get_node_text(field, source_bytes)
                elif target.type == "func_literal":
                    lit_sym = extract_func_literal(target, assigned_name=assigned_name)
                    callee_name = lit_sym.name
                    deferred_func_literal = (target, lit_sym)
                elif target.type == "call_expression":
                    visit_call_expression(target)
                    callee_name = "<returned_callable>"

            if recurse_target_first and target is not None:
                operand = target.child_by_field_name("operand")
                if operand is not None:
                    visit_node(operand, in_value_pos=False)

            emit_call_from_node(callee_name, call_node, snippet_node)

            if deferred_func_literal is not None:
                lit_node, lit_sym = deferred_func_literal
                visit_func_literal_body(lit_node, lit_sym)

            for idx_node in index_nodes:
                visit_node(idx_node, in_value_pos=False)

            if args_node is not None and not _is_bad_node(args_node):
                for arg_child in args_node.children:
                    if arg_child.type not in ("(", ")", ","):
                        visit_node(arg_child, in_value_pos=True)

        def visit_type_conversion(
            conv_node: Any,
            snippet_override: Any | None = None,
        ) -> None:
            type_node = conv_node.child_by_field_name("type")
            operand_node = conv_node.child_by_field_name("operand")
            snippet_node = snippet_override if snippet_override is not None else conv_node

            if type_node is not None and type_node.type == "generic_type" and not _is_bad_node(type_node):
                inner_type = type_node.child_by_field_name("type")
                if inner_type is not None and not _is_bad_node(inner_type):
                    if inner_type.type == "type_identifier":
                        fn_name = _get_node_text(inner_type, source_bytes)
                        if (
                            fn_name in local_function_names
                            and fn_name not in local_type_names
                            and not is_shadowed(fn_name)
                        ):
                            emit_call_from_node(fn_name, conv_node, snippet_node)
                    elif inner_type.type == "qualified_type":
                        pkg_node = inner_type.child_by_field_name("package")
                        name_node = inner_type.child_by_field_name("name")
                        if (
                            pkg_node is not None
                            and name_node is not None
                            and not _is_bad_node(pkg_node)
                            and not _is_bad_node(name_node)
                        ):
                            pkg_ident = _get_node_text(pkg_node, source_bytes)
                            fn_ident = _get_node_text(name_node, source_bytes)
                            if (
                                pkg_ident in imported_pkg_names
                                and not is_shadowed(pkg_ident)
                                and fn_ident
                            ):
                                emit_call_from_node(f"{pkg_ident}.{fn_ident}", conv_node, snippet_node)

            if operand_node is not None and not _is_bad_node(operand_node):
                visit_node(operand_node, in_value_pos=True)

        def visit_rhs_expression(expr_node: Any, assigned_name: str | None) -> None:
            if expr_node is None or _is_bad_node(expr_node):
                return
            if expr_node.type == "func_literal":
                lit_sym = extract_func_literal(expr_node, assigned_name=assigned_name)
                visit_func_literal_body(expr_node, lit_sym)
                return
            if expr_node.type == "call_expression":
                visit_call_expression(expr_node, assigned_name=assigned_name)
                return
            visit_node(expr_node, in_value_pos=True)

        def visit_node(node: Any, in_value_pos: bool = False) -> None:
            if node is None or _is_bad_node(node):
                return

            ntype = node.type

            # 1. Package clause -> SymbolKind.MODULE
            if ntype == "package_clause":
                pkg_id_node = None
                for ch in node.children:
                    if ch.type == "package_identifier" and not _is_bad_node(ch):
                        pkg_id_node = ch
                        break
                if pkg_id_node is not None:
                    p_name = _get_node_text(pkg_id_node, source_bytes)
                    if p_name:
                        fqn = register_fqn(pkg_prefix or p_name)
                        symbols.append(
                            SymbolDefinition(
                                name=p_name,
                                fully_qualified_name=fqn,
                                kind=SymbolKind.MODULE,
                                file_path=path,
                                line_range=(node.start_point.row + 1, node.end_point.row + 1),
                                scope=None,
                                docstring=_extract_leading_doc(node, source_bytes),
                            )
                        )
                return

            # 2. Import declarations -> DependencyEdge
            if ntype == "import_declaration":
                for spec in _iter_specs(node, "import_spec", "import_spec_list"):
                    path_node = spec.child_by_field_name("path")
                    if path_node is None or _is_bad_node(path_node):
                        continue
                    imp_path = _strip_import_quotes(_get_node_text(path_node, source_bytes))
                    if not imp_path:
                        continue
                    name_node = spec.child_by_field_name("name")
                    alias: str | None = None
                    if name_node is not None and not _is_bad_node(name_node):
                        if name_node.type == "dot":
                            alias = "."
                        elif name_node.type == "blank_identifier":
                            alias = "_"
                        else:
                            alias = _get_node_text(name_node, source_bytes) or None
                    is_rel = imp_path.startswith("./") or imp_path.startswith("../") or imp_path == "."
                    dependencies.append(
                        DependencyEdge(
                            source_file=path,
                            imported_symbol=imp_path,
                            target_file=None,
                            import_alias=alias,
                            is_external=not is_rel,
                            library_name=None if is_rel else imp_path,
                        )
                    )
                return

            # 3. Type declarations (struct, interface, type alias, named type def)
            if ntype == "type_declaration":
                in_callable = bool(callable_scope_stack)
                t_scope = current_caller_fqn() if in_callable else pkg_prefix
                specs = _iter_type_specs(node)
                for idx, spec in enumerate(specs):
                    name_node = spec.child_by_field_name("name")
                    type_node = spec.child_by_field_name("type")
                    if name_node is None or _is_bad_node(name_node) or type_node is None or _is_bad_node(type_node):
                        continue
                    t_name = _get_node_text(name_node, source_bytes)
                    if not t_name:
                        continue

                    doc = _extract_leading_doc(spec, source_bytes)
                    if doc is None and idx == 0:
                        doc = _extract_leading_doc(node, source_bytes)

                    tparams_node = spec.child_by_field_name("type_parameters")
                    tparams_text = (
                        _collapse_ws(_get_node_text(tparams_node, source_bytes))
                        if tparams_node is not None and not _is_bad_node(tparams_node)
                        else ""
                    )

                    base_fqn = qual_name(t_name, t_scope)
                    if in_callable and base_fqn in emitted_fqns:
                        t_fqn = register_fqn(
                            f"{base_fqn}@L{spec.start_point.row + 1}_C{spec.start_point.column + 1}"
                        )
                    else:
                        t_fqn = register_fqn(base_fqn)
                    vis = _export_tag(t_name)
                    line_range = (spec.start_point.row + 1, spec.end_point.row + 1)

                    if spec.type == "type_alias":
                        decs: list[str] = [vis, "type_alias"]
                        if tparams_text:
                            decs.append(f"type_params:{tparams_text}")
                        target_text = _collapse_ws(_get_node_text(type_node, source_bytes))
                        symbols.append(
                            SymbolDefinition(
                                name=t_name,
                                fully_qualified_name=t_fqn,
                                kind=SymbolKind.CLASS,
                                file_path=path,
                                line_range=line_range,
                                scope=t_scope,
                                docstring=doc,
                                decorators=tuple(decs),
                                base_classes=(target_text,) if target_text else (),
                                is_nested=in_callable,
                            )
                        )
                    elif type_node.type == "struct_type":
                        decs = [vis]
                        if tparams_text:
                            decs.append(f"type_params:{tparams_text}")
                        embedded: list[str] = []
                        field_list = None
                        for ch in type_node.children:
                            if ch.type == "field_declaration_list" and not _is_bad_node(ch):
                                field_list = ch
                                break
                        if field_list is not None:
                            for fdecl in field_list.children:
                                if fdecl.type != "field_declaration" or _is_bad_node(fdecl):
                                    continue
                                f_name = fdecl.child_by_field_name("name")
                                f_type = fdecl.child_by_field_name("type")
                                if f_name is None and f_type is not None and not _is_bad_node(f_type):
                                    emb_text = _collapse_ws(_get_node_text(f_type, source_bytes)).lstrip("*").strip()
                                    if emb_text:
                                        embedded.append(emb_text)
                        symbols.append(
                            SymbolDefinition(
                                name=t_name,
                                fully_qualified_name=t_fqn,
                                kind=SymbolKind.CLASS,
                                file_path=path,
                                line_range=line_range,
                                scope=t_scope,
                                docstring=doc,
                                decorators=tuple(decs),
                                base_classes=tuple(embedded),
                                is_nested=in_callable,
                            )
                        )
                    elif type_node.type == "interface_type":
                        decs = [vis]
                        if tparams_text:
                            decs.append(f"type_params:{tparams_text}")
                        iface_bases: list[str] = []
                        iface_methods: list[SymbolDefinition] = []
                        for ch in type_node.children:
                            if _is_bad_node(ch):
                                continue
                            if ch.type == "type_elem":
                                base_text = _collapse_ws(_get_node_text(ch, source_bytes))
                                if base_text:
                                    iface_bases.append(base_text)
                            elif ch.type == "method_elem":
                                m_name_node = ch.child_by_field_name("name")
                                if m_name_node is None or _is_bad_node(m_name_node):
                                    continue
                                m_name = _get_node_text(m_name_node, source_bytes)
                                if not m_name:
                                    continue
                                m_fqn = register_fqn(qual_name(m_name, t_fqn))
                                m_params = _extract_parameters(
                                    ch.child_by_field_name("parameters"), source_bytes
                                )
                                m_ret = _extract_result_annotation(
                                    ch.child_by_field_name("result"), source_bytes
                                )
                                iface_methods.append(
                                    SymbolDefinition(
                                        name=m_name,
                                        fully_qualified_name=m_fqn,
                                        kind=SymbolKind.METHOD,
                                        file_path=path,
                                        line_range=(ch.start_point.row + 1, ch.end_point.row + 1),
                                        scope=t_fqn,
                                        docstring=_extract_leading_doc(ch, source_bytes),
                                        parameters=m_params,
                                        return_annotation=m_ret,
                                        decorators=(_export_tag(m_name), "interface_method"),
                                        is_nested=in_callable,
                                    )
                                )
                        symbols.append(
                            SymbolDefinition(
                                name=t_name,
                                fully_qualified_name=t_fqn,
                                kind=SymbolKind.INTERFACE,
                                file_path=path,
                                line_range=line_range,
                                scope=t_scope,
                                docstring=doc,
                                decorators=tuple(decs),
                                base_classes=tuple(iface_bases),
                                is_nested=in_callable,
                            )
                        )
                        symbols.extend(iface_methods)
                    else:
                        decs = [vis, "type_def"]
                        if tparams_text:
                            decs.append(f"type_params:{tparams_text}")
                        target_text = _collapse_ws(_get_node_text(type_node, source_bytes))
                        symbols.append(
                            SymbolDefinition(
                                name=t_name,
                                fully_qualified_name=t_fqn,
                                kind=SymbolKind.CLASS,
                                file_path=path,
                                line_range=line_range,
                                scope=t_scope,
                                docstring=doc,
                                decorators=tuple(decs),
                                base_classes=(target_text,) if target_text else (),
                                is_nested=in_callable,
                            )
                        )
                return

            # 4. Const declarations
            if ntype == "const_declaration":
                specs = _iter_specs(node, "const_spec", None)
                in_callable = bool(callable_scope_stack)
                for idx, spec in enumerate(specs):
                    type_node = spec.child_by_field_name("type")
                    type_str = (
                        _collapse_ws(_get_node_text(type_node, source_bytes))
                        if type_node is not None and not _is_bad_node(type_node)
                        else None
                    )
                    val_node = spec.child_by_field_name("value")
                    if val_node is not None and not _is_bad_node(val_node):
                        visit_node(val_node, in_value_pos=False)

                    names = [
                        _get_node_text(ch, source_bytes)
                        for ch in spec.children
                        if ch.type == "identifier" and not _is_bad_node(ch)
                    ]
                    names = [n for n in names if n and n != "_"]
                    if in_callable:
                        record_shadow(names)
                    else:
                        doc = _extract_leading_doc(spec, source_bytes)
                        if doc is None and idx == 0:
                            doc = _extract_leading_doc(node, source_bytes)
                        for c_name in names:
                            c_fqn = register_fqn(qual_name(c_name, pkg_prefix))
                            symbols.append(
                                SymbolDefinition(
                                    name=c_name,
                                    fully_qualified_name=c_fqn,
                                    kind=SymbolKind.VARIABLE,
                                    file_path=path,
                                    line_range=(spec.start_point.row + 1, spec.end_point.row + 1),
                                    scope=pkg_prefix,
                                    docstring=doc,
                                    return_annotation=type_str or None,
                                    decorators=("const", _export_tag(c_name)),
                                )
                            )
                return

            # 5. Var declarations
            if ntype == "var_declaration":
                specs = _iter_specs(node, "var_spec", "var_spec_list")
                in_callable = bool(callable_scope_stack)
                for idx, spec in enumerate(specs):
                    type_node = spec.child_by_field_name("type")
                    type_str = (
                        _collapse_ws(_get_node_text(type_node, source_bytes))
                        if type_node is not None and not _is_bad_node(type_node)
                        else None
                    )
                    names = [
                        _get_node_text(ch, source_bytes)
                        for ch in spec.children
                        if ch.type == "identifier" and not _is_bad_node(ch)
                    ]
                    clean_names = [n for n in names if n and n != "_"]

                    if not in_callable:
                        doc = _extract_leading_doc(spec, source_bytes)
                        if doc is None and idx == 0:
                            doc = _extract_leading_doc(node, source_bytes)
                        for v_name in clean_names:
                            v_fqn = register_fqn(qual_name(v_name, pkg_prefix))
                            symbols.append(
                                SymbolDefinition(
                                    name=v_name,
                                    fully_qualified_name=v_fqn,
                                    kind=SymbolKind.VARIABLE,
                                    file_path=path,
                                    line_range=(spec.start_point.row + 1, spec.end_point.row + 1),
                                    scope=pkg_prefix,
                                    docstring=doc,
                                    return_annotation=type_str or None,
                                    decorators=("var", _export_tag(v_name)),
                                )
                            )

                    val_node = spec.child_by_field_name("value")
                    if val_node is not None and not _is_bad_node(val_node):
                        val_exprs = [
                            ch
                            for ch in val_node.children
                            if ch.type != "," and not _is_bad_node(ch)
                        ]
                        for i, expr in enumerate(val_exprs):
                            assigned = clean_names[i] if i < len(clean_names) and len(val_exprs) == len(clean_names) else None
                            visit_rhs_expression(expr, assigned_name=assigned)

                    if in_callable:
                        record_shadow(clean_names)
                return

            # 6. Function declarations
            if ntype == "function_declaration":
                name_node = node.child_by_field_name("name")
                if name_node is None or _is_bad_node(name_node):
                    return
                f_name = _get_node_text(name_node, source_bytes)
                if not f_name:
                    return
                fqn = register_fqn(qual_name(f_name, pkg_prefix))
                params = _extract_parameters(node.child_by_field_name("parameters"), source_bytes)
                ret_node = node.child_by_field_name("result")
                ret = _extract_result_annotation(ret_node, source_bytes)
                tparams_node = node.child_by_field_name("type_parameters")
                tparams_text = (
                    _collapse_ws(_get_node_text(tparams_node, source_bytes))
                    if tparams_node is not None and not _is_bad_node(tparams_node)
                    else ""
                )
                f_decs: list[str] = [_export_tag(f_name)]
                if tparams_text:
                    f_decs.append(f"type_params:{tparams_text}")

                symbols.append(
                    SymbolDefinition(
                        name=f_name,
                        fully_qualified_name=fqn,
                        kind=SymbolKind.FUNCTION,
                        file_path=path,
                        line_range=(node.start_point.row + 1, node.end_point.row + 1),
                        scope=pkg_prefix,
                        docstring=_extract_leading_doc(node, source_bytes),
                        parameters=params,
                        return_annotation=ret,
                        decorators=tuple(f_decs),
                        is_nested=False,
                    )
                )

                body_node = node.child_by_field_name("body")
                if body_node is not None and not _is_bad_node(body_node):
                    shadowed = {p.name for p in params if p.name and p.name != "_"}
                    if ret_node is not None and ret_node.type == "parameter_list":
                        for rp in _extract_parameters(ret_node, source_bytes):
                            if rp.name and rp.name != "_":
                                shadowed.add(rp.name)
                    callable_scope_stack.append(fqn)
                    shadowed_names_stack.append(shadowed)
                    try:
                        visit_node(body_node, in_value_pos=False)
                    finally:
                        shadowed_names_stack.pop()
                        callable_scope_stack.pop()
                return

            # 7. Method declarations
            if ntype == "method_declaration":
                name_node = node.child_by_field_name("name")
                if name_node is None or _is_bad_node(name_node):
                    return
                m_name = _get_node_text(name_node, source_bytes)
                if not m_name:
                    return

                recv_list = node.child_by_field_name("receiver")
                recv_params = _extract_parameters(recv_list, source_bytes)
                recv_type_str = recv_params[0].type_annotation if recv_params and recv_params[0].type_annotation else ""
                recv_base = _strip_receiver_base(recv_type_str) if recv_type_str else ""

                method_scope = qual_name(recv_base, pkg_prefix) if recv_base else pkg_prefix
                m_fqn = register_fqn(qual_name(m_name, method_scope))
                params = _extract_parameters(node.child_by_field_name("parameters"), source_bytes)
                ret_node = node.child_by_field_name("result")
                ret = _extract_result_annotation(ret_node, source_bytes)

                m_decs: list[str] = []
                if recv_type_str:
                    m_decs.append(f"receiver:{recv_type_str}")
                m_decs.append(_export_tag(m_name))

                symbols.append(
                    SymbolDefinition(
                        name=m_name,
                        fully_qualified_name=m_fqn,
                        kind=SymbolKind.METHOD,
                        file_path=path,
                        line_range=(node.start_point.row + 1, node.end_point.row + 1),
                        scope=method_scope,
                        docstring=_extract_leading_doc(node, source_bytes),
                        parameters=params,
                        return_annotation=ret,
                        decorators=tuple(m_decs),
                        is_nested=False,
                    )
                )

                body_node = node.child_by_field_name("body")
                if body_node is not None and not _is_bad_node(body_node):
                    shadowed = {p.name for p in params if p.name and p.name != "_"}
                    for rp in recv_params:
                        if rp.name and rp.name != "_":
                            shadowed.add(rp.name)
                    if ret_node is not None and ret_node.type == "parameter_list":
                        for retp in _extract_parameters(ret_node, source_bytes):
                            if retp.name and retp.name != "_":
                                shadowed.add(retp.name)
                    callable_scope_stack.append(m_fqn)
                    shadowed_names_stack.append(shadowed)
                    try:
                        visit_node(body_node, in_value_pos=False)
                    finally:
                        shadowed_names_stack.pop()
                        callable_scope_stack.pop()
                return

            # 8. Standalone func_literal (when not directly handled by call/assignment)
            if ntype == "func_literal":
                lit_sym = extract_func_literal(node, assigned_name=None)
                visit_func_literal_body(node, lit_sym)
                return

            # 9. Assignments & short variable declarations
            if ntype in ("short_var_declaration", "assignment_statement"):
                left_node = node.child_by_field_name("left")
                right_node = node.child_by_field_name("right")
                lhs_names = _collect_lhs_identifiers(left_node, source_bytes)

                if left_node is not None and not _is_bad_node(left_node):
                    visit_node(left_node, in_value_pos=False)

                if right_node is not None and not _is_bad_node(right_node):
                    if right_node.type == "expression_list":
                        rhs_exprs = [
                            ch
                            for ch in right_node.children
                            if ch.type != "," and not _is_bad_node(ch)
                        ]
                        for i, expr in enumerate(rhs_exprs):
                            assigned = (
                                lhs_names[i]
                                if i < len(lhs_names) and len(rhs_exprs) == len(lhs_names)
                                else None
                            )
                            visit_rhs_expression(expr, assigned_name=assigned)
                    else:
                        assigned = lhs_names[0] if len(lhs_names) == 1 else None
                        visit_rhs_expression(right_node, assigned_name=assigned)

                if ntype == "short_var_declaration":
                    record_shadow(lhs_names)
                return

            # 10. Range clause shadowing
            if ntype == "range_clause":
                left_node = node.child_by_field_name("left")
                right_node = node.child_by_field_name("right")
                if left_node is not None and not _is_bad_node(left_node):
                    visit_node(left_node, in_value_pos=False)
                if right_node is not None and not _is_bad_node(right_node):
                    visit_node(right_node, in_value_pos=False)
                if any(ch.type == ":=" for ch in node.children):
                    record_shadow(_collect_lhs_identifiers(left_node, source_bytes))
                return

            # 10b. Receive statement in select communication_case (case x, ok := <-ch:)
            if ntype == "receive_statement":
                left_node = node.child_by_field_name("left")
                right_node = node.child_by_field_name("right")
                if right_node is not None and not _is_bad_node(right_node):
                    visit_node(right_node, in_value_pos=False)
                if left_node is not None and not _is_bad_node(left_node):
                    visit_node(left_node, in_value_pos=False)
                if any(ch.type == ":=" for ch in node.children):
                    record_shadow(_collect_lhs_identifiers(left_node, source_bytes))
                return

            # 10c. Type switch statement (switch x := v.(type) { ... })
            if ntype == "type_switch_statement":
                shadowed_names_stack.append(set())
                try:
                    init_node = node.child_by_field_name("initializer")
                    if init_node is not None and not _is_bad_node(init_node):
                        visit_node(init_node, in_value_pos=False)

                    val_node = node.child_by_field_name("value")
                    if val_node is not None and not _is_bad_node(val_node):
                        visit_node(val_node, in_value_pos=False)

                    alias_node = node.child_by_field_name("alias")
                    if (
                        alias_node is not None
                        and not _is_bad_node(alias_node)
                        and any(ch.type == ":=" for ch in node.children)
                    ):
                        record_shadow(_collect_lhs_identifiers(alias_node, source_bytes))

                    for idx, ch in enumerate(node.children):
                        if node.field_name_for_child(idx) in ("initializer", "value", "alias"):
                            continue
                        visit_node(ch, in_value_pos=False)
                finally:
                    shadowed_names_stack.pop()
                return

            # 11. Go / Defer statements
            if ntype in ("go_statement", "defer_statement"):
                expr_child = None
                for ch in node.children:
                    if ch.type not in ("go", "defer") and not _is_bad_node(ch):
                        expr_child = ch
                        break
                if expr_child is not None:
                    if expr_child.type == "call_expression":
                        visit_call_expression(expr_child, snippet_override=node)
                    elif expr_child.type == "type_conversion_expression":
                        visit_type_conversion(expr_child, snippet_override=node)
                    elif expr_child.type == "identifier":
                        emit_call_from_node(_get_node_text(expr_child, source_bytes), node, node)
                    elif expr_child.type == "selector_expression":
                        chain = _selector_chain_name(expr_child, source_bytes)
                        if chain:
                            emit_call_from_node(chain, node, node)
                        else:
                            field = expr_child.child_by_field_name("field")
                            operand = expr_child.child_by_field_name("operand")
                            if operand is not None:
                                visit_node(operand, in_value_pos=False)
                            if field is not None and not _is_bad_node(field):
                                emit_call_from_node(_get_node_text(field, source_bytes), node, node)
                    else:
                        visit_node(expr_child, in_value_pos=False)
                return

            # 12. Call expressions
            if ntype == "call_expression":
                visit_call_expression(node)
                return

            # 13. Type conversion expressions (1-arg generic calls)
            if ntype == "type_conversion_expression":
                visit_type_conversion(node)
                return

            # 14. Return statements (enable static function reference detection)
            if ntype == "return_statement":
                for ch in node.children:
                    if ch.type != "return" and not _is_bad_node(ch):
                        visit_node(ch, in_value_pos=True)
                return

            # 15. Composite literal keyed elements (visit key without value-pos so struct
            # field names do not trigger static function refs, while key calls are captured)
            if ntype == "keyed_element":
                key_elem = node.child_by_field_name("key")
                if key_elem is not None and not _is_bad_node(key_elem):
                    visit_node(key_elem, in_value_pos=False)
                val_elem = node.child_by_field_name("value")
                if val_elem is not None and not _is_bad_node(val_elem):
                    visit_node(val_elem, in_value_pos=True)
                return

            # 16. Static function references (bare identifier in value position)
            if ntype == "identifier" and in_value_pos:
                ident_name = _get_node_text(node, source_bytes)
                if ident_name in local_function_names and not is_shadowed(ident_name):
                    emit_call_from_node(ident_name, node, node.parent if node.parent is not None else node)
                return

            # 17. Block / control-flow lexical scopes
            if ntype in _SCOPE_CREATING_NODES:
                shadowed_names_stack.append(set())
                try:
                    for ch in node.children:
                        visit_node(ch, in_value_pos=False)
                finally:
                    shadowed_names_stack.pop()
                return

            # Propagate value position through expression_list, literal_value, literal_element, parenthesized_expression
            propagate_value = in_value_pos and ntype in (
                "expression_list",
                "literal_value",
                "literal_element",
                "parenthesized_expression",
            )
            if ntype == "literal_value":
                propagate_value = True

            for ch in node.children:
                visit_node(ch, in_value_pos=propagate_value)

        visit_node(root, in_value_pos=False)

        return ParsedFileResult(
            file_path=path,
            language_id=self.language_id,
            symbols=tuple(symbols),
            calls=tuple(calls),
            dependencies=tuple(dependencies),
            errors=tuple(errors),
        )
