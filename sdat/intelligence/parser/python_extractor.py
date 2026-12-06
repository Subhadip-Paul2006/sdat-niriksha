"""Deep Python AST Symbol, Call, and Dependency Extractor.

Conforms to the SymbolExtractor protocol.
Extracts:
- Module definitions
- Classes & nested classes
- Functions, async functions, methods, static methods, class methods, and nested functions
- Function parameters, default values, and type annotations
- Return type annotations
- Decorator chains
- Class inheritance hierarchies
- Docstrings
- Fully qualified names (FQN)
- Accurate line ranges
- Inter-procedural function calls
- Module and symbol dependencies
- Syntax/decoding error capture
"""

from __future__ import annotations

import ast
from pathlib import Path

from ..models import (
    CallEdge,
    DependencyEdge,
    ParameterDefinition,
    SymbolDefinition,
    SymbolKind,
)
from .base import ExtractionError, ParsedFileResult


def _annotation_to_str(node: ast.AST | None) -> str | None:
    """Safely convert an AST annotation node into a string representation without evaluating."""
    if node is None:
        return None
    try:
        return ast.unparse(node).strip()
    except Exception:
        return None


def _decorator_to_str(node: ast.AST) -> str:
    """Safely convert an AST decorator node to its string representation."""
    try:
        return ast.unparse(node).strip()
    except Exception:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            val = getattr(node.value, "id", "")
            return f"{val}.{node.attr}" if val else node.attr
        elif isinstance(node, ast.Call):
            func_name = _decorator_to_str(node.func)
            return f"{func_name}(...)"
        return "<decorator>"


def _default_to_str(node: ast.AST | None) -> str | None:
    """Safely convert a default argument AST node to a string representation."""
    if node is None:
        return None
    try:
        return ast.unparse(node).strip()
    except Exception:
        return None


class _ScopeTracker:
    """Tracks nested lexical scopes during AST traversal."""

    def __init__(self, initial_scope: str | None = None) -> None:
        self.scopes: list[str] = [initial_scope] if initial_scope else []
        self.scope_kinds: list[str] = ["module"] if initial_scope else []

    @property
    def current_fqn(self) -> str:
        return ".".join(self.scopes)

    @property
    def current_scope_kind(self) -> str:
        return self.scope_kinds[-1] if self.scope_kinds else "module"

    def push(self, name: str, kind: str) -> None:
        self.scopes.append(name)
        self.scope_kinds.append(kind)

    def pop(self) -> None:
        if self.scopes:
            self.scopes.pop()
        if self.scope_kinds:
            self.scope_kinds.pop()


