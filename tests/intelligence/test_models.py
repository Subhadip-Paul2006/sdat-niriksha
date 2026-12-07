"""Tests for intelligence core data models."""

from pathlib import Path

import pytest

from sdat.intelligence.models import (
    CallEdge,
    DependencyEdge,
    ExecutionFlowPath,
    ParameterDefinition,
    SymbolDefinition,
    SymbolKind,
)


def test_parameter_definition_immutability_and_serialization():
    p = ParameterDefinition(
        name="timeout",
        type_annotation="float | None",
        default_value="30.0",
        is_args=False,
        is_kwargs=False,
    )
    assert p.name == "timeout"
    assert p.type_annotation == "float | None"
    assert p.default_value == "30.0"

    # Immutability
    with pytest.raises((AttributeError, TypeError)):
        p.name = "other"  # type: ignore

    # Serialization roundtrip
    d = p.to_dict()
    p2 = ParameterDefinition.from_dict(d)
    assert p == p2


def test_symbol_definition_properties_and_serialization(tmp_path: Path):
    file_path = tmp_path / "service.py"
    param = ParameterDefinition(name="self")
    sym = SymbolDefinition(
        name="fetch_data",
        fully_qualified_name="app.service.DataService.fetch_data",
        kind=SymbolKind.METHOD,
        file_path=file_path,
        line_range=(10, 25),
        scope="app.service.DataService",
        docstring="Fetch remote telemetry data.",
        parameters=(param,),
        return_annotation="dict[str, Any]",
        decorators=("@retry(attempts=3)",),
        base_classes=(),
        is_async=True,
        is_nested=False,
    )

    assert sym.name == "fetch_data"
    assert sym.kind == SymbolKind.METHOD
    assert sym.is_async is True
    assert sym.line_range == (10, 25)

    # Immutability
    with pytest.raises((AttributeError, TypeError)):
        sym.name = "new_name"  # type: ignore

    # Serialization roundtrip
    d = sym.to_dict()
    sym2 = SymbolDefinition.from_dict(d)
    assert sym == sym2
    assert sym2.file_path == file_path
    assert sym2.parameters[0].name == "self"


def test_call_edge_properties_and_serialization(tmp_path: Path):
    cfile = tmp_path / "caller.py"
    tfile = tmp_path / "target.py"
    edge = CallEdge(
        caller_fqn="app.caller.run",
        callee_name="get_client",
        callee_fqn="app.target.get_client",
        caller_file=cfile,
        line_number=42,
        target_file=tfile,
        is_external=False,
        call_snippet="client = get_client()",
    )

    assert edge.caller_fqn == "app.caller.run"
    assert edge.line_number == 42
    assert edge.callee_fqn == "app.target.get_client"

    # Immutability
    with pytest.raises((AttributeError, TypeError)):
        edge.line_number = 43  # type: ignore

    d = edge.to_dict()
    edge2 = CallEdge.from_dict(d)
    assert edge == edge2


def test_dependency_edge_properties_and_serialization(tmp_path: Path):
    sfile = tmp_path / "main.py"
    tfile = tmp_path / "utils.py"
    dep = DependencyEdge(
        source_file=sfile,
        imported_symbol="utils.helper",
        target_file=tfile,
        import_alias="hlp",
        is_external=False,
        library_name=None,
    )

    assert dep.imported_symbol == "utils.helper"
    assert dep.import_alias == "hlp"
    assert dep.is_external is False

    d = dep.to_dict()
    dep2 = DependencyEdge.from_dict(d)
    assert dep == dep2


def test_execution_flow_path_properties_and_serialization(tmp_path: Path):
    f1 = tmp_path / "router.py"
    f2 = tmp_path / "service.py"
    path = ExecutionFlowPath(
        entrypoint_fqn="app.router.get_user",
        entrypoint_type="http_route",
        call_stack=("app.router.get_user", "app.service.UserService.find"),
        touched_files=(f1, f2),
        data_stores_accessed=("postgres", "redis"),
    )

    assert path.entrypoint_fqn == "app.router.get_user"
    assert len(path.call_stack) == 2
    assert len(path.touched_files) == 2

    d = path.to_dict()
    path2 = ExecutionFlowPath.from_dict(d)
    assert path == path2
