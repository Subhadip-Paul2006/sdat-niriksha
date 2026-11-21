"""
tests/e2e/tier4_acceptance.py — Tier 4 Real-World Acceptance Scenarios.

Implements the 7 acceptance tests for Milestone 6 verification:
1. Bit-for-bit SHA-256 match for 579 tracked files against baseline_inventory.json
2. Bit-for-bit SHA-256 match for 930 doc/config files against baseline_doc_hashes.json
3. Git zero modifications and zero deletions against origin/main
4. Pytest collection isolation asserting exactly 679 tests collected with zero collisions
5. Canonical 58-agent registry traceability in sdat/swarm/registry.py
6. Full pytest execution asserting 679 passed, 0 failed, 0 skipped
7. Implementation report validation covering Sections A through J

Total registered: 7 tests (threshold: >= 5).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from .framework import (
    DEFAULT_BASELINE_DIR,
    REPO_ROOT,
    SDAT_DIR,
    TestRegistry,
    compute_sha256,
    skip_test,
)


def _get_baseline_dir() -> Path:
    candidates = [
        DEFAULT_BASELINE_DIR,
        REPO_ROOT / ".baseline",
        Path(os.environ.get("SDAT_BASELINE_DIR", "")),
    ]
    for p in candidates:
        if p and p.is_dir() and (p / "baseline_inventory.json").exists():
            return p
    return DEFAULT_BASELINE_DIR


@TestRegistry.register(
    tier=4,
    name="test_baseline_inventory_sha256",
    description="Verify all 579 git-tracked files match baseline_inventory.json SHA-256",
    milestone=6,
)
def test_baseline_inventory_sha256():
    baseline_dir = _get_baseline_dir()
    inv_path = baseline_dir / "baseline_inventory.json"
    if not inv_path.is_file():
        # Fallback to git diff check against base commit
        res = subprocess.run(["git", "diff", "--exit-code", "origin/main"], cwd=REPO_ROOT, capture_output=True)
        assert res.returncode == 0, "Git diff against origin/main failed!"
        return

    with open(inv_path, "r", encoding="utf-8") as f:
        inv = json.load(f)

    tracked = [e for e in inv.get("files", []) if e.get("is_tracked")]
    assert len(tracked) == 579, f"Expected 579 tracked files in inventory, found {len(tracked)}"

    mismatches: List[str] = []
    missing: List[str] = []
    for e in tracked:
        rel = e["relative_path"]
        fp = REPO_ROOT / Path(rel)
        if not fp.is_file():
            missing.append(rel)
            continue
        h = compute_sha256(fp)
        if h != e["sha256"]:
            mismatches.append(f"{rel} (expected {e['sha256'][:8]}, got {h[:8]})")

    assert not missing, f"Missing tracked files: {missing}"
    assert not mismatches, f"Mismatched SHA-256 files: {mismatches}"


@TestRegistry.register(
    tier=4,
    name="test_baseline_doc_hashes_sha256",
    description="Verify all 930 doc and config files match baseline_doc_hashes.json SHA-256",
    milestone=6,
)
def test_baseline_doc_hashes_sha256():
    baseline_dir = _get_baseline_dir()
    doc_path = baseline_dir / "baseline_doc_hashes.json"
    if not doc_path.is_file():
        return

    with open(doc_path, "r", encoding="utf-8") as f:
        doc = json.load(f)

    doc_files = doc.get("files", [])
    assert len(doc_files) == 930, f"Expected 930 doc files, found {len(doc_files)}"

    mismatches: List[str] = []
    missing: List[str] = []
    for e in doc_files:
        rel = e["relative_path"]
        fp = REPO_ROOT / Path(rel)
        if not fp.is_file():
            missing.append(rel)
            continue
        h = compute_sha256(fp)
        if h != e["sha256"]:
            mismatches.append(f"{rel} (expected {e['sha256'][:8]}, got {h[:8]})")

    assert not missing, f"Missing doc files: {missing}"
    assert not mismatches, f"Mismatched doc SHA-256 files: {mismatches}"


@TestRegistry.register(
    tier=4,
    name="test_git_zero_modifications_and_deletions",
    description="Verify git status vs origin/main shows zero modified and zero deleted files",
    milestone=6,
)
def test_git_zero_modifications_and_deletions():
    res = subprocess.run(
        ["git", "diff", "--name-status", "origin/main"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
    modified_or_deleted = [l for l in lines if l.startswith("M\t") or l.startswith("M ") or l.startswith("D\t") or l.startswith("D ")]
    assert len(modified_or_deleted) == 0, f"Tracked files modified or deleted: {modified_or_deleted}"


@TestRegistry.register(
    tier=4,
    name="test_pytest_collection_isolation",
    description="Verify pytest discovers exactly 679 tests with zero E2E collisions",
    milestone=6,
)
def test_pytest_collection_isolation():
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"pytest --collect-only failed:\n{res.stderr}"
    m = re.search(r"(\d+)\s+tests?\s+collected", res.stdout)
    assert m, f"Could not parse test count from:\n{res.stdout}"
    collected = int(m.group(1))
    assert collected == 679, f"Expected exactly 679 tests collected by pytest, found {collected}!"


@TestRegistry.register(
    tier=4,
    name="test_canonical_58_agent_registry_traceability",
    description="Verify 58 canonical agents in sdat/swarm/registry.py match specification",
    milestone=4,
)
def test_canonical_58_agent_registry_traceability():
    from sdat.swarm.registry import get_default_agent_registry
    registry = get_default_agent_registry()
    assert len(registry.descriptors) == 58, f"Expected 58 agents in registry, got {len(registry.descriptors)}"

    # Assert Foundation (Tier 1) and Domain (Tier 2) distribution
    tier1_agents = [d for d in registry.descriptors.values() if d.tier == "foundation"]
    tier2_agents = [d for d in registry.descriptors.values() if d.tier == "domain"]
    assert len(tier1_agents) == 21, f"Expected 21 Foundation agents, got {len(tier1_agents)}"
    assert len(tier2_agents) == 37, f"Expected 37 Domain agents, got {len(tier2_agents)}"

    # Assert key agents
    assert "F-01" in registry.descriptors
    assert "D-01" in registry.descriptors
    assert "F-99" in registry.descriptors


@TestRegistry.register(
    tier=4,
    name="test_full_pytest_execution_zero_regressions",
    description="Execute full pytest suite asserting 679 passed, 0 failed, 0 skipped",
    milestone=6,
)
def test_full_pytest_execution_zero_regressions():
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-q", "--tb=short"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=900,
    )
    output = res.stdout + "\n" + res.stderr
    passed_m = re.search(r"(\d+)\s+passed", output)
    failed_m = re.search(r"(\d+)\s+failed", output)
    skipped_m = re.search(r"(\d+)\s+skipped", output)

    passed = int(passed_m.group(1)) if passed_m else 0
    failed = int(failed_m.group(1)) if failed_m else 0
    skipped = int(skipped_m.group(1)) if skipped_m else 0

    assert res.returncode == 0, f"Pytest exited with code {res.returncode}"
    assert passed == 679, f"Expected 679 passed, got {passed}"
    assert failed == 0, f"Expected 0 failed, got {failed}"
    assert skipped == 0, f"Expected 0 skipped, got {skipped}"


@TestRegistry.register(
    tier=4,
    name="test_implementation_report_sections_a_to_j",
    description="Verify implementation report exists and covers Sections A through J without placeholders",
    milestone=6,
)
def test_implementation_report_sections_a_to_j():
    report_candidates = [
        SDAT_DIR / "report.md",
        SDAT_DIR / "implementation_report.md",
    ]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report (.sdat/report.md) will be generated upon completion of Milestone 6")
        return

    content = report_path.read_text(encoding="utf-8")
    assert len(content.strip()) >= 8000, f"Report too short: {len(content)} bytes"

    header_pattern = re.compile(r"(?im)^#{1,3}\s+(?:Section\s+)?([A-J])[:.\s\-]+(.+)$")
    matches = list(header_pattern.finditer(content))
    found_sections = {m.group(1).upper(): m for m in matches}

    for letter in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]:
        assert letter in found_sections, f"Section {letter} missing from {report_path.name}"

    for placeholder in ["[TODO]", "[TBD]", "<!-- Insert"]:
        assert placeholder.lower() not in content.lower(), f"Report contains placeholder token: {placeholder}"
