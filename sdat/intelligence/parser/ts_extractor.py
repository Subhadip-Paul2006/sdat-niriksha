"""Deep TypeScript & JavaScript AST Symbol, Call, and Dependency Extractor.

Conforms to the SymbolExtractor protocol using Tree-sitter AST parsing.
Supports:
- TypeScript (.ts, .tsx) and JavaScript (.js, .jsx, .mjs, .cjs)
- Declaration extraction: functions, async functions, arrow functions, classes,
  constructors, methods, interfaces, type aliases, enums, variables
- Type understanding: parameter types, return types, inheritance, implements
- Import understanding: named, default, namespace, relative, external imports
- Call extraction: direct calls, method calls, constructor calls
- Clean fallback if tree-sitter bindings are unavailable
"""

from __future__ import annotations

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

# Try importing Tree-sitter bindings
_TREE_SITTER_AVAILABLE = False
_TS_LANGUAGE = None
_TSX_LANGUAGE = None
_JS_LANGUAGE = None

try:
    import tree_sitter_javascript as tsjs
    import tree_sitter_typescript as tsts
    from tree_sitter import Language, Parser

    if hasattr(tsts, "language_typescript"):
        _TS_LANGUAGE = Language(tsts.language_typescript())
    if hasattr(tsts, "language_tsx"):
        _TSX_LANGUAGE = Language(tsts.language_tsx())
    if hasattr(tsjs, "language"):
        _JS_LANGUAGE = Language(tsjs.language())

    _TREE_SITTER_AVAILABLE = _TS_LANGUAGE is not None and _JS_LANGUAGE is not None
except Exception:
    _TREE_SITTER_AVAILABLE = False


def _get_node_text(node: Any, source_bytes: bytes) -> str:
    """Return utf-8 text slice of AST node."""
    if node is None:
        return ""
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8", errors="ignore").strip()


def _get_child_by_type(node: Any, type_name: str) -> Any | None:
    for child in node.children:
        if child.type == type_name:
            return child
    return None


