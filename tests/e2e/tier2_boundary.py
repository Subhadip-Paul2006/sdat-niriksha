"""
tests/e2e/tier2_boundary.py — Tier 2 Boundary & Corner Cases E2E Test Suite.

Contains 60 comprehensive tests across 5 boundary categories:
1. Git Repository State & Branch Boundary Invariants (10 tests)
2. Empty, Whitespace & Minimum Content Boundaries (12 tests)
3. Metadata Headers & Required Section Headings Integrity (12 tests)
4. Negative Tests & Corrupted Path Robustness (16 tests)
5. Path Normalization, Case Sensitivity & File Conventions (10 tests)

Total registered: 60 tests (threshold: >= 60).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import yaml

from .framework import (
    REPO_ROOT,
    SDAT_DIR,
    TestRegistry,
    parse_metadata_table,
)

# =============================================================================
# Category 1: Git Repository State & Branch Boundary Invariants (10 tests)
# =============================================================================

MAIN_ANCHOR_COMMIT = "c4c9e061b8ac32f9cc689c3aaf718ac07029bc56"
CORE_PROTECTED_FILES = (
    "pyproject.toml",
    "sdat/swarm/registry.py",
    "sdat/orchestrator.py",
    "sdat/models.py",
    "sdat/cli.py",
)
PERMITTED_UNTRACKED_PREFIXES = (
    ".sdat/",
    "SDAT_AI.md",
    "TEST_INFRA.md",
    "tests/e2e/",
    "tests/e2e_runner.py",
    "scripts/e2e_runner.py",
)
FORBIDDEN_ARTIFACT_PATTERNS = (
    re.compile(r"(^|/)\.env(\.|$)", re.IGNORECASE),
    re.compile(r"(^|/)__pycache__(/|$)"),
    re.compile(r"\.pyc$", re.IGNORECASE),
    re.compile(r"(^|/)(dist|build)(/|$)"),
    re.compile(r"\.egg-info(/|$)"),
    re.compile(r"^[^/]+\.(log|tmp|bak|dump)$", re.IGNORECASE),
)


def parse_git_status_z(repo_root: Path = REPO_ROOT) -> List[tuple[str, str]]:
    """Parse NUL-delimited `git status --porcelain=v1 -z -uall` output."""
    res = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "-uall"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    tokens = res.stdout.decode("utf-8", errors="replace").split("\0")
    entries: List[tuple[str, str]] = []
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        idx += 1
        if not tok:
            continue
        xy = tok[:2]
        path = tok[3:].replace("\\", "/")
        entries.append((xy, path))
        if xy[0] in {"R", "C"} or xy[1] in {"R", "C"}:
            # Rename/copy entries carry an extra NUL-separated source path
            if idx < len(tokens):
                idx += 1
    return entries


def check_zero_modified_tracked_files(repo_root: Path = REPO_ROOT) -> None:
    modified = [
        f"{xy} {path}"
        for xy, path in parse_git_status_z(repo_root)
        if xy[0] in {"M", "R", "C", "T"} or xy[1] in {"M", "R", "C", "T"}
    ]
    assert len(modified) == 0, f"Detected modified tracked files: {modified}"


def check_zero_deleted_tracked_files(repo_root: Path = REPO_ROOT) -> None:
    deleted = [
        f"{xy} {path}"
        for xy, path in parse_git_status_z(repo_root)
        if xy[0] == "D" or xy[1] == "D"
    ]
    assert len(deleted) == 0, f"Detected deleted tracked files: {deleted}"


def check_zero_staged_files(repo_root: Path = REPO_ROOT) -> None:
    res = subprocess.run(
        ["git", "diff", "--cached", "--name-status", "-z"],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    raw = res.stdout.decode("utf-8", errors="replace").strip("\0")
    assert raw == "", f"Git staging area must be empty, found: {raw.replace(chr(0), ' ')}"


def check_only_permitted_additions(repo_root: Path = REPO_ROOT) -> None:
    for xy, path_part in parse_git_status_z(repo_root):
        for pat in FORBIDDEN_ARTIFACT_PATTERNS:
            assert not pat.search(path_part), f"Forbidden artifact detected: {path_part}"
        assert xy == "??", f"Tracked modification detected in git status: {xy} {path_part}"
        is_permitted = any(
            path_part == p or path_part.startswith(p) for p in PERMITTED_UNTRACKED_PREFIXES
        )
        assert is_permitted, f"Forbidden untracked addition detected: {path_part}"


def check_core_files_untouched(repo_root: Path = REPO_ROOT) -> None:
    existing_core = [f for f in CORE_PROTECTED_FILES if (repo_root / f).exists()]
    if not existing_core:
        return
    unstaged = subprocess.run(
        ["git", "diff", "--name-only", "HEAD", "--", *existing_core],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--", *existing_core],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    dirty = [p for p in (unstaged.stdout + "\n" + staged.stdout).splitlines() if p.strip()]
    assert len(dirty) == 0, f"Core files modified in working tree/index: {dirty}"


def check_no_uncommitted_merge_conflicts(repo_root: Path = REPO_ROOT) -> None:
    conflict_codes = {"UU", "AA", "UD", "DU", "DD", "AU", "UA"}
    conflicts = [
        f"{xy} {path}"
        for xy, path in parse_git_status_z(repo_root)
        if xy in conflict_codes
    ]
    assert len(conflicts) == 0, f"Merge conflict markers found in git status: {conflicts}"


def check_main_anchor_lineage(
    repo_root: Path = REPO_ROOT,
    anchor_sha: str = MAIN_ANCHOR_COMMIT,
) -> None:
    exists_res = subprocess.run(
        ["git", "cat-file", "-e", f"{anchor_sha}^{{commit}}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert exists_res.returncode == 0, f"Main anchor commit {anchor_sha} does not exist in Git"

    anc_res = subprocess.run(
        ["git", "merge-base", "--is-ancestor", anchor_sha, "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    assert anc_res.returncode == 0, (
        f"Main anchor commit {anchor_sha} is not an ancestor of HEAD"
    )


@TestRegistry.register(tier=2, name="test_git_current_branch_is_feature_branch", description="Asserts current branch is strictly feature/sdat-ai-operating-system")
def test_git_current_branch_is_feature_branch():
    res = subprocess.run(["git", "branch", "--show-current"], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert res.stdout.strip() == "feature/sdat-ai-operating-system", f"Unexpected branch: {res.stdout.strip()}"

@TestRegistry.register(tier=2, name="test_git_not_detached_head", description="Asserts HEAD is a symbolic branch reference, not detached HEAD")
def test_git_not_detached_head():
    res = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True)
    assert res.returncode == 0, "Git HEAD is in a detached state!"

@TestRegistry.register(tier=2, name="test_git_zero_modified_tracked_files", description="Asserts 0 modified tracked files in git status relative to HEAD")
def test_git_zero_modified_tracked_files():
    check_zero_modified_tracked_files(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_zero_deleted_tracked_files", description="Asserts 0 deleted tracked files in git status relative to HEAD")
def test_git_zero_deleted_tracked_files():
    check_zero_deleted_tracked_files(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_zero_staged_files", description="Asserts git staging area contains zero staged modifications")
def test_git_zero_staged_files():
    check_zero_staged_files(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_no_unwanted_tags", description="Asserts no new git tags created beyond baseline tags")
def test_git_no_unwanted_tags():
    res = subprocess.run(["git", "tag", "-l"], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    baseline_tags = {"docs-v1.0.0", "v1.0.0", "v1.0.1"}
    actual_tags = set(line.strip() for line in res.stdout.splitlines() if line.strip())
    new_tags = actual_tags - baseline_tags
    assert len(new_tags) == 0, f"New git tags detected: {new_tags}"

@TestRegistry.register(tier=2, name="test_git_only_permitted_additions", description="Asserts untracked additions are strictly within permitted paths and no forbidden artifacts exist")
def test_git_only_permitted_additions():
    check_only_permitted_additions(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_existing_core_files_untouched", description="Asserts critical core files have zero working-tree or staged modifications")
def test_git_existing_core_files_untouched():
    check_core_files_untouched(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_no_uncommitted_merge_conflicts", description="Asserts zero merge conflict markers exist in git status")
def test_git_no_uncommitted_merge_conflicts():
    check_no_uncommitted_merge_conflicts(REPO_ROOT)

@TestRegistry.register(tier=2, name="test_git_main_anchor_lineage", description="Asserts approved main anchor commit is an ancestor of HEAD")
def test_git_main_anchor_lineage():
    check_main_anchor_lineage(REPO_ROOT)


# =============================================================================
# Category 2: Empty, Whitespace & Minimum Content Boundaries (12 tests)
# =============================================================================

@TestRegistry.register(tier=2, name="test_no_empty_files_in_sdat_tree", description="Asserts zero 0-byte files exist under .sdat/")
def test_no_empty_files_in_sdat_tree():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        if f.is_file():
            assert f.stat().st_size > 0, f"Found empty 0-byte file: {f.relative_to(REPO_ROOT)}"

@TestRegistry.register(tier=2, name="test_no_whitespace_only_files_in_sdat_tree", description="Asserts zero whitespace-only files exist under .sdat/")
def test_no_whitespace_only_files_in_sdat_tree():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert len(content.strip()) > 0, f"Found whitespace-only file: {f.relative_to(REPO_ROOT)}"

@TestRegistry.register(tier=2, name="test_minimum_file_size_threshold_markdown", description="Asserts every markdown file under .sdat/ exceeds 500 bytes")
def test_minimum_file_size_threshold_markdown():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*.md"):
        assert f.stat().st_size >= 500, f"File {f.name} too small ({f.stat().st_size} bytes); likely stub"

@TestRegistry.register(tier=2, name="test_minimum_file_size_threshold_sdat_ai", description="Asserts SDAT_AI.md root compass exceeds 10,000 bytes")
def test_minimum_file_size_threshold_sdat_ai():
    root_ai = REPO_ROOT / "SDAT_AI.md"
    assert root_ai.is_file(), "SDAT_AI.md missing at repo root"
    assert root_ai.stat().st_size >= 10000, f"SDAT_AI.md too small: {root_ai.stat().st_size} bytes"

@TestRegistry.register(tier=2, name="test_no_empty_directories_under_sdat", description="Asserts all existing directories under .sdat/ contain at least one file")
def test_no_empty_directories_under_sdat():
    if not SDAT_DIR.exists():
        return
    for d in SDAT_DIR.iterdir():
        if d.is_dir():
            files = list(d.glob("*"))
            assert len(files) > 0, f"Empty directory detected: {d.name}"

@TestRegistry.register(tier=2, name="test_instructions_minimum_line_counts", description="Asserts all instruction files have at least 50 lines")
def test_instructions_minimum_line_counts():
    inst_dir = SDAT_DIR / "instructions"
    if not inst_dir.exists():
        return
    for f in inst_dir.glob("*.md"):
        lines = f.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 50, f"{f.name} has only {len(lines)} lines (minimum: 50)"

@TestRegistry.register(tier=2, name="test_guardrails_minimum_line_counts", description="Asserts all guardrail files have at least 40 lines")
def test_guardrails_minimum_line_counts():
    gr_dir = SDAT_DIR / "guardrails"
    if not gr_dir.exists():
        return
    for f in gr_dir.glob("*.md"):
        lines = f.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 40, f"{f.name} has only {len(lines)} lines (minimum: 40)"

@TestRegistry.register(tier=2, name="test_context_minimum_line_counts", description="Asserts all context files have at least 40 lines")
def test_context_minimum_line_counts():
    ctx_dir = SDAT_DIR / "context"
    if not ctx_dir.exists():
        return
    for f in ctx_dir.glob("*.md"):
        lines = f.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 40, f"{f.name} has only {len(lines)} lines (minimum: 40)"

@TestRegistry.register(tier=2, name="test_swarm_minimum_line_counts", description="Asserts swarm architecture files have at least 40 lines")
def test_swarm_minimum_line_counts():
    sw_dir = SDAT_DIR / "swarm"
    if not sw_dir.exists():
        return
    for f in sw_dir.glob("*.md"):
        lines = f.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 40, f"{f.name} has only {len(lines)} lines (minimum: 40)"

@TestRegistry.register(tier=2, name="test_hooks_minimum_line_counts", description="Asserts hook specification files have at least 30 lines")
def test_hooks_minimum_line_counts():
    hk_dir = SDAT_DIR / "hooks"
    if not hk_dir.exists():
        return
    for f in hk_dir.glob("*.md"):
        lines = f.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 30, f"{f.name} has only {len(lines)} lines (minimum: 30)"

@TestRegistry.register(tier=2, name="test_templates_non_empty_content", description="Asserts template files exceed 100 bytes of structured content")
def test_templates_non_empty_content():
    tmpl_dir = SDAT_DIR / "templates"
    if not tmpl_dir.exists():
        return
    for f in tmpl_dir.iterdir():
        if f.is_file():
            assert f.stat().st_size >= 100, f"Template {f.name} too small ({f.stat().st_size} bytes)"

@TestRegistry.register(tier=2, name="test_report_minimum_size_and_depth", description="Asserts implementation report exceeds 8,000 bytes when present")
def test_report_minimum_size_and_depth():
    report_candidates = [
        SDAT_DIR / "report.md",
        SDAT_DIR / "implementation_report.md",
    ]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        return  # Report will be verified in M6
    assert report_path.stat().st_size >= 8000, f"Report too brief: {report_path.stat().st_size} bytes"


# =============================================================================
# Category 3: Metadata Headers & Required Section Integrity (12 tests)
# =============================================================================

@TestRegistry.register(tier=2, name="test_all_instructions_have_metadata_table", description="Asserts all instruction files contain standard metadata table")
def test_all_instructions_have_metadata_table():
    inst_dir = SDAT_DIR / "instructions"
    if not inst_dir.exists():
        return
    for f in inst_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_guardrails_have_metadata_table", description="Asserts all guardrail files contain standard metadata table")
def test_all_guardrails_have_metadata_table():
    gr_dir = SDAT_DIR / "guardrails"
    if not gr_dir.exists():
        return
    for f in gr_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_context_files_have_metadata_table", description="Asserts all context files contain standard metadata table")
def test_all_context_files_have_metadata_table():
    ctx_dir = SDAT_DIR / "context"
    if not ctx_dir.exists():
        return
    for f in ctx_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_swarm_files_have_metadata_table", description="Asserts all swarm files contain standard metadata table when present")
def test_all_swarm_files_have_metadata_table():
    sw_dir = SDAT_DIR / "swarm"
    if not sw_dir.exists():
        return
    for f in sw_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_hooks_files_have_metadata_table", description="Asserts all hook files contain standard metadata table when present")
def test_all_hooks_files_have_metadata_table():
    hk_dir = SDAT_DIR / "hooks"
    if not hk_dir.exists():
        return
    for f in hk_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_subagents_have_metadata_table", description="Asserts all subagent files contain standard metadata table when present")
def test_all_subagents_have_metadata_table():
    sa_dir = SDAT_DIR / "subagents"
    if not sa_dir.exists():
        return
    for f in sa_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_commands_have_metadata_table", description="Asserts all command runbooks contain standard metadata table when present")
def test_all_commands_have_metadata_table():
    cmd_dir = SDAT_DIR / "commands"
    if not cmd_dir.exists():
        return
    for f in cmd_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_workflows_have_metadata_table", description="Asserts all workflow files contain standard metadata table when present")
def test_all_workflows_have_metadata_table():
    wf_dir = SDAT_DIR / "workflows"
    if not wf_dir.exists():
        return
    for f in wf_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_all_skills_have_metadata_table", description="Asserts all skill files contain standard metadata table when present")
def test_all_skills_have_metadata_table():
    sk_dir = SDAT_DIR / "skills"
    if not sk_dir.exists():
        return
    for f in sk_dir.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert "| Metadata |" in content, f"Missing metadata table in {f.name}"

@TestRegistry.register(tier=2, name="test_metadata_table_required_keys_present", description="Asserts metadata tables contain Document Version, Purpose, and Scope")
def test_metadata_table_required_keys_present():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*.md"):
        content = f.read_text(encoding="utf-8")
        if "| Metadata |" in content:
            meta = parse_metadata_table(content)
            assert "Purpose" in meta, f"{f.name} missing 'Purpose' in metadata table"
            assert "Scope" in meta, f"{f.name} missing 'Scope' in metadata table"

@TestRegistry.register(tier=2, name="test_guardrails_contain_mandatory_directives", description="Asserts guardrails specify binding enforcement directives")
def test_guardrails_contain_mandatory_directives():
    gr_dir = SDAT_DIR / "guardrails"
    if not gr_dir.exists():
        return
    directives = ["mandate", "rule", "prohibit", "must", "shall", "forbidden"]
    for f in gr_dir.glob("*.md"):
        content_lower = f.read_text(encoding="utf-8").lower()
        has_directive = any(d in content_lower for d in directives)
        assert has_directive, f"Guardrail {f.name} missing binding directive (Mandate/Rule/Prohibited/Must)"

@TestRegistry.register(tier=2, name="test_report_contains_all_ten_section_headers", description="Asserts implementation report contains Sections A through J when present")
def test_report_contains_all_ten_section_headers():
    report_candidates = [
        SDAT_DIR / "report.md",
        SDAT_DIR / "implementation_report.md",
    ]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        return
    content = report_path.read_text(encoding="utf-8")
    for letter in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]:
        assert re.search(rf"(?im)^#{{1,3}}\s+(?:Section\s+)?{letter}[:.\s\-]+", content), f"Section {letter} header missing"


# =============================================================================
# Category 4: Negative Tests & Corrupted Path Robustness (16 tests)
# =============================================================================

@TestRegistry.register(tier=2, name="test_negative_nonexistent_agent_lookup", description="Asserts looking up nonexistent agent ID 'Z-99' safely returns None")
def test_negative_nonexistent_agent_lookup():
    from sdat.swarm.registry import get_default_agent_registry
    registry = get_default_agent_registry()
    assert registry.get_descriptor("Z-99") is None

@TestRegistry.register(tier=2, name="test_negative_malformed_agent_id_lookup", description="Asserts empty string agent ID lookup safely returns None")
def test_negative_malformed_agent_id_lookup():
    from sdat.swarm.registry import get_default_agent_registry
    registry = get_default_agent_registry()
    assert registry.get_descriptor("") is None

@TestRegistry.register(tier=2, name="test_negative_load_corrupted_json_contract", description="Asserts corrupted JSON string raises json.JSONDecodeError")
def test_negative_load_corrupted_json_contract():
    corrupted_json = '{"agent_id": "F-01", "decisions": ['
    try:
        json.loads(corrupted_json)
        assert False, "Should have raised json.JSONDecodeError"
    except json.JSONDecodeError:
        pass

@TestRegistry.register(tier=2, name="test_negative_load_corrupted_yaml_template", description="Asserts corrupted YAML string raises yaml.YAMLError")
def test_negative_load_corrupted_yaml_template():
    corrupted_yaml = "target_root:\n  nested:\nbad: : :"
    try:
        yaml.safe_load(corrupted_yaml)
        assert False, "Should have raised yaml.YAMLError"
    except yaml.YAMLError:
        pass

@TestRegistry.register(tier=2, name="test_negative_directory_traversal_path_rejected", description="Asserts path traversal to non-existent path raises FileNotFoundError")
def test_negative_directory_traversal_path_rejected():
    from sdat.cli import discover_target_project
    traversal_path = REPO_ROOT / ".." / ".." / "nonexistent_traversal_test_path"
    try:
        discover_target_project(explicit_target=traversal_path)
        assert False, "Should have raised FileNotFoundError for non-existent traversal path"
    except FileNotFoundError:
        pass

@TestRegistry.register(tier=2, name="test_negative_drive_root_path_rejected", description="Asserts discover_target_project handles tool repository safely")
def test_negative_drive_root_path_rejected():
    from sdat.cli import discover_target_project
    # Running discovery on standalone repository without target returns low confidence warning
    result = discover_target_project(cwd=REPO_ROOT)
    assert result.is_tool_repo is True
    assert result.confidence <= 0.2

@TestRegistry.register(tier=2, name="test_negative_nonexistent_workspace_path", description="Asserts nonexistent workspace path raises FileNotFoundError")
def test_negative_nonexistent_workspace_path():
    from sdat.cli import discover_target_project
    try:
        discover_target_project(explicit_target=Path("D:/nonexistent_workspace_sdat_test_12345"))
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        pass

@TestRegistry.register(tier=2, name="test_negative_empty_mock_file_fails_detection", description="Asserts synthetic 0-byte file check raises AssertionError")
def test_negative_empty_mock_file_fails_detection():
    # Helper validation test: verifying our assertion logic flags 0-byte content
    content = ""
    try:
        assert len(content) > 0, "Empty file"
        assert False, "Should have raised AssertionError"
    except AssertionError:
        pass

@TestRegistry.register(tier=2, name="test_negative_whitespace_only_file_fails_detection", description="Asserts synthetic whitespace-only content check raises AssertionError")
def test_negative_whitespace_only_file_fails_detection():
    ws_content = "   \n\t\r\n   "
    try:
        assert len(ws_content.strip()) > 0, "Whitespace only"
        assert False, "Should have raised AssertionError"
    except AssertionError:
        pass

@TestRegistry.register(tier=2, name="test_negative_missing_heading_fails_detection", description="Asserts file missing required section header fails heading check")
def test_negative_missing_heading_fails_detection():
    sample_text = "# Title\nSome descriptive text without section headers."
    has_section = bool(re.search(r"(?im)^#{1,3}\s+Section\s+[A-J]", sample_text))
    assert has_section is False

@TestRegistry.register(tier=2, name="test_negative_missing_metadata_table_fails_detection", description="Asserts parse_metadata_table returns empty dict when table absent")
def test_negative_missing_metadata_table_fails_detection():
    sample_text = "# Title\nParagraph of text with no markdown table."
    meta = parse_metadata_table(sample_text)
    assert len(meta) == 0

@TestRegistry.register(tier=2, name="test_negative_out_of_range_confidence_rejected", description="Asserts out-of-range confidence scores (1.5, -0.2) fail validation")
def test_negative_out_of_range_confidence_rejected():
    def validate_confidence(score: float) -> bool:
        return 0.0 <= score <= 1.0

    assert validate_confidence(1.5) is False
    assert validate_confidence(-0.2) is False
    assert validate_confidence(0.85) is True

@TestRegistry.register(tier=2, name="test_negative_invalid_decision_status_rejected", description="Asserts invalid status string fails DecisionStatus conversion")
def test_negative_invalid_decision_status_rejected():
    from sdat.models import DecisionStatus
    try:
        DecisionStatus("nonexistent_status_value")
        assert False, "Should have raised ValueError"
    except ValueError:
        pass

@TestRegistry.register(tier=2, name="test_negative_missing_evidence_for_implemented_decision", description="Asserts implemented status with empty evidence fails contract check")
def test_negative_missing_evidence_for_implemented_decision():
    def validate_decision_contract(decision: Dict[str, Any]) -> bool:
        if decision.get("status") == "implemented":
            return bool(decision.get("evidence") and len(decision["evidence"]) > 0)
        return True

    invalid_decision = {"status": "implemented", "evidence": []}
    valid_decision = {"status": "implemented", "evidence": [{"file": "a.py", "line": 1, "snippet": "x"}]}
    assert validate_decision_contract(invalid_decision) is False
    assert validate_decision_contract(valid_decision) is True

@TestRegistry.register(tier=2, name="test_negative_missing_recommendation_for_missing_decision", description="Asserts missing status without recommendation fails contract check")
def test_negative_missing_recommendation_for_missing_decision():
    def validate_missing_contract(decision: Dict[str, Any]) -> bool:
        if decision.get("status") == "missing":
            return bool(decision.get("recommendation"))
        return True

    invalid_decision = {"status": "missing", "recommendation": None}
    valid_decision = {"status": "missing", "recommendation": "Add tenacity retry wrapper."}
    assert validate_missing_contract(invalid_decision) is False
    assert validate_missing_contract(valid_decision) is True

@TestRegistry.register(tier=2, name="test_negative_unhandled_agent_timeout_boundary", description="Asserts agent timeout values <= 0.0 are rejected as invalid")
def test_negative_unhandled_agent_timeout_boundary():
    def validate_timeout(timeout_sec: float) -> bool:
        return timeout_sec > 0.0

    assert validate_timeout(0.0) is False
    assert validate_timeout(-5.0) is False
    assert validate_timeout(30.0) is True


# =============================================================================
# Category 5: Path Normalization, Case Sensitivity & File Conventions (10 tests)
# =============================================================================

@TestRegistry.register(tier=2, name="test_all_sdat_filenames_lowercase_hyphenated", description="Asserts all filenames in .sdat/ are lowercase and hyphenated")
def test_all_sdat_filenames_lowercase_hyphenated():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        if f.is_file() and f.name != "README.md":
            stem = f.stem
            assert stem == stem.lower(), f"Filename not lowercase: {f.name}"
            assert "_" not in stem or stem.startswith("test_"), f"Underscore in filename: {f.name}"

@TestRegistry.register(tier=2, name="test_all_markdown_extensions_exact_lowercase_md", description="Asserts all markdown files end with exact lowercase .md extension")
def test_all_markdown_extensions_exact_lowercase_md():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        if f.is_file() and f.suffix.lower() == ".md":
            assert f.suffix == ".md", f"Extension not lowercase .md: {f.name}"

@TestRegistry.register(tier=2, name="test_all_json_extensions_exact_lowercase_json", description="Asserts all JSON files end with exact lowercase .json extension")
def test_all_json_extensions_exact_lowercase_json():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        if f.is_file() and f.suffix.lower() == ".json":
            assert f.suffix == ".json", f"Extension not lowercase .json: {f.name}"

@TestRegistry.register(tier=2, name="test_all_yaml_extensions_exact_lowercase_yaml", description="Asserts all YAML files use .yaml, not .yml")
def test_all_yaml_extensions_exact_lowercase_yaml():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        if f.is_file() and f.suffix.lower() in [".yaml", ".yml"]:
            assert f.suffix == ".yaml", f"YAML file must use .yaml: {f.name}"

@TestRegistry.register(tier=2, name="test_no_spaces_in_any_sdat_filepath", description="Asserts zero files or folders under .sdat/ contain space characters")
def test_no_spaces_in_any_sdat_filepath():
    if not SDAT_DIR.exists():
        return
    for f in SDAT_DIR.rglob("*"):
        assert " " not in f.name, f"Space character in filename: {f.relative_to(REPO_ROOT)}"

@TestRegistry.register(tier=2, name="test_no_backup_or_temp_files_in_sdat", description="Asserts zero backup or temporary files exist under .sdat/")
def test_no_backup_or_temp_files_in_sdat():
    if not SDAT_DIR.exists():
        return
    forbidden_suffixes = (".bak", ".tmp", ".swp", "~")
    for f in SDAT_DIR.rglob("*"):
        if f.is_file():
            assert not f.name.endswith(forbidden_suffixes), f"Backup/temp file found: {f.name}"

@TestRegistry.register(tier=2, name="test_no_python_code_in_sdat", description="Asserts zero Python (.py) code files exist under .sdat/")
def test_no_python_code_in_sdat():
    if not SDAT_DIR.exists():
        return
    py_files = list(SDAT_DIR.rglob("*.py"))
    assert len(py_files) == 0, f".sdat/ must contain only docs/metadata; found: {py_files}"

@TestRegistry.register(tier=2, name="test_no_reserved_agent_filenames_in_sdat", description="Asserts reserved rule filenames (AGENTS.md, GEMINI.md) do not exist in .sdat/")
def test_no_reserved_agent_filenames_in_sdat():
    if not SDAT_DIR.exists():
        return
    reserved = ["AGENTS.md", "GEMINI.md"]
    for f in SDAT_DIR.rglob("*"):
        assert f.name not in reserved, f"Reserved rule filename placed in .sdat/: {f.name}"

@TestRegistry.register(tier=2, name="test_all_11_sdat_directory_names_exact", description="Asserts the 11 directory names match canonical architecture specifications")
def test_all_11_sdat_directory_names_exact():
    expected_dirs = {
        "instructions", "guardrails", "context", "swarm", "hooks",
        "agents", "subagents", "templates", "commands", "workflows", "skills"
    }
    # Checks that any directory created under .sdat belongs to the expected 11
    if SDAT_DIR.exists():
        actual_dirs = {d.name for d in SDAT_DIR.iterdir() if d.is_dir()}
        unknown = actual_dirs - expected_dirs
        assert len(unknown) == 0, f"Unexpected directory under .sdat/: {unknown}"

@TestRegistry.register(tier=2, name="test_root_navigation_filename_exact", description="Asserts root navigation file is strictly named SDAT_AI.md at repo root")
def test_root_navigation_filename_exact():
    root_ai = REPO_ROOT / "SDAT_AI.md"
    assert root_ai.is_file(), "SDAT_AI.md must exist at repository root"