class _PythonASTVisitor(ast.NodeVisitor):
    """Walks Python AST extracting symbols, call edges, and dependencies."""

    def __init__(
        self,
        file_path: Path,
        source_lines: list[str],
        module_prefix: str | None = None,
    ) -> None:
        self.file_path = file_path
        self.source_lines = source_lines
        self.scope_tracker = _ScopeTracker(module_prefix)
        self.symbols: list[SymbolDefinition] = []
        self.calls: list[CallEdge] = []
        self.dependencies: list[DependencyEdge] = []
        self.class_depth: int = 0
        self.func_depth: int = 0

    def _get_snippet(self, start_line: int, end_line: int) -> str:
        if not self.source_lines:
            return ""
        s = max(0, start_line - 1)
        e = min(len(self.source_lines), end_line)
        return " ".join(line.strip() for line in self.source_lines[s:e])[:200]

    def _extract_parameters(self, args_node: ast.arguments) -> tuple[ParameterDefinition, ...]:
        params: list[ParameterDefinition] = []

        # Positional arguments with defaults
        # In Python AST, defaults align with the tail of args
        num_args = len(args_node.args)
        num_defaults = len(args_node.defaults)
        default_offset = num_args - num_defaults

        for idx, arg in enumerate(args_node.args):
            default_val = None
            if idx >= default_offset:
                def_node = args_node.defaults[idx - default_offset]
                default_val = _default_to_str(def_node)

            param = ParameterDefinition(
                name=arg.arg,
                type_annotation=_annotation_to_str(arg.annotation),
                default_value=default_val,
                is_args=False,
                is_kwargs=False,
            )
            params.append(param)

        # *args (vararg)
        if args_node.vararg:
            params.append(
                ParameterDefinition(
                    name=args_node.vararg.arg,
                    type_annotation=_annotation_to_str(args_node.vararg.annotation),
                    is_args=True,
                )
            )

        # Keyword-only arguments
        for idx, arg in enumerate(args_node.kwonlyargs):
            kw_default = None
            if idx < len(args_node.kw_defaults):
                kw_def_node = args_node.kw_defaults[idx]
                if kw_def_node is not None:
                    kw_default = _default_to_str(kw_def_node)
            params.append(
                ParameterDefinition(
                    name=arg.arg,
                    type_annotation=_annotation_to_str(arg.annotation),
                    default_value=kw_default,
                    is_args=False,
                    is_kwargs=False,
                )
            )

        # **kwargs (kwarg)
        if args_node.kwarg:
            params.append(
                ParameterDefinition(
                    name=args_node.kwarg.arg,
                    type_annotation=_annotation_to_str(args_node.kwarg.annotation),
                    is_kwargs=True,
                )
            )

        return tuple(params)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            base_mod = alias.name.split(".")[0]
            self.dependencies.append(
                DependencyEdge(
                    source_file=self.file_path,
                    imported_symbol=alias.name,
                    import_alias=alias.asname,
                    is_external=True,  # Resolved later in Phase 1.2
                    library_name=base_mod,
                )
            )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        mod = node.module or ""
        base_mod = mod.split(".")[0] if mod else ""
        is_rel = node.level is not None and node.level > 0
        dots = "." * (node.level or 0)
        prefix = f"{dots}{mod}" if dots else mod
        for alias in node.names:
            if prefix:
                full_sub = f"{prefix}.{alias.name}" if not prefix.endswith(".") else f"{prefix}{alias.name}"
            else:
                full_sub = alias.name
            self.dependencies.append(
                DependencyEdge(
                    source_file=self.file_path,
                    imported_symbol=full_sub,
                    import_alias=alias.asname,
                    is_external=not is_rel,
                    library_name=base_mod if not is_rel else None,
                )
            )
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        name = node.name
        enclosing_scope = self.scope_tracker.current_fqn or None
        is_nested = self.class_depth > 0 or self.func_depth > 0
        fqn = f"{enclosing_scope}.{name}" if enclosing_scope else name

        end_lineno = getattr(node, "end_lineno", node.lineno)
        docstring = ast.get_docstring(node)

        # Bases
        bases: list[str] = []
        for base in node.bases:
            base_str = _annotation_to_str(base)
            if base_str:
                bases.append(base_str)

        # Decorators
        decorators = tuple(_decorator_to_str(d) for d in node.decorator_list)

        symbol = SymbolDefinition(
            name=name,
            fully_qualified_name=fqn,
            kind=SymbolKind.CLASS,
            file_path=self.file_path,
            line_range=(node.lineno, end_lineno),
            scope=enclosing_scope,
            docstring=docstring,
            decorators=decorators,
            base_classes=tuple(bases),
            is_async=False,
            is_nested=is_nested,
        )
        self.symbols.append(symbol)

        # Recurse with updated scope
        self.scope_tracker.push(name, "class")
        self.class_depth += 1
        for child in node.body:
            self.visit(child)
        self.class_depth -= 1
        self.scope_tracker.pop()

    def _handle_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef, is_async: bool) -> None:
        name = node.name
        enclosing_scope = self.scope_tracker.current_fqn or None
        parent_kind = self.scope_tracker.current_scope_kind

        # Categorize SymbolKind
        decorators = tuple(_decorator_to_str(d) for d in node.decorator_list)
        is_nested = self.func_depth > 0 or (self.class_depth > 1)

        if parent_kind == "class":
            if any("staticmethod" in dec for dec in decorators):
                kind = SymbolKind.STATIC_METHOD
            elif any("classmethod" in dec for dec in decorators):
                kind = SymbolKind.CLASS_METHOD
            else:
                kind = SymbolKind.METHOD
        else:
            kind = SymbolKind.FUNCTION

        fqn = f"{enclosing_scope}.{name}" if enclosing_scope else name
        end_lineno = getattr(node, "end_lineno", node.lineno)
        docstring = ast.get_docstring(node)
        params = self._extract_parameters(node.args)
        return_annot = _annotation_to_str(node.returns)

        symbol = SymbolDefinition(
            name=name,
            fully_qualified_name=fqn,
            kind=kind,
            file_path=self.file_path,
            line_range=(node.lineno, end_lineno),
            scope=enclosing_scope,
            docstring=docstring,
            parameters=params,
            return_annotation=return_annot,
            decorators=decorators,
            is_async=is_async,
            is_nested=is_nested,
        )
        self.symbols.append(symbol)

        # Recurse with updated scope
        self.scope_tracker.push(name, "function")
        self.func_depth += 1
        for child in node.body:
            self.visit(child)
        self.func_depth -= 1
        self.scope_tracker.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function(node, is_async=True)

    def visit_Call(self, node: ast.Call) -> None:
        caller_fqn = self.scope_tracker.current_fqn or "<module>"
        callee_name = ""
        if isinstance(node.func, ast.Name):
            callee_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            callee_name = node.func.attr
        elif isinstance(node.func, ast.Call):
            callee_name = "<returned_callable>"

        end_lineno = getattr(node, "end_lineno", node.lineno)
        snippet = self._get_snippet(node.lineno, end_lineno)

        if callee_name:
            self.calls.append(
                CallEdge(
                    caller_fqn=caller_fqn,
                    callee_name=callee_name,
                    callee_fqn=None,  # Resolved in Phase 1.2
                    caller_file=self.file_path,
                    line_number=node.lineno,
                    target_file=None,
                    is_external=False,
                    call_snippet=snippet,
                )
            )

        self.generic_visit(node)