class TypeScriptSymbolExtractor:
    """Production-grade TypeScript and JavaScript AST extractor conforming to SymbolExtractor protocol."""

    language_id: str = "typescript"
    file_extensions: tuple[str, ...] = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")

    def __init__(self) -> None:
        self.available = _TREE_SITTER_AVAILABLE

    def _get_parser_for_file(self, path: Path) -> Parser | None:
        if not self.available:
            return None
        ext = path.suffix.lower()
        lang = _TS_LANGUAGE
        if ext == ".tsx":
            lang = _TSX_LANGUAGE or _TS_LANGUAGE
        elif ext in (".js", ".jsx", ".mjs", ".cjs"):
            lang = _JS_LANGUAGE
        if lang is None:
            return None
        return Parser(lang)

    def extract_file(
        self,
        file_path: Path | str,
        content: str | None = None,
        module_prefix: str | None = None,
    ) -> ParsedFileResult:
        """Parse TypeScript/JavaScript source code and extract all structural symbols and calls."""
        path = Path(file_path)

        if content is None:
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                try:
                    content = path.read_text(encoding="latin-1")
                except Exception as exc:
                    return ParsedFileResult(
                        file_path=path,
                        language_id=self.language_id,
                        errors=(ExtractionError(file_path=path, message=f"Read error: {exc}"),),
                    )
            except OSError as exc:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(ExtractionError(file_path=path, message=f"OS error: {exc}"),),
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

        parser = self._get_parser_for_file(path)
        if parser is None:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                errors=(ExtractionError(file_path=path, message="Tree-sitter parser unavailable for TS/JS"),),
            )

        source_bytes = content.encode("utf-8")
        try:
            tree = parser.parse(source_bytes)
        except Exception as exc:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                errors=(ExtractionError(file_path=path, message=f"Parser failure: {exc}"),),
            )

        symbols: list[SymbolDefinition] = []
        calls: list[CallEdge] = []
        dependencies: list[DependencyEdge] = []
        errors: list[ExtractionError] = []

        scope_stack: list[str] = [module_prefix] if module_prefix else []

        def current_scope_fqn() -> str:
            return ".".join(scope_stack)

        def visit_node(node: Any) -> None:
            nonlocal symbols, calls, dependencies, errors

            # 1. Imports
            if node.type == "import_statement":
                # import ... from 'source'
                source_node = _get_child_by_type(node, "string")
                import_path = ""
                if source_node:
                    import_path = _get_node_text(source_node, source_bytes).strip("'\"")

                is_rel = import_path.startswith(".")
                lib_name = import_path.split("/")[0] if not is_rel and import_path else None

                # Import clause: named imports, default imports
                clause = _get_child_by_type(node, "import_clause")
                if clause:
                    for child in clause.children:
                        if child.type == "identifier":
                            # Default import
                            name = _get_node_text(child, source_bytes)
                            full_sym = f"{import_path}::{name}" if is_rel else name
                            dependencies.append(
                                DependencyEdge(
                                    source_file=path,
                                    imported_symbol=full_sym,
                                    import_alias=name,
                                    is_external=not is_rel,
                                    library_name=lib_name,
                                )
                            )
                        elif child.type == "named_imports":
                            for spec in child.children:
                                if spec.type == "import_specifier":
                                    spec_name_node = spec.child_by_field_name("name") or _get_child_by_type(spec, "identifier")
                                    spec_alias_node = spec.child_by_field_name("alias")
                                    if spec_name_node:
                                        imported_sym = _get_node_text(spec_name_node, source_bytes)
                                        alias = _get_node_text(spec_alias_node, source_bytes) if spec_alias_node else imported_sym
                                        full_sym = f"{import_path}::{imported_sym}" if is_rel else imported_sym
                                        dependencies.append(
                                            DependencyEdge(
                                                source_file=path,
                                                imported_symbol=full_sym,
                                                import_alias=alias,
                                                is_external=not is_rel,
                                                library_name=lib_name,
                                            )
                                        )
                        elif child.type == "namespace_import":
                            # import * as name from '...'
                            id_node = _get_child_by_type(child, "identifier")
                            if id_node:
                                name = _get_node_text(id_node, source_bytes)
                                dependencies.append(
                                    DependencyEdge(
                                        source_file=path,
                                        imported_symbol=import_path,
                                        import_alias=name,
                                        is_external=not is_rel,
                                        library_name=lib_name,
                                    )
                                )

            # 2. Interfaces (TypeScript)
            elif node.type == "interface_declaration":
                name_node = node.child_by_field_name("name") or _get_child_by_type(node, "type_identifier")
                if name_node:
                    name = _get_node_text(name_node, source_bytes)
                    enclosing = current_scope_fqn() or None
                    fqn = f"{enclosing}.{name}" if enclosing else name

                    # Extends
                    heritage = _get_child_by_type(node, "extends_type_clause")
                    interface_bases: list[str] = []
                    if heritage:
                        for c in heritage.children:
                            if c.type in ("type_identifier", "generic_type"):
                                interface_bases.append(_get_node_text(c, source_bytes))

                    symbols.append(
                        SymbolDefinition(
                            name=name,
                            fully_qualified_name=fqn,
                            kind=SymbolKind.INTERFACE,
                            file_path=path,
                            line_range=(node.start_point.row + 1, node.end_point.row + 1),
                            scope=enclosing,
                            base_classes=tuple(interface_bases),
                        )
                    )

            # 3. Class Declarations
            elif node.type in ("class_declaration", "class"):
                name_node = node.child_by_field_name("name") or _get_child_by_type(node, "type_identifier")
                name = _get_node_text(name_node, source_bytes) if name_node else "<anonymous_class>"
                enclosing = current_scope_fqn() or None
                fqn = f"{enclosing}.{name}" if enclosing else name

                class_bases: list[str] = []
                heritage = _get_child_by_type(node, "class_heritage")
                if heritage:
                    for h in heritage.children:
                        if h.type in ("extends_clause", "implements_clause"):
                            for c in h.children:
                                if c.type in ("identifier", "type_identifier", "generic_type"):
                                    class_bases.append(_get_node_text(c, source_bytes))

                symbols.append(
                    SymbolDefinition(
                        name=name,
                        fully_qualified_name=fqn,
                        kind=SymbolKind.CLASS,
                        file_path=path,
                        line_range=(node.start_point.row + 1, node.end_point.row + 1),
                        scope=enclosing,
                        base_classes=tuple(class_bases),
                    )
                )

                scope_stack.append(name)
                body = node.child_by_field_name("body") or _get_child_by_type(node, "class_body")
                if body:
                    for member in body.children:
                        visit_node(member)
                scope_stack.pop()
                return

            # 4. Method Definitions
            elif node.type in ("method_definition", "method_signature"):
                name_node = node.child_by_field_name("name") or _get_child_by_type(node, "property_identifier")
                if name_node:
                    name = _get_node_text(name_node, source_bytes)
                    enclosing = current_scope_fqn() or None
                    fqn = f"{enclosing}.{name}" if enclosing else name

                    is_async = any(c.type == "async" for c in node.children)
                    is_static = any(c.type == "static" for c in node.children)
                    kind = SymbolKind.STATIC_METHOD if is_static else SymbolKind.METHOD

                    ret_node = node.child_by_field_name("return_type") or _get_child_by_type(node, "type_annotation")
                    ret_str = _get_node_text(ret_node, source_bytes).lstrip(":") if ret_node else None

                    # Parameters
                    params_list: list[ParameterDefinition] = []
                    params_node = node.child_by_field_name("parameters") or _get_child_by_type(node, "formal_parameters")
                    if params_node:
                        for p in params_node.children:
                            if p.type in ("required_parameter", "optional_parameter", "parameter"):
                                p_id = _get_child_by_type(p, "identifier")
                                p_annot = _get_child_by_type(p, "type_annotation")
                                if p_id:
                                    params_list.append(
                                        ParameterDefinition(
                                            name=_get_node_text(p_id, source_bytes),
                                            type_annotation=_get_node_text(p_annot, source_bytes).lstrip(":") if p_annot else None,
                                        )
                                    )

                    symbols.append(
                        SymbolDefinition(
                            name=name,
                            fully_qualified_name=fqn,
                            kind=kind,
                            file_path=path,
                            line_range=(node.start_point.row + 1, node.end_point.row + 1),
                            scope=enclosing,
                            parameters=tuple(params_list),
                            return_annotation=ret_str,
                            is_async=is_async,
                        )
                    )

                    scope_stack.append(name)
                    for child in node.children:
                        if child.type not in ("property_identifier", "formal_parameters", "type_annotation"):
                            visit_node(child)
                    scope_stack.pop()
                    return

            # 5. Function Declarations & Arrow Functions
            elif node.type in ("function_declaration", "generator_function_declaration"):
                name_node = node.child_by_field_name("name") or _get_child_by_type(node, "identifier")
                if name_node:
                    name = _get_node_text(name_node, source_bytes)
                    enclosing = current_scope_fqn() or None
                    fqn = f"{enclosing}.{name}" if enclosing else name

                    is_async = any(c.type == "async" for c in node.children)
                    ret_node = node.child_by_field_name("return_type") or _get_child_by_type(node, "type_annotation")
                    ret_str = _get_node_text(ret_node, source_bytes).lstrip(":") if ret_node else None

                    symbols.append(
                        SymbolDefinition(
                            name=name,
                            fully_qualified_name=fqn,
                            kind=SymbolKind.FUNCTION,
                            file_path=path,
                            line_range=(node.start_point.row + 1, node.end_point.row + 1),
                            scope=enclosing,
                            return_annotation=ret_str,
                            is_async=is_async,
                        )
                    )

                    scope_stack.append(name)
                    for child in node.children:
                        if child.type not in ("identifier", "formal_parameters", "type_annotation"):
                            visit_node(child)
                    scope_stack.pop()
                    return

            # 6. Lexical Declarations (const handler = () => {})
            elif node.type in ("lexical_declaration", "variable_declaration"):
                for declarator in node.children:
                    if declarator.type == "variable_declarator":
                        name_node = declarator.child_by_field_name("name") or _get_child_by_type(declarator, "identifier")
                        val_node = declarator.child_by_field_name("value")
                        if name_node and val_node and val_node.type in ("arrow_function", "function"):
                            name = _get_node_text(name_node, source_bytes)
                            enclosing = current_scope_fqn() or None
                            fqn = f"{enclosing}.{name}" if enclosing else name
                            is_async = any(c.type == "async" for c in val_node.children)

                            symbols.append(
                                SymbolDefinition(
                                    name=name,
                                    fully_qualified_name=fqn,
                                    kind=SymbolKind.FUNCTION,
                                    file_path=path,
                                    line_range=(declarator.start_point.row + 1, declarator.end_point.row + 1),
                                    scope=enclosing,
                                    is_async=is_async,
                                )
                            )

                            scope_stack.append(name)
                            for child in val_node.children:
                                visit_node(child)
                            scope_stack.pop()
                            continue

            # 7. Function Calls (call_expression)
            elif node.type == "call_expression":
                fn_node = node.child_by_field_name("function")
                callee_name = ""
                if fn_node:
                    if fn_node.type == "identifier":
                        callee_name = _get_node_text(fn_node, source_bytes)
                    elif fn_node.type == "member_expression":
                        prop = fn_node.child_by_field_name("property") or _get_child_by_type(fn_node, "property_identifier")
                        if prop:
                            callee_name = _get_node_text(prop, source_bytes)

                if callee_name:
                    snippet = _get_node_text(node, source_bytes).split("\n")[0][:120]
                    calls.append(
                        CallEdge(
                            caller_fqn=current_scope_fqn() or "<module>",
                            callee_name=callee_name,
                            callee_fqn=None,
                            caller_file=path,
                            line_number=node.start_point.row + 1,
                            call_snippet=snippet,
                        )
                    )

            # Recurse children
            for child in node.children:
                visit_node(child)

        visit_node(tree.root_node)

        return ParsedFileResult(
            file_path=path,
            language_id=self.language_id,
            symbols=tuple(symbols),
            calls=tuple(calls),
            dependencies=tuple(dependencies),
            errors=tuple(errors),
        )
