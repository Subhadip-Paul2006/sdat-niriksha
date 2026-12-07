"""
Unit and regression tests for the SDAT v1.2 E2E baseline infrastructure.
"""

from __future__ import annotations

import copy
import io
import json
import subprocess
import tarfile
from pathlib import Path
from typing import Any, Dict

import pytest

from tests.e2e.framework import (
    BASELINE_MANIFEST_FILENAME,
    DEFAULT_BASELINE_DIR,
    REPO_ROOT,
    load_baseline_manifest,
    resolve_baseline_dir,
)
from tests.e2e.framework import (
    TestSuiteRunner as _SuiteRunner,
)
from tests.e2e.tier2_boundary import (
    check_core_files_untouched,
    check_main_anchor_lineage,
    check_only_permitted_additions,
    check_zero_deleted_tracked_files,
    check_zero_modified_tracked_files,
    check_zero_staged_files,
)
from tests.e2e.tier4_acceptance import (
    DEFAULT_FULL_PYTEST_TIMEOUT_SECONDS,
    MAX_FULL_PYTEST_TIMEOUT_SECONDS,
    get_full_pytest_timeout_seconds,
    run_full_pytest_suite,
    verify_baseline_doc_hashes,
    verify_baseline_inventory,
    verify_pytest_collection_isolation,
)


