"""
Reproducible SDAT baseline manifest generator.

Derives the baseline manifest directly from Git tree/blob objects at the
approved baseline commit rather than scanning an arbitrary working tree.
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import io
import json
import ntpath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_BASELINE_COMMIT = "9d928f0e8751c57414c1360631885619722ce9dc"
DEFAULT_MAIN_ANCHOR = "c4c9e061b8ac32f9cc689c3aaf718ac07029bc56"
DEFAULT_BASELINE_LABEL = "SDAT v1.2"
SCHEMA_VERSION = "2.0.0"

DOC_EXTENSIONS = (".md", ".mmd", ".cff")
DOC_EXACT_FILENAMES = ("LICENSE", "NOTICE")


def _run_git(args: List[str], repo_root: Path, text: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=text,
        check=True,
    )


def _is_doc_file(rel_path: str) -> bool:
    p = Path(rel_path)
    return p.suffix.lower() in DOC_EXTENSIONS or p.name in DOC_EXACT_FILENAMES


def enumerate_git_tree(repo_root: Path, commit_sha: str) -> List[Tuple[str, str]]:
    """Return deterministically sorted (path, blob_sha) pairs from git ls-tree."""
    res = subprocess.run(
        ["git", "ls-tree", "-r", "-z", commit_sha],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    raw = res.stdout.decode("utf-8")
    entries: List[Tuple[str, str]] = []
    for record in raw.split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        parts = meta.split()
        obj_type = parts[1]
        blob_sha = parts[2]
        if obj_type == "blob":
            entries.append((path, blob_sha))
    entries.sort(key=lambda item: item[0])
    return entries


def hash_git_blob(repo_root: Path, blob_sha: str) -> Tuple[str, int]:
    """Compute SHA-256 and byte length over exact committed bytes of a Git blob."""
    res = subprocess.run(
        ["git", "cat-file", "blob", blob_sha],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    data = res.stdout
    return hashlib.sha256(data).hexdigest(), len(data)


def _validate_archive_relpath(raw_path: str, label: str = "member") -> PurePosixPath:
    """Validate that an archive path is relative and contains no traversal or drive prefixes."""
    if not raw_path or "\x00" in raw_path:
        raise ValueError(f"Unsafe tar {label} path: {raw_path!r}")
    if raw_path.startswith(("/", "\\")) or ntpath.splitdrive(raw_path)[0]:
        raise ValueError(f"Absolute or drive-qualified tar {label} path rejected: {raw_path!r}")
    parts = [p for p in re.split(r"[\\/]+", raw_path) if p not in ("", ".")]
    if ".." in parts:
        raise ValueError(f"Path traversal in tar {label} path rejected: {raw_path!r}")
    return PurePosixPath(*parts) if parts else PurePosixPath(".")


def _safe_extract_tar_fallback(tf: tarfile.TarFile, dest_dir: Path) -> None:
    """Safely extract tar archive on Python versions lacking filter='data'."""
    resolved_dest = dest_dir.resolve()
    members = tf.getmembers()
    safe_members: List[tarfile.TarInfo] = []

    for member in members:
        if not (member.isdir() or member.isreg() or member.issym() or member.islnk()):
            raise ValueError(
                f"Unsupported special tar entry rejected ({member.type!r}): {member.name!r}"
            )

        rel_path = _validate_archive_relpath(member.name, label="member")
        target_path = (resolved_dest / Path(*rel_path.parts)).resolve()
        if target_path != resolved_dest and not target_path.is_relative_to(resolved_dest):
            raise ValueError(f"Tar member escapes destination directory: {member.name!r}")

        if member.issym():
            link_rel = member.linkname
            if not link_rel or "\x00" in link_rel:
                raise ValueError(f"Unsafe symlink target in tar archive: {member.name!r} -> {link_rel!r}")
            if link_rel.startswith(("/", "\\")) or ntpath.splitdrive(link_rel)[0]:
                raise ValueError(f"Absolute or drive-qualified symlink target rejected: {member.name!r} -> {link_rel!r}")
            link_parts = [p for p in re.split(r"[\\/]+", link_rel) if p]
            resolved_link = (target_path.parent / Path(*link_parts)).resolve()
            if resolved_link != resolved_dest and not resolved_link.is_relative_to(resolved_dest):
                raise ValueError(f"Symlink escapes destination directory: {member.name!r} -> {link_rel!r}")

        if member.islnk():
            link_rel = member.linkname
            link_pure = _validate_archive_relpath(link_rel, label="hardlink target")
            resolved_hardlink = (resolved_dest / Path(*link_pure.parts)).resolve()
            if resolved_hardlink != resolved_dest and not resolved_hardlink.is_relative_to(resolved_dest):
                raise ValueError(f"Hardlink escapes destination directory: {member.name!r} -> {link_rel!r}")

        # Strip setuid/setgid/sticky bits mirroring tarfile data filter hygiene
        member.mode = member.mode & 0o777
        safe_members.append(member)

    for member in safe_members:
        rel_path = _validate_archive_relpath(member.name, label="member")
        target_path = resolved_dest / Path(*rel_path.parts)
        actual_parent = target_path.parent.resolve()
        if actual_parent != resolved_dest and not actual_parent.is_relative_to(resolved_dest):
            raise ValueError(f"Tar parent path escapes destination directory: {member.name!r}")
        if member.isdir():
            target_path.mkdir(parents=True, exist_ok=True)
        elif member.isreg():
            target_path.parent.mkdir(parents=True, exist_ok=True)
            src_fh = tf.extractfile(member)
            if src_fh is None:
                raise ValueError(f"Unable to read regular tar member: {member.name!r}")
            with src_fh, open(target_path, "wb") as dst_fh:
                shutil.copyfileobj(src_fh, dst_fh)
        else:
            tf.extract(member, path=resolved_dest)


def extract_tar_safely(
    tf: tarfile.TarFile,
    dest_dir: Path,
    *,
    force_fallback: bool = False,
) -> None:
    """Extract tar archive using PEP-706 filter='data' or safe fallback."""
    if not force_fallback and "filter" in inspect.signature(tf.extractall).parameters:
        tf.extractall(dest_dir, filter="data")
    else:
        _safe_extract_tar_fallback(tf, dest_dir)


def collect_pytest_baseline(
    repo_root: Path,
    baseline_commit: Optional[str] = None,
) -> Tuple[int, List[str]]:
    """Run pytest --collect-only -q against the committed baseline tree."""
    if baseline_commit:
        with tempfile.TemporaryDirectory(prefix="sdat-baseline-snap-") as tmp_dir:
            snap_dir = Path(tmp_dir) / "snapshot"
            snap_dir.mkdir(parents=True, exist_ok=True)
            arch = subprocess.run(
                ["git", "archive", "--format=tar", baseline_commit],
                cwd=repo_root,
                capture_output=True,
                check=True,
            )
            with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:*") as tf:
                extract_tar_safely(tf, snap_dir)
            return _collect_pytest_in_dir(snap_dir)
    return _collect_pytest_in_dir(repo_root)


def _collect_pytest_in_dir(target_dir: Path) -> Tuple[int, List[str]]:
    """Run pytest --collect-only -q in target_dir and return (test_count, sorted_test_files)."""
    if sys.version_info < (3, 11):
        cmd = [
            sys.executable,
            "-B",
            "-c",
            (
                "import sys, tomli, pytest; "
                "sys.modules.setdefault('tomllib', tomli); "
                "sys.exit(pytest.main(['--collect-only', '-q']))"
            ),
        ]
    else:
        cmd = [sys.executable, "-B", "-m", "pytest", "--collect-only", "-q"]
    res = subprocess.run(
        cmd,
        cwd=target_dir,
        capture_output=True,
        text=True,
        check=True,
    )
    m = re.search(r"(\d+)\s+tests?\s+collected", res.stdout)
    if not m:
        raise RuntimeError(f"Unable to parse pytest collected count from:\n{res.stdout}")
    test_count = int(m.group(1))
    test_files = sorted(
        {
            line.split("::", 1)[0].replace("\\", "/")
            for line in res.stdout.splitlines()
            if "::" in line and not line.startswith("=")
        }
    )
    return test_count, test_files


def generate_manifest(
    repo_root: Path,
    baseline_commit: str = DEFAULT_BASELINE_COMMIT,
    main_anchor: str = DEFAULT_MAIN_ANCHOR,
    baseline_label: str = DEFAULT_BASELINE_LABEL,
    generated_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the reproducible SDAT baseline manifest from Git objects."""
    _run_git(["cat-file", "-e", f"{baseline_commit}^{{commit}}"], repo_root)
    _run_git(["cat-file", "-e", f"{main_anchor}^{{commit}}"], repo_root)
    _run_git(["merge-base", "--is-ancestor", main_anchor, baseline_commit], repo_root)

    tree_entries = enumerate_git_tree(repo_root, baseline_commit)
    tracked_files: List[Dict[str, Any]] = []
    documentation_files: List[Dict[str, Any]] = []

    for rel_path, blob_sha in tree_entries:
        sha256, size_bytes = hash_git_blob(repo_root, blob_sha)
        record = {
            "path": rel_path,
            "sha256": sha256,
            "size_bytes": size_bytes,
            "git_blob": blob_sha,
        }
        tracked_files.append(record)
        if _is_doc_file(rel_path):
            documentation_files.append(dict(record))

    test_count, test_files = collect_pytest_baseline(repo_root, baseline_commit=baseline_commit)
    timestamp = generated_at or datetime.now(timezone.utc).isoformat()

    return {
        "schema_version": SCHEMA_VERSION,
        "baseline_label": baseline_label,
        "baseline_commit": baseline_commit,
        "original_main_anchor": main_anchor,
        "generation_method": "git ls-tree -r -z + git cat-file blob (exact committed bytes)",
        "generated_at": timestamp,
        "tracked_file_count": len(tracked_files),
        "tracked_files": tracked_files,
        "documentation_selection_policy": {
            "extensions": list(DOC_EXTENSIONS),
            "exact_filenames": list(DOC_EXACT_FILENAMES),
        },
        "documentation_file_count": len(documentation_files),
        "documentation_files": documentation_files,
        "pytest_baseline": {
            "test_count": test_count,
            "test_file_count": len(test_files),
            "test_files": test_files,
        },
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate reproducible SDAT baseline manifest.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent.parent.parent,
        help="Repository root path",
    )
    parser.add_argument(
        "--baseline-commit",
        default=DEFAULT_BASELINE_COMMIT,
        help="Approved baseline commit SHA",
    )
    parser.add_argument(
        "--main-anchor",
        default=DEFAULT_MAIN_ANCHOR,
        help="Original main anchor commit SHA",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "baseline_manifest.json",
        help="Output manifest JSON path",
    )
    args = parser.parse_args(argv)

    manifest = generate_manifest(
        repo_root=args.repo_root.resolve(),
        baseline_commit=args.baseline_commit,
        main_anchor=args.main_anchor,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"Generated {args.output} "
        f"(tracked={manifest['tracked_file_count']}, "
        f"docs={manifest['documentation_file_count']}, "
        f"tests={manifest['pytest_baseline']['test_count']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
