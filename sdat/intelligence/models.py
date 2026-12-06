"""Core data models for the SDAT Project Intelligence Engine.

These models define strongly typed, immutable representations for:
- Source symbols (modules, classes, methods, functions, interfaces, variables)
- Cross-file call and dependency relationships
- Execution flow paths

Invariants:
1. Immutability: frozen dataclasses with slots where appropriate.
2. Concept-Agnostic: captures structural and behavioral facts without premature architectural verdicts.
3. Compatibility: Python 3.10-3.13 compliant.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Mapping


class SymbolKind(str, Enum):
    """Categorization of source code symbols."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    STATIC_METHOD = "static_method"
    CLASS_METHOD = "class_method"
    INTERFACE = "interface"
    VARIABLE = "variable"


class ScopeType(str, Enum):
    """Structural scope enclosing a symbol or call site."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    ASYNC_FUNCTION = "async_function"
    ASYNC_METHOD = "async_method"


@dataclass(frozen=True, slots=True)
class ParameterDefinition:
    """A parameter declared on a function or method signature."""

    name: str
    type_annotation: str | None = None
    default_value: str | None = None
    is_args: bool = False
    is_kwargs: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type_annotation": self.type_annotation,
            "default_value": self.default_value,
            "is_args": self.is_args,
            "is_kwargs": self.is_kwargs,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParameterDefinition:
        return cls(
            name=str(data["name"]),
            type_annotation=data.get("type_annotation"),
            default_value=data.get("default_value"),
            is_args=bool(data.get("is_args", False)),
            is_kwargs=bool(data.get("is_kwargs", False)),
        )


@dataclass(frozen=True, slots=True)
class SymbolDefinition:
    """A strongly typed, immutable declaration of a source code symbol.

    Captures lexical and structural properties extracted from AST.
    """

    name: str
    fully_qualified_name: str
    kind: SymbolKind
    file_path: Path
    line_range: tuple[int, int]
    scope: str | None = None
    docstring: str | None = None
    parameters: tuple[ParameterDefinition, ...] = field(default_factory=tuple)
    return_annotation: str | None = None
    decorators: tuple[str, ...] = field(default_factory=tuple)
    base_classes: tuple[str, ...] = field(default_factory=tuple)
    is_async: bool = False
    is_nested: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.kind, SymbolKind):
            object.__setattr__(self, "kind", SymbolKind(self.kind))
        if not isinstance(self.file_path, Path):
            object.__setattr__(self, "file_path", Path(self.file_path))
        if isinstance(self.line_range, list):
            object.__setattr__(self, "line_range", tuple(self.line_range))
        if isinstance(self.parameters, list):
            object.__setattr__(self, "parameters", tuple(self.parameters))
        if isinstance(self.decorators, list):
            object.__setattr__(self, "decorators", tuple(self.decorators))
        if isinstance(self.base_classes, list):
            object.__setattr__(self, "base_classes", tuple(self.base_classes))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "fully_qualified_name": self.fully_qualified_name,
            "kind": self.kind.value,
            "file_path": str(self.file_path),
            "line_range": list(self.line_range),
            "scope": self.scope,
            "docstring": self.docstring,
            "parameters": [p.to_dict() for p in self.parameters],
            "return_annotation": self.return_annotation,
            "decorators": list(self.decorators),
            "base_classes": list(self.base_classes),
            "is_async": self.is_async,
            "is_nested": self.is_nested,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SymbolDefinition:
        params_data = data.get("parameters", ())
        params = tuple(ParameterDefinition.from_dict(p) for p in params_data)
        line_range = data.get("line_range", (1, 1))
        return cls(
            name=str(data["name"]),
            fully_qualified_name=str(data["fully_qualified_name"]),
            kind=SymbolKind(data["kind"]),
            file_path=Path(data["file_path"]),
            line_range=(int(line_range[0]), int(line_range[1])),
            scope=data.get("scope"),
            docstring=data.get("docstring"),
            parameters=params,
            return_annotation=data.get("return_annotation"),
            decorators=tuple(data.get("decorators", ())),
            base_classes=tuple(data.get("base_classes", ())),
            is_async=bool(data.get("is_async", False)),
            is_nested=bool(data.get("is_nested", False)),
        )


@dataclass(frozen=True, slots=True)
class CallEdge:
    """A directed invocation relationship from a caller site to a callee symbol."""

    caller_fqn: str
    callee_name: str
    callee_fqn: str | None
    caller_file: Path
    line_number: int
    target_file: Path | None = None
    is_external: bool = False
    call_snippet: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.caller_file, Path):
            object.__setattr__(self, "caller_file", Path(self.caller_file))
        if self.target_file is not None and not isinstance(self.target_file, Path):
            object.__setattr__(self, "target_file", Path(self.target_file))

    def to_dict(self) -> dict[str, Any]:
        return {
            "caller_fqn": self.caller_fqn,
            "callee_name": self.callee_name,
            "callee_fqn": self.callee_fqn,
            "caller_file": str(self.caller_file),
            "line_number": self.line_number,
            "target_file": str(self.target_file) if self.target_file else None,
            "is_external": self.is_external,
            "call_snippet": self.call_snippet,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CallEdge:
        tgt = data.get("target_file")
        return cls(
            caller_fqn=str(data["caller_fqn"]),
            callee_name=str(data["callee_name"]),
            callee_fqn=data.get("callee_fqn"),
            caller_file=Path(data["caller_file"]),
            line_number=int(data["line_number"]),
            target_file=Path(tgt) if tgt else None,
            is_external=bool(data.get("is_external", False)),
            call_snippet=str(data.get("call_snippet", "")),
        )


@dataclass(frozen=True, slots=True)
class DependencyEdge:
    """A directed import/dependency between modules or files."""

    source_file: Path
    imported_symbol: str
    target_file: Path | None = None
    import_alias: str | None = None
    is_external: bool = False
    library_name: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source_file, Path):
            object.__setattr__(self, "source_file", Path(self.source_file))
        if self.target_file is not None and not isinstance(self.target_file, Path):
            object.__setattr__(self, "target_file", Path(self.target_file))

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_file": str(self.source_file),
            "imported_symbol": self.imported_symbol,
            "target_file": str(self.target_file) if self.target_file else None,
            "import_alias": self.import_alias,
            "is_external": self.is_external,
            "library_name": self.library_name,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DependencyEdge:
        tgt = data.get("target_file")
        return cls(
            source_file=Path(data["source_file"]),
            imported_symbol=str(data["imported_symbol"]),
            target_file=Path(tgt) if tgt else None,
            import_alias=data.get("import_alias"),
            is_external=bool(data.get("is_external", False)),
            library_name=data.get("library_name"),
        )


@dataclass(frozen=True, slots=True)
class ExecutionFlowPath:
    """An end-to-end traced invocation sequence from entrypoint to sink."""

    entrypoint_fqn: str
    entrypoint_type: str
    call_stack: tuple[str, ...] = field(default_factory=tuple)
    touched_files: tuple[Path, ...] = field(default_factory=tuple)
    data_stores_accessed: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if isinstance(self.call_stack, list):
            object.__setattr__(self, "call_stack", tuple(self.call_stack))
        if isinstance(self.touched_files, list):
            object.__setattr__(
                self, "touched_files", tuple(Path(p) for p in self.touched_files)
            )
        if isinstance(self.data_stores_accessed, list):
            object.__setattr__(
                self, "data_stores_accessed", tuple(self.data_stores_accessed)
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "entrypoint_fqn": self.entrypoint_fqn,
            "entrypoint_type": self.entrypoint_type,
            "call_stack": list(self.call_stack),
            "touched_files": [str(p) for p in self.touched_files],
            "data_stores_accessed": list(self.data_stores_accessed),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ExecutionFlowPath:
        return cls(
            entrypoint_fqn=str(data["entrypoint_fqn"]),
            entrypoint_type=str(data["entrypoint_type"]),
            call_stack=tuple(data.get("call_stack", ())),
            touched_files=tuple(Path(p) for p in data.get("touched_files", ())),
            data_stores_accessed=tuple(data.get("data_stores_accessed", ())),
        )
