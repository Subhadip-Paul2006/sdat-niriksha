"""
tests/e2e/tier4_acceptance.py — Tier 4 Real-World Acceptance Scenarios (SDAT v1.2).

Implements the 7 acceptance tests:
1. Bit-for-bit SHA-256 match for all baseline tracked files against baseline_manifest.json & Git objects
2. Bit-for-bit SHA-256 match for all baseline doc files against baseline_manifest.json & Git objects
3. Git working tree cleanliness relative to HEAD (zero staged/unstaged/deleted/renamed/untracked)
4. Pytest collection isolation against baseline_manifest.json test inventory
5. Canonical 58-agent registry traceability in sdat/swarm/registry.py
6. Full pytest execution with bounded configurable timeout (SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS)
7. Implementation report validation covering Sections A through J

Total registered: 7 tests (threshold: >= 5).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .framework import (
    REPO_ROOT,
    SDAT_DIR,
    TestRegistry,
    get_active_baseline_dir,
    load_baseline_manifest,
    resolve_baseline_dir,
    skip_test,
)

DEFAULT_FULL_PYTEST_TIMEOUT_SECONDS = 2400
MAX_FULL_PYTEST_TIMEOUT_SECONDS = 7200


def _get_baseline_dir() -> Path:
    return resolve_baseline_dir(get_active_baseline_dir())


def _verify_git_commit_and_ancestry(
    repo_root: Path,
    baseline_commit: str,
    main_anchor: str,
) -> None:
    for label, sha in (("baseline_commit", baseline_commit), ("original_main_anchor", main_anchor)):
        res = subprocess.run(
            ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"Recorded {label} {sha} does not exist in Git"

    anc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", main_anchor, baseline_commit],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert anc.returncode == 0, (
        f"original_main_anchor {main_anchor} is not an ancestor of baseline_commit {baseline_commit}"
    )


def _git_ls_tree_blobs(repo_root: Path, commit_sha: str) -> Dict[str, str]:
    res = subprocess.run(
        ["git", "ls-tree", "-r", "-z", commit_sha],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    blobs: Dict[str, str] = {}
    for record in res.stdout.decode("utf-8").split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        parts = meta.split()
        if parts[1] == "blob":
            blobs[path] = parts[2]
    return blobs


def _git_batch_sha256(repo_root: Path, blob_shas: List[str]) -> Dict[str, str]:
    """Hash a list of Git blob SHAs using a single `git cat-file --batch` invocation."""
    if not blob_shas:
        return {}
    unique_shas = sorted(set(blob_shas))
    proc = subprocess.Popen(
        ["git", "cat-file", "--batch"],
        cwd=repo_root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    payload = ("\n".join(unique_shas) + "\n").encode("utf-8")
    stdout, stderr = proc.communicate(input=payload)
    if proc.returncode != 0:
        raise RuntimeError(f"git cat-file --batch failed: {stderr.decode('utf-8', errors='replace')}")

    results: Dict[str, str] = {}
    pos = 0
    total_len = len(stdout)
    for expected_sha in unique_shas:
        nl = stdout.find(b"\n", pos)
        if nl == -1:
            raise RuntimeError(f"Unexpected EOF reading header for {expected_sha}")
        header = stdout[pos:nl].decode("utf-8")
        pos = nl + 1
        parts = header.split()
        if len(parts) < 3 or parts[1] == "missing":
            raise RuntimeError(f"Missing Git blob {expected_sha}: {header}")
        size = int(parts[2])
        blob_bytes = stdout[pos : pos + size]
        if len(blob_bytes) != size:
            raise RuntimeError(f"Truncated Git blob {expected_sha}: expected {size}, got {len(blob_bytes)}")
        results[expected_sha] = hashlib.sha256(blob_bytes).hexdigest()
        pos += size
        if pos < total_len and stdout[pos : pos + 1] == b"\n":
            pos += 1
    return results


def verify_baseline_inventory(
    repo_root: Path = REPO_ROOT,
    baseline_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    manifest = load_baseline_manifest(baseline_dir if baseline_dir is not None else get_active_baseline_dir())
    baseline_commit = manifest["baseline_commit"]
    main_anchor = manifest["original_main_anchor"]
    _verify_git_commit_and_ancestry(repo_root, baseline_commit, main_anchor)

    actual_blobs = _git_ls_tree_blobs(repo_root, baseline_commit)
    recorded_entries = manifest["tracked_files"]
    recorded_paths = [e["path"] for e in recorded_entries]

    assert len(recorded_entries) == manifest["tracked_file_count"], (
        f"tracked_file_count mismatch: {len(recorded_entries)} != {manifest['tracked_file_count']}"
    )
    assert len(set(recorded_paths)) == len(recorded_paths), "Duplicate paths in tracked_files"

    actual_path_set = set(actual_blobs.keys())
    recorded_path_set = set(recorded_paths)
    missing_from_manifest = sorted(actual_path_set - recorded_path_set)
    unexpected_in_manifest = sorted(recorded_path_set - actual_path_set)
    assert not missing_from_manifest, f"Paths missing from baseline manifest: {missing_from_manifest[:10]}"
    assert not unexpected_in_manifest, f"Unexpected paths in baseline manifest: {unexpected_in_manifest[:10]}"

    blob_hashes = _git_batch_sha256(repo_root, list(actual_blobs.values()))
    mismatches: List[str] = []
    for entry in recorded_entries:
        rel = entry["path"]
        expected_sha256 = entry["sha256"]
        actual_sha256 = blob_hashes[actual_blobs[rel]]
        if actual_sha256 != expected_sha256:
            mismatches.append(f"{rel} (manifest {expected_sha256[:8]}, git {actual_sha256[:8]})")

    assert not mismatches, f"Baseline tracked-file SHA-256 mismatches: {mismatches[:10]}"
    return manifest


def verify_baseline_doc_hashes(
    repo_root: Path = REPO_ROOT,
    baseline_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    manifest = load_baseline_manifest(baseline_dir if baseline_dir is not None else get_active_baseline_dir())
    baseline_commit = manifest["baseline_commit"]
    main_anchor = manifest["original_main_anchor"]
    _verify_git_commit_and_ancestry(repo_root, baseline_commit, main_anchor)

    policy = manifest.get("documentation_selection_policy", {})
    extensions = tuple(ext.lower() for ext in policy.get("extensions", [".md", ".mmd", ".cff"]))
    exact_names = set(policy.get("exact_filenames", ["LICENSE", "NOTICE"]))

    actual_blobs = _git_ls_tree_blobs(repo_root, baseline_commit)
    expected_doc_paths = {
        p for p in actual_blobs
        if Path(p).suffix.lower() in extensions or Path(p).name in exact_names
    }

    doc_entries = manifest["documentation_files"]
    recorded_doc_paths = {e["path"] for e in doc_entries}
    assert len(doc_entries) == manifest["documentation_file_count"], (
        f"documentation_file_count mismatch: {len(doc_entries)} != {manifest['documentation_file_count']}"
    )

    missing_docs = sorted(expected_doc_paths - recorded_doc_paths)
    extra_docs = sorted(recorded_doc_paths - expected_doc_paths)
    assert not missing_docs, f"Documentation files excluded from manifest: {missing_docs[:10]}"
    assert not extra_docs, f"Unexpected documentation files in manifest: {extra_docs[:10]}"

    blob_hashes = _git_batch_sha256(repo_root, [actual_blobs[p] for p in recorded_doc_paths])
    mismatches: List[str] = []
    for entry in doc_entries:
        rel = entry["path"]
        actual_sha256 = blob_hashes[actual_blobs[rel]]
        if actual_sha256 != entry["sha256"]:
            mismatches.append(f"{rel} (manifest {entry['sha256'][:8]}, git {actual_sha256[:8]})")

    assert not mismatches, f"Baseline documentation SHA-256 mismatches: {mismatches[:10]}"
    return manifest


def verify_git_working_tree_clean(repo_root: Path = REPO_ROOT) -> None:
    res = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "-uall"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    entries = [t for t in res.stdout.decode("utf-8", errors="replace").split("\0") if t]
    assert len(entries) == 0, f"Working tree is not clean relative to HEAD: {entries[:10]}"


def verify_pytest_collection_isolation(
    repo_root: Path = REPO_ROOT,
    baseline_dir: Optional[Path] = None,
) -> Tuple[int, List[str]]:
    manifest = load_baseline_manifest(baseline_dir if baseline_dir is not None else get_active_baseline_dir())
    pytest_base = manifest["pytest_baseline"]
    baseline_count = pytest_base["test_count"]
    baseline_test_files = list(pytest_base["test_files"])

    missing_test_files = [rel for rel in baseline_test_files if not (repo_root / rel).is_file()]
    assert not missing_test_files, f"Baseline test files missing from repository: {missing_test_files}"

    res = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "--collect-only", "-q"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"pytest --collect-only failed:\n{res.stderr}\n{res.stdout}"
    m = re.search(r"(\d+)\s+tests?\s+collected", res.stdout)
    assert m, f"Could not parse test count from:\n{res.stdout}"
    collected = int(m.group(1))

    collected_files = sorted(
        {
            line.split("::", 1)[0].replace("\\", "/")
            for line in res.stdout.splitlines()
            if "::" in line and not line.startswith("=")
        }
    )

    e2e_collisions = [f for f in collected_files if f.startswith("tests/e2e/")]
    assert not e2e_collisions, f"E2E test files collided with pytest collection: {e2e_collisions}"

    outside_tests = [f for f in collected_files if not f.startswith("tests/")]
    assert not outside_tests, f"Unexpected collection root outside tests/: {outside_tests}"

    assert collected >= baseline_count, (
        f"Collected test count ({collected}) is below v1.2 baseline ({baseline_count})!"
    )

    extra_files = sorted(set(collected_files) - set(baseline_test_files))
    if extra_files:
        ls_res = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "HEAD", "--", *extra_files],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
        )
        committed_extras = {line.strip().replace("\\", "/") for line in ls_res.stdout.splitlines() if line.strip()}
        uncommitted_extras = sorted(set(extra_files) - committed_extras)
        assert not uncommitted_extras, (
            f"Uncommitted/untracked test files collected by pytest: {uncommitted_extras}"
        )

    return collected, collected_files


def get_full_pytest_timeout_seconds(env: Optional[Mapping[str, str]] = None) -> int:
    env_map = env if env is not None else os.environ
    raw = env_map.get("SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS", "").strip()
    if not raw:
        return DEFAULT_FULL_PYTEST_TIMEOUT_SECONDS
    try:
        val = int(raw)
    except ValueError as exc:
        raise ValueError(
            f"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS must be an integer, got {raw!r}"
        ) from exc
    if val < 1 or val > MAX_FULL_PYTEST_TIMEOUT_SECONDS:
        raise ValueError(
            f"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS must be between 1 and "
            f"{MAX_FULL_PYTEST_TIMEOUT_SECONDS}, got {val}"
        )
    return val


def run_full_pytest_suite(
    repo_root: Path = REPO_ROOT,
    baseline_dir: Optional[Path] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    manifest = load_baseline_manifest(baseline_dir if baseline_dir is not None else get_active_baseline_dir())
    baseline_count = manifest["pytest_baseline"]["test_count"]
    timeout_seconds = get_full_pytest_timeout_seconds(env)

    proc_env = dict(os.environ if env is None else env)
    if proc_env.get("TERM", "").strip().lower() in ("", "dumb"):
        proc_env["TERM"] = "xterm-256color"

    started = time.monotonic()
    try:
        res = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "tests/", "-q", "--tb=short"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            env=proc_env,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - started
        raise AssertionError(
            f"Full pytest suite timed out after {elapsed:.2f}s (configured limit: {timeout_seconds}s)"
        ) from exc

    duration = time.monotonic() - started
    output = (res.stdout or "") + "\n" + (res.stderr or "")
    passed_m = re.search(r"(\d+)\s+passed", output)
    failed_m = re.search(r"(\d+)\s+failed", output)
    skipped_m = re.search(r"(\d+)\s+skipped", output)
    error_m = re.search(r"(\d+)\s+errors?", output)

    passed = int(passed_m.group(1)) if passed_m else 0
    failed = int(failed_m.group(1)) if failed_m else 0
    skipped = int(skipped_m.group(1)) if skipped_m else 0
    errors = int(error_m.group(1)) if error_m else 0

    assert res.returncode == 0, (
        f"Pytest exited with code {res.returncode} in {duration:.2f}s "
        f"(passed={passed}, failed={failed}, skipped={skipped}, errors={errors})\n{output[-2000:]}"
    )
    assert failed == 0, f"Expected 0 failed, got {failed}"
    assert errors == 0, f"Expected 0 errors, got {errors}"
    assert skipped == 0, f"Expected 0 skipped, got {skipped}"
    assert passed >= baseline_count, (
        f"Expected at least {baseline_count} passed, got {passed}"
    )

    return {
        "duration_seconds": round(duration, 2),
        "timeout_seconds": timeout_seconds,
        "returncode": res.returncode,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "errors": errors,
    }


@TestRegistry.register(
    tier=4,
    name="test_baseline_inventory_sha256",
    description="Verify all v1.2 baseline tracked files match baseline_manifest.json SHA-256 against Git objects",
    milestone=6,
)
def test_baseline_inventory_sha256():
    verify_baseline_inventory(REPO_ROOT)


@TestRegistry.register(
    tier=4,
    name="test_baseline_doc_hashes_sha256",
    description="Verify all v1.2 baseline documentation files match baseline_manifest.json SHA-256 against Git objects",
    milestone=6,
)
def test_baseline_doc_hashes_sha256():
    verify_baseline_doc_hashes(REPO_ROOT)


@TestRegistry.register(
    tier=4,
    name="test_git_zero_modifications_and_deletions",
    description="Verify git working tree relative to HEAD has zero staged, unstaged, deleted, renamed, or untracked changes",
    milestone=6,
)
def test_git_zero_modifications_and_deletions():
    verify_git_working_tree_clean(REPO_ROOT)


@TestRegistry.register(
    tier=4,
    name="test_pytest_collection_isolation",
    description="Verify pytest collection matches v1.2 baseline inventory with zero E2E collisions",
    milestone=6,
)
def test_pytest_collection_isolation():
    verify_pytest_collection_isolation(REPO_ROOT)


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
    description="Execute full pytest suite with bounded configurable timeout asserting zero regressions",
    milestone=6,
)
def test_full_pytest_execution_zero_regressions():
    run_full_pytest_suite(REPO_ROOT)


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
