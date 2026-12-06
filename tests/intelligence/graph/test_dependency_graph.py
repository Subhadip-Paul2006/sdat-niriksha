"""Tests for Project Dependency Graph."""

from pathlib import Path

from sdat.intelligence.graph.dependency_graph import DependencyGraph
from sdat.intelligence.models import DependencyEdge
from sdat.intelligence.resolution.module_resolver import ResolvedImport


def test_dependency_graph_chains_and_impact(tmp_path: Path):
    # Setup chain: a.py -> b.py -> c.py
    fa = tmp_path / "a.py"
    fb = tmp_path / "b.py"
    fc = tmp_path / "c.py"

    fa.write_text("import b\n", encoding="utf-8")
    fb.write_text("import c\n", encoding="utf-8")
    fc.write_text("x = 1\n", encoding="utf-8")

    dep_ab = DependencyEdge(source_file=fa, imported_symbol="b", target_file=fb)
    dep_bc = DependencyEdge(source_file=fb, imported_symbol="c", target_file=fc)

    res_ab = ResolvedImport(dependency=dep_ab, target_file=fb, target_symbol_fqn="b", target_symbol=None, is_internal=True)
    res_bc = ResolvedImport(dependency=dep_bc, target_file=fc, target_symbol_fqn="c", target_symbol=None, is_internal=True)

    graph = DependencyGraph()
    graph.add_dependency(res_ab)
    graph.add_dependency(res_bc)

    # Test upstream dependencies
    assert graph.get_upstream_dependencies(fa) == {fb}
    assert graph.get_upstream_dependencies(fb) == {fc}
    assert graph.get_upstream_dependencies(fc) == set()

    # Test downstream dependents
    assert graph.get_downstream_dependents(fc) == {fb}
    assert graph.get_downstream_dependents(fb) == {fa}

    # Test transitive impact: changing c affects b and a
    impact_c = graph.get_dependency_impact(fc)
    assert impact_c == {fb, fa}

    # Transitive dependencies of a: b and c
    trans_a = graph.get_transitive_dependencies(fa)
    assert trans_a == {fb, fc}


def test_dependency_graph_cycles_preservation(tmp_path: Path):
    # Setup circular import: mod1.py <-> mod2.py
    f1 = tmp_path / "mod1.py"
    f2 = tmp_path / "mod2.py"

    f1.write_text("import mod2\n", encoding="utf-8")
    f2.write_text("import mod1\n", encoding="utf-8")

    dep_12 = DependencyEdge(source_file=f1, imported_symbol="mod2", target_file=f2)
    dep_21 = DependencyEdge(source_file=f2, imported_symbol="mod1", target_file=f1)

    res_12 = ResolvedImport(dependency=dep_12, target_file=f2, target_symbol_fqn="mod2", target_symbol=None, is_internal=True)
    res_21 = ResolvedImport(dependency=dep_21, target_file=f1, target_symbol_fqn="mod1", target_symbol=None, is_internal=True)

    graph = DependencyGraph()
    graph.add_dependency(res_12)
    graph.add_dependency(res_21)

    # Tarjan cycles detection
    cycles = graph.find_cycles()
    assert len(cycles) == 1
    cycle_nodes = set(cycles[0])
    assert str(f1.resolve()) in cycle_nodes
    assert str(f2.resolve()) in cycle_nodes

    # Traversal should not loop indefinitely
    impact = graph.get_dependency_impact(f1)
    assert f2 in impact
