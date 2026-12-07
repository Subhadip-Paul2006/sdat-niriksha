"""Tests for Project Call Graph."""

from pathlib import Path

from sdat.intelligence.graph.call_graph import CallGraph
from sdat.intelligence.models import CallEdge
from sdat.intelligence.resolution.call_resolver import CallResolutionStatus, ResolvedCall


def test_call_graph_construction_and_paths(tmp_path: Path):
    f = tmp_path / "app.py"
    # Call chain: entry -> handler -> query_db
    call1 = CallEdge(caller_fqn="app.entry", callee_name="handler", callee_fqn="app.handler", caller_file=f, line_number=10)
    call2 = CallEdge(caller_fqn="app.handler", callee_name="query_db", callee_fqn="app.query_db", caller_file=f, line_number=20)

    res1 = ResolvedCall(call=call1, status=CallResolutionStatus.RESOLVED_LOCAL, target_fqn="app.handler")
    res2 = ResolvedCall(call=call2, status=CallResolutionStatus.RESOLVED_LOCAL, target_fqn="app.query_db")

    graph = CallGraph()
    graph.add_call(res1)
    graph.add_call(res2)

    # Check callers and callees
    callees_entry = [c.identifier for c in graph.get_callees("app.entry")]
    assert callees_entry == ["app.handler"]

    callers_db = [c.identifier for c in graph.get_callers("app.query_db")]
    assert callers_db == ["app.handler"]

    # Trace paths
    paths = graph.trace_paths("app.entry")
    assert len(paths) == 1
    assert paths[0] == ("app.entry", "app.handler", "app.query_db")


def test_recursive_call_handling(tmp_path: Path):
    f = tmp_path / "fact.py"
    # Recursive function: factorial -> factorial
    call = CallEdge(caller_fqn="fact.factorial", callee_name="factorial", callee_fqn="fact.factorial", caller_file=f, line_number=5)
    res = ResolvedCall(call=call, status=CallResolutionStatus.RESOLVED_LOCAL, target_fqn="fact.factorial")

    graph = CallGraph()
    graph.add_call(res)

    # Must terminate without infinite recursion
    paths = graph.trace_paths("fact.factorial", max_depth=5)
    assert len(paths) == 1
    assert paths[0] == ("fact.factorial", "fact.factorial")