def _init_temp_git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=repo, check=True, capture_output=True)
    return repo


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    fp = repo / rel_path
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", rel_path], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", message], cwd=repo, check=True, capture_output=True)
    res = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def _write_manifest(directory: Path, data: Dict[str, Any]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    p = directory / BASELINE_MANIFEST_FILENAME
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return p


# =============================================================================
# 1-8. Baseline Manifest Loading, Validation & Integrity
# =============================================================================


def test_v12_baseline_manifest_loads_and_verifies_against_git() -> None:
    manifest = verify_baseline_inventory(REPO_ROOT, DEFAULT_BASELINE_DIR)
    assert manifest["baseline_label"] == "SDAT v1.2"
    assert manifest["baseline_commit"] == "9d928f0e8751c57414c1360631885619722ce9dc"
    assert manifest["original_main_anchor"] == "c4c9e061b8ac32f9cc689c3aaf718ac07029bc56"
    assert manifest["tracked_file_count"] == 711
    assert manifest["documentation_file_count"] == 226
    assert manifest["pytest_baseline"]["test_count"] == 799


def test_v12_baseline_doc_hashes_verify_against_git() -> None:
    manifest = verify_baseline_doc_hashes(REPO_ROOT, DEFAULT_BASELINE_DIR)
    assert len(manifest["documentation_files"]) == 226


def test_invalid_sha_in_manifest_rejected(tmp_path: Path) -> None:
    base = load_baseline_manifest(DEFAULT_BASELINE_DIR)
    bad = copy.deepcopy(base)
    bad["baseline_commit"] = "not-a-sha"
    _write_manifest(tmp_path, bad)
    with pytest.raises(ValueError, match="Invalid baseline_commit SHA"):
        load_baseline_manifest(tmp_path)


def test_nonexistent_commit_and_bad_ancestry_rejected(tmp_path: Path) -> None:
    repo = _init_temp_git_repo(tmp_path)
    c1 = _commit_file(repo, "a.txt", "a", "init")
    _commit_file(repo, "b.txt", "b", "second")

    # Non-ancestor commit on orphan branch
    subprocess.run(["git", "checkout", "--orphan", "orphan"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "rm", "-rf", "."], cwd=repo, check=True, capture_output=True)
    orphan_sha = _commit_file(repo, "orphan.txt", "o", "orphan")

    with pytest.raises(AssertionError, match="not an ancestor"):
        check_main_anchor_lineage(repo, anchor_sha=c1)

    # Non-existent SHA
    with pytest.raises(AssertionError, match="does not exist"):
        check_main_anchor_lineage(repo, anchor_sha="0" * 40)

    # Valid ancestor
    subprocess.run(["git", "checkout", "master"], cwd=repo, capture_output=True)
    if subprocess.run(["git", "rev-parse", "--verify", "main"], cwd=repo, capture_output=True).returncode == 0:
        subprocess.run(["git", "checkout", "main"], cwd=repo, check=True, capture_output=True)
    check_main_anchor_lineage(repo, anchor_sha=c1)
    assert orphan_sha != c1


def test_sha256_mismatch_detected(tmp_path: Path) -> None:
    base = load_baseline_manifest(DEFAULT_BASELINE_DIR)
    tampered = copy.deepcopy(base)
    tampered["tracked_files"][0]["sha256"] = "0" * 64
    tampered["documentation_files"][0]["sha256"] = "0" * 64
    _write_manifest(tmp_path, tampered)

    with pytest.raises(AssertionError, match="SHA-256 mismatches"):
        verify_baseline_inventory(REPO_ROOT, tmp_path)

    with pytest.raises(AssertionError, match="SHA-256 mismatches"):
        verify_baseline_doc_hashes(REPO_ROOT, tmp_path)


def test_missing_and_unexpected_baseline_entries_detected(tmp_path: Path) -> None:
    base = load_baseline_manifest(DEFAULT_BASELINE_DIR)

    missing_entry = copy.deepcopy(base)
    missing_entry["tracked_files"].pop(0)
    missing_entry["tracked_file_count"] -= 1
    _write_manifest(tmp_path / "m1", missing_entry)
    with pytest.raises(AssertionError, match="missing from baseline manifest"):
        verify_baseline_inventory(REPO_ROOT, tmp_path / "m1")

    extra_entry = copy.deepcopy(base)
    extra_entry["tracked_files"].append({"path": "nonexistent/file.py", "sha256": "a" * 64})
    extra_entry["tracked_file_count"] += 1
    _write_manifest(tmp_path / "m2", extra_entry)
    with pytest.raises(AssertionError, match="Unexpected paths in baseline manifest"):
        verify_baseline_inventory(REPO_ROOT, tmp_path / "m2")

    missing_doc = copy.deepcopy(base)
    missing_doc["documentation_files"].pop(0)
    missing_doc["documentation_file_count"] -= 1
    _write_manifest(tmp_path / "m3", missing_doc)
    with pytest.raises(AssertionError, match="Documentation files excluded"):
        verify_baseline_doc_hashes(REPO_ROOT, tmp_path / "m3")


def test_missing_manifest_and_malformed_json_rejected(tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError, match="missing baseline_manifest.json"):
        load_baseline_manifest(empty_dir)

    bad_json_dir = tmp_path / "bad_json"
    bad_json_dir.mkdir()
    (bad_json_dir / BASELINE_MANIFEST_FILENAME).write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed baseline manifest JSON"):
        load_baseline_manifest(bad_json_dir)

    missing_keys_dir = tmp_path / "missing_keys"
    _write_manifest(missing_keys_dir, {"schema_version": "2.0.0"})
    with pytest.raises(ValueError, match="missing required keys"):
        load_baseline_manifest(missing_keys_dir)


# =============================================================================
# 9-11. Baseline Directory Resolution Precedence
# =============================================================================


def test_baseline_dir_resolution_precedence(tmp_path: Path) -> None:
    cli_dir = tmp_path / "cli"
    env_dir = tmp_path / "env"
    base = load_baseline_manifest(DEFAULT_BASELINE_DIR)
    _write_manifest(cli_dir, base)
    _write_manifest(env_dir, base)

    # 1. Explicit CLI overrides env and default
    assert resolve_baseline_dir(cli_dir, env={"SDAT_BASELINE_DIR": str(env_dir)}) == cli_dir
    # 2. Env overrides default
    assert resolve_baseline_dir(None, env={"SDAT_BASELINE_DIR": str(env_dir)}) == env_dir
    # 3. Default repo-local baseline
    assert resolve_baseline_dir(None, env={}) == DEFAULT_BASELINE_DIR


def test_invalid_explicit_or_env_baseline_dir_fails_without_fallback(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    with pytest.raises(FileNotFoundError, match="Explicit --baseline-dir"):
        resolve_baseline_dir(missing, env={})

    with pytest.raises(FileNotFoundError, match="SDAT_BASELINE_DIR"):
        resolve_baseline_dir(None, env={"SDAT_BASELINE_DIR": str(missing)})

    empty_dir = tmp_path / "empty_existing"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError, match="missing baseline_manifest.json"):
        resolve_baseline_dir(empty_dir, env={})


# =============================================================================
# 12-16. Tier 2 Git Cleanliness & Core-File Guards
# =============================================================================


def test_tier2_git_guards_catch_all_violations(tmp_path: Path) -> None:
    repo = _init_temp_git_repo(tmp_path)
    _commit_file(repo, "pyproject.toml", "[project]\nname='x'\n", "add core")
    _commit_file(repo, "README.md", "hello\n", "add readme")

    # Clean state passes all guards
    check_zero_modified_tracked_files(repo)
    check_zero_deleted_tracked_files(repo)
    check_zero_staged_files(repo)
    check_only_permitted_additions(repo)
    check_core_files_untouched(repo)

    # Modified tracked file
    (repo / "README.md").write_text("changed\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="modified tracked files"):
        check_zero_modified_tracked_files(repo)
    subprocess.run(["git", "checkout", "--", "README.md"], cwd=repo, check=True, capture_output=True)

    # Deleted tracked file
    (repo / "README.md").unlink()
    with pytest.raises(AssertionError, match="deleted tracked files"):
        check_zero_deleted_tracked_files(repo)
    subprocess.run(["git", "checkout", "--", "README.md"], cwd=repo, check=True, capture_output=True)

    # Staged file
    (repo / "README.md").write_text("staged\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True, capture_output=True)
    with pytest.raises(AssertionError, match="staging area must be empty"):
        check_zero_staged_files(repo)
    subprocess.run(["git", "reset", "HEAD", "README.md"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "--", "README.md"], cwd=repo, check=True, capture_output=True)

    # Untracked forbidden file and .env artifact
    (repo / "stray.py").write_text("x=1\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="Forbidden untracked addition"):
        check_only_permitted_additions(repo)
    (repo / "stray.py").unlink()

    (repo / ".env").write_text("SECRET=123\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="Forbidden artifact"):
        check_only_permitted_additions(repo)
    (repo / ".env").unlink()

    (repo / "error.dump").write_text("dump\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="Forbidden artifact"):
        check_only_permitted_additions(repo)
    (repo / "error.dump").unlink()

    # Protected core file working-tree and staged modification
    (repo / "pyproject.toml").write_text("[project]\nname='tampered'\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="Core files modified"):
        check_core_files_untouched(repo)
    subprocess.run(["git", "add", "pyproject.toml"], cwd=repo, check=True, capture_output=True)
    with pytest.raises(AssertionError, match="Core files modified"):
        check_core_files_untouched(repo)
    subprocess.run(["git", "reset", "HEAD", "pyproject.toml"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "--", "pyproject.toml"], cwd=repo, check=True, capture_output=True)


# =============================================================================
# 17-19. Tier 4 Pytest Collection Isolation & Added/Missing Test Policies
# =============================================================================


def test_pytest_collection_isolation_detects_missing_collision_and_untracked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = load_baseline_manifest(DEFAULT_BASELINE_DIR)

    # Missing baseline test file
    missing_manifest = copy.deepcopy(base)
    missing_manifest["pytest_baseline"]["test_files"].append("tests/test_nonexistent_xyz.py")
    _write_manifest(tmp_path / "missing_tf", missing_manifest)
    with pytest.raises(AssertionError, match="Baseline test files missing"):
        verify_pytest_collection_isolation(REPO_ROOT, tmp_path / "missing_tf")

    # E2E collision detection via mocked subprocess.run
    def fake_run_collision(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout="tests/e2e/test_bad.py::test_x\n800 tests collected in 0.1s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run_collision)
    with pytest.raises(AssertionError, match="E2E test files collided"):
        verify_pytest_collection_isolation(REPO_ROOT, DEFAULT_BASELINE_DIR)

    # Unexpected collection root outside tests/
    def fake_run_outside(*args, **kwargs):
        lines = "\n".join(f"{tf}::test_a" for tf in base["pytest_baseline"]["test_files"])
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout=f"{lines}\nsdat/test_stray.py::test_x\n800 tests collected in 0.1s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run_outside)
    with pytest.raises(AssertionError, match="Unexpected collection root outside tests/"):
        verify_pytest_collection_isolation(REPO_ROOT, DEFAULT_BASELINE_DIR)

    # Reduced test count rejected
    def fake_run_reduced(*args, **kwargs):
        lines = "\n".join(f"{tf}::test_a" for tf in base["pytest_baseline"]["test_files"])
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=0,
            stdout=f"{lines}\n10 tests collected in 0.1s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run_reduced)
    with pytest.raises(AssertionError, match="below v1.2 baseline"):
        verify_pytest_collection_isolation(REPO_ROOT, DEFAULT_BASELINE_DIR)

    # Untracked/uncommitted extra test file rejected
    def fake_run_untracked(cmd, *args, **kwargs):
        if cmd[:2] == ["git", "ls-tree"]:
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")
        lines = "\n".join(f"{tf}::test_a" for tf in base["pytest_baseline"]["test_files"])
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=0,
            stdout=f"{lines}\ntests/test_untracked_new.py::test_new\n800 tests collected in 0.1s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run_untracked)
    with pytest.raises(AssertionError, match="Uncommitted/untracked test files"):
        verify_pytest_collection_isolation(REPO_ROOT, DEFAULT_BASELINE_DIR)

    # Committed extra test file allowed
    def fake_run_extra(cmd, *args, **kwargs):
        if cmd[:2] == ["git", "ls-tree"]:
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="tests/test_committed_new.py\n", stderr="")
        lines = "\n".join(f"{tf}::test_a" for tf in base["pytest_baseline"]["test_files"])
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=0,
            stdout=f"{lines}\ntests/test_committed_new.py::test_new\n800 tests collected in 0.1s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run_extra)
    count, files = verify_pytest_collection_isolation(REPO_ROOT, DEFAULT_BASELINE_DIR)
    assert count == 800
    assert "tests/test_committed_new.py" in files


def test_generate_manifest_reproducible_from_baseline_commit() -> None:
    from tests.e2e.baseline.generate_manifest import (
        DEFAULT_BASELINE_COMMIT,
        collect_pytest_baseline,
    )

    test_count, test_files = collect_pytest_baseline(
        REPO_ROOT,
        baseline_commit=DEFAULT_BASELINE_COMMIT,
    )
    assert test_count == 799
    assert len(test_files) == 66
    assert "tests/test_e2e_baseline.py" not in test_files


# =============================================================================
# 20-22. Full Pytest Timeout, Exit Code & Fast-Mode Skip Handling
# =============================================================================


def test_full_pytest_timeout_configuration_validation() -> None:
    assert get_full_pytest_timeout_seconds({}) == DEFAULT_FULL_PYTEST_TIMEOUT_SECONDS
    assert get_full_pytest_timeout_seconds({"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS": "1800"}) == 1800

    with pytest.raises(ValueError, match="must be an integer"):
        get_full_pytest_timeout_seconds({"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS": "abc"})

    with pytest.raises(ValueError, match="between 1 and"):
        get_full_pytest_timeout_seconds({"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS": "0"})

    with pytest.raises(ValueError, match="between 1 and"):
        get_full_pytest_timeout_seconds(
            {"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS": str(MAX_FULL_PYTEST_TIMEOUT_SECONDS + 1)}
        )


def test_full_pytest_timeout_and_exit_code_handling(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="pytest", timeout=10)

    monkeypatch.setattr(subprocess, "run", fake_timeout)
    with pytest.raises(AssertionError, match="timed out"):
        run_full_pytest_suite(
            REPO_ROOT,
            DEFAULT_BASELINE_DIR,
            env={"SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS": "10"},
        )

    def fake_failure(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args[0],
            returncode=1,
            stdout="798 passed, 1 failed in 12.00s\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_failure)
    with pytest.raises(AssertionError, match="Pytest exited with code 1"):
        run_full_pytest_suite(REPO_ROOT, DEFAULT_BASELINE_DIR, env={})


def test_fast_mode_explicit_skip_reporting() -> None:
    import tests.e2e.tier4_acceptance  # noqa: F401

    runner = _SuiteRunner(skip_slow_pytest=True, baseline_dir=DEFAULT_BASELINE_DIR)
    results = runner.run_tier(4)
    full_res = next(r for r in results if r.name == "test_full_pytest_execution_zero_regressions")
    assert full_res.status == "SKIP"
    assert "skip-slow-pytest" in (full_res.error_message or "")


# =============================================================================
# 23. Safe Tar Extraction Fallback Regression Tests
# =============================================================================


def _build_tar_bytes(entries: list[tuple[str, bytes, bytes, str]]) -> bytes:
    """Create an in-memory tar archive from (name, content, tar_type, linkname) tuples."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, data, tar_type, linkname in entries:
            info = tarfile.TarInfo(name=name)
            info.type = tar_type
            info.linkname = linkname
            if tar_type == tarfile.REGTYPE:
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            else:
                tf.addfile(info)
    return buf.getvalue()


def test_safe_tar_extraction_valid_git_archive(tmp_path: Path) -> None:
    from tests.e2e.baseline.generate_manifest import (
        DEFAULT_BASELINE_COMMIT,
        extract_tar_safely,
    )

    arch = subprocess.run(
        ["git", "archive", "--format=tar", DEFAULT_BASELINE_COMMIT, "pyproject.toml", "sdat/__init__.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    )
    out_fallback = tmp_path / "fallback"
    out_fallback.mkdir()
    with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:*") as tf:
        extract_tar_safely(tf, out_fallback, force_fallback=True)
    assert (out_fallback / "pyproject.toml").is_file()
    assert (out_fallback / "sdat" / "__init__.py").is_file()

    out_native = tmp_path / "native"
    out_native.mkdir()
    with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:*") as tf:
        extract_tar_safely(tf, out_native, force_fallback=False)
    assert (out_native / "pyproject.toml").read_bytes() == (out_fallback / "pyproject.toml").read_bytes()


@pytest.mark.parametrize(
    "malicious_entry",
    [
        ("/etc/passwd", b"x", tarfile.REGTYPE, ""),
        ("C:/Windows/win.ini", b"x", tarfile.REGTYPE, ""),
        ("C:relative.txt", b"x", tarfile.REGTYPE, ""),
        (r"C:\Windows\win.ini", b"x", tarfile.REGTYPE, ""),
        ("../escape.txt", b"x", tarfile.REGTYPE, ""),
        ("nested/../../escape.txt", b"x", tarfile.REGTYPE, ""),
        (r"..\escape.txt", b"x", tarfile.REGTYPE, ""),
        (r"nested\..\..\escape.txt", b"x", tarfile.REGTYPE, ""),
        ("sym_abs", b"", tarfile.SYMTYPE, "/etc/passwd"),
        ("sym_drive_slash", b"", tarfile.SYMTYPE, "C:/Windows/win.ini"),
        ("sym_drive_rel", b"", tarfile.SYMTYPE, "C:relative.txt"),
        ("sym_drive_bs", b"", tarfile.SYMTYPE, r"C:\Windows\win.ini"),
        ("nested/sym_rel", b"", tarfile.SYMTYPE, "../../outside.txt"),
        ("nested/sym_backslash", b"", tarfile.SYMTYPE, r"..\..\outside.txt"),
        ("hard_abs", b"", tarfile.LNKTYPE, "/etc/shadow"),
        ("hard_drive_rel", b"", tarfile.LNKTYPE, "C:relative.txt"),
        ("hard_rel", b"", tarfile.LNKTYPE, "../outside.txt"),
        ("hard_backslash", b"", tarfile.LNKTYPE, r"..\outside.txt"),
        ("dev_chr", b"", tarfile.CHRTYPE, ""),
        ("dev_blk", b"", tarfile.BLKTYPE, ""),
        ("pipe_fifo", b"", tarfile.FIFOTYPE, ""),
    ],
)
def test_safe_tar_extraction_rejects_unsafe_members_atomically(
    tmp_path: Path,
    malicious_entry: tuple[str, bytes, bytes, str],
) -> None:
    from tests.e2e.baseline.generate_manifest import extract_tar_safely

    raw_tar = _build_tar_bytes(
        [
            ("safe/ok.txt", b"ok", tarfile.REGTYPE, ""),
            malicious_entry,
        ]
    )
    dest = tmp_path / "dest"
    dest.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as tf:
        with pytest.raises(ValueError):
            extract_tar_safely(tf, dest, force_fallback=True)

    # First-pass validation rejects before extracting any member
    assert list(dest.iterdir()) == []
