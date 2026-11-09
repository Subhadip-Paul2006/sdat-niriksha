"""Centralized filesystem utilities and safe directory-pruned traversal for SDAT."""

from __future__ import annotations

import os
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Set

DEFAULT_PRUNED_DIRECTORIES: frozenset[str] = frozenset({
    "node_modules",
    ".next",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".sdat_cache",
    ".sdat-cache",
    ".gemini",
    ".kilo",
    "build",
    "dist",
    "vendor",
})


def safe_walk(
    root: Path | str,
    exclude_dirs: Set[str] | Sequence[str] | None = None,
    follow_symlinks: bool = False,
) -> Iterator[tuple[Path, list[str], list[str]]]:
    """Safely traverse a directory tree top-down, pruning excluded subtrees before descent.

    Args:
        root: Root directory to traverse.
        exclude_dirs: Optional additional directory names to exclude.
        follow_symlinks: Whether to traverse directory symlinks (default: False to avert loops).

    Yields:
        (current_dir_path, dirnames_remaining, filenames_in_dir)
    """
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        return

    prune_set = set(DEFAULT_PRUNED_DIRECTORIES)
    if exclude_dirs:
        prune_set.update(exclude_dirs)

    for dirpath, dirnames, filenames in os.walk(
        str(root_path),
        topdown=True,
        followlinks=follow_symlinks,
    ):
        # Pruning dirnames in-place instructs os.walk NOT to recurse into those subdirectories.
        dirnames[:] = [
            d for d in dirnames
            if d not in prune_set and not d.startswith(".git")
        ]
        yield Path(dirpath), dirnames, filenames


def safe_find_files(
    root: Path | str,
    extensions: Set[str] | Sequence[str] | None = None,
    exclude_dirs: Set[str] | Sequence[str] | None = None,
    follow_symlinks: bool = False,
) -> list[Path]:
    """Find all matching files under root while pruning excluded directories at descent.

    Args:
        root: Root directory to search.
        extensions: Optional sequence or set of file extensions (with or without leading dot).
        exclude_dirs: Optional additional directory names to exclude.
        follow_symlinks: Whether to follow directory symlinks (default: False).

    Returns:
        Sorted list of matching Path instances.
    """
    ext_set = {ext.lower().lstrip(".") for ext in extensions} if extensions else None
    results: list[Path] = []
    for dirpath, _, filenames in safe_walk(root, exclude_dirs=exclude_dirs, follow_symlinks=follow_symlinks):
        for fname in filenames:
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            if ext_set is None or ext in ext_set:
                results.append(dirpath / fname)
    return sorted(results)