class PythonSymbolExtractor:
    """Production-grade Python AST symbol extractor conforming to SymbolExtractor protocol."""

    language_id: str = "python"
    file_extensions: tuple[str, ...] = (".py", ".pyi")

    def extract_file(
        self,
        file_path: Path | str,
        content: str | None = None,
        module_prefix: str | None = None,
    ) -> ParsedFileResult:
        """Parse Python source code and extract all structural symbols and calls."""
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
                        errors=(
                            ExtractionError(
                                file_path=path,
                                message=f"Failed to read file: {exc}",
                                severity="error",
                            ),
                        ),
                    )
            except OSError as exc:
                return ParsedFileResult(
                    file_path=path,
                    language_id=self.language_id,
                    errors=(
                        ExtractionError(
                            file_path=path,
                            message=f"OS read error: {exc}",
                            severity="error",
                        ),
                    ),
                )

        if not content.strip():
            # Cleanly handle empty files
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                symbols=(),
                calls=(),
                dependencies=(),
                errors=(),
            )

        try:
            tree = ast.parse(content, filename=str(path))
        except SyntaxError as exc:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                symbols=(),
                calls=(),
                dependencies=(),
                errors=(
                    ExtractionError(
                        file_path=path,
                        message=f"SyntaxError: {exc.msg}",
                        line_number=exc.lineno,
                        column_number=exc.offset,
                        severity="error",
                    ),
                ),
            )
        except Exception as exc:
            return ParsedFileResult(
                file_path=path,
                language_id=self.language_id,
                symbols=(),
                calls=(),
                dependencies=(),
                errors=(
                    ExtractionError(
                        file_path=path,
                        message=f"AST parsing exception: {exc}",
                        severity="error",
                    ),
                ),
            )

        source_lines = content.splitlines()
        visitor = _PythonASTVisitor(
            file_path=path,
            source_lines=source_lines,
            module_prefix=module_prefix,
        )
        visitor.visit(tree)

        return ParsedFileResult(
            file_path=path,
            language_id=self.language_id,
            symbols=tuple(visitor.symbols),
            calls=tuple(visitor.calls),
            dependencies=tuple(visitor.dependencies),
            errors=(),
        )
