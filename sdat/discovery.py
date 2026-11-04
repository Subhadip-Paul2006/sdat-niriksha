"""Target project and tool root discovery for SDAT.

Handles distinguishing the SDAT tool repository from the target project being audited,
supporting standalone clone, Git submodule, and nested directory usage scenarios.

Invariants:
1. Never accidentally audit the SDAT source repository merely because the CLI
   was launched from within its directory.
2. In a Git submodule / nested checkout (<host_project>/.system-design-tool/),
   detect the enclosing host project and infer it when unambiguous.
3. Allow an explicitly supplied target path to override automatic detection.
4. If ambiguous or launched inside standalone SDAT, ask the user or raise an error.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from sdat.resources.resolver import find_source_repo_root

# Common marker files/directories that identify a software project root
PROJECT_MARKERS = (
    ".git",
    "pyproject.toml",
    "setup.py",
    "requirements.txt",
    "package.json",
    "tsconfig.json",
    "go.mod",
    "Cargo.toml",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "composer.json",
    "Gemfile",
    "CMakeLists.txt",
    "Makefile",
    "src",
)


@dataclass(frozen=True)
class TargetDiscoveryResult:
    """Result of target project discovery."""

    resolved_target: Path
    tool_root: Optional[Path]
    is_tool_repo: bool
    is_submodule_or_nested: bool
    enclosing_host_project: Optional[Path]
    confidence: float
    detection_note: str

    @property
    def is_safe_to_audit(self) -> bool:
        """Return False if resolved_target points directly to the SDAT tool repo itself."""
        if self.tool_root is not None:
            try:
                if self.resolved_target.resolve() == self.tool_root.resolve():
                    return False
            except Exception:
                pass
        return True


def is_sdat_tool_repo(path: Path) -> bool:
    """Return True if path appears to be the SDAT repository itself."""
    try:
        resolved = path.resolve()
        # Markers specific to the SDAT codebase
        if (resolved / "sdat").is_dir() and (resolved / "config" / "sdat.config.yaml").is_file():
            return True
    except Exception:
        pass
    return False


def find_enclosing_project(start_dir: Path, max_depth: int = 3) -> Optional[Path]:
    """Search upward from start_dir for an enclosing host software project."""
    try:
        curr = start_dir.resolve().parent
        for _ in range(max_depth):
            if curr == curr.parent:
                break
            # Skip if curr is another SDAT tool root
            if is_sdat_tool_repo(curr):
                curr = curr.parent
                continue
            # Check for project markers
            for marker in PROJECT_MARKERS:
                marker_path = curr / marker
                if marker_path.exists():
                    return curr
            curr = curr.parent
    except Exception:
        pass
    return None


def discover_target_project(
    explicit_target: str | Path | None = None,
    cwd: Path | None = None,
) -> TargetDiscoveryResult:
    """Discover and resolve the target project according to strict safety rules.

    Args:
        explicit_target: Explicit path provided by CLI or user (overrides inference).
        cwd: Current working directory (defaults to Path.cwd()).

    Returns:
        TargetDiscoveryResult detailing the resolved target and safety invariants.
    """
    working_dir = (cwd or Path.cwd()).resolve()
    tool_root = find_source_repo_root()

    # 1. Explicit target provided
    if explicit_target is not None:
        target_path = Path(explicit_target).resolve()
        if not target_path.exists():
            raise FileNotFoundError(f"Specified target path does not exist: {explicit_target}")
        if not target_path.is_dir():
            raise NotADirectoryError(f"Specified target path is not a directory: {explicit_target}")

        is_tool = tool_root is not None and target_path == tool_root
        enclosing = find_enclosing_project(target_path) if is_tool else None

        return TargetDiscoveryResult(
            resolved_target=target_path,
            tool_root=tool_root,
            is_tool_repo=is_tool,
            is_submodule_or_nested=enclosing is not None,
            enclosing_host_project=enclosing,
            confidence=1.0 if not is_tool else 0.2,
            detection_note="Explicitly provided by user/CLI."
            if not is_tool
            else "Explicitly specified path points to SDAT repository itself.",
        )

    # 2. No explicit target: inspect working directory and tool repository location
    is_cwd_tool = is_sdat_tool_repo(working_dir)

    if not is_cwd_tool:
        # User is running from their own project directory (e.g. /my-project)
        # and invoked python path/to/sdat/cli.py or a local venv entrypoint
        return TargetDiscoveryResult(
            resolved_target=working_dir,
            tool_root=tool_root,
            is_tool_repo=False,
            is_submodule_or_nested=False,
            enclosing_host_project=None,
            confidence=0.95,
            detection_note=f"Inferred from current working directory: {working_dir}",
        )

    # 3. User is running from INSIDE the SDAT tool directory (e.g., .system-design-tool/)
    enclosing = find_enclosing_project(working_dir)
    if enclosing is not None:
        # Submodule or nested clone inside host project!
        return TargetDiscoveryResult(
            resolved_target=enclosing,
            tool_root=tool_root or working_dir,
            is_tool_repo=True,
            is_submodule_or_nested=True,
            enclosing_host_project=enclosing,
            confidence=0.90,
            detection_note=(
                f"SDAT launched from submodule/nested directory '{working_dir.name}'. "
                f"Inferred enclosing host project: {enclosing}"
            ),
        )

    # 4. Standalone SDAT repository checkout with no parent project
    return TargetDiscoveryResult(
        resolved_target=working_dir,
        tool_root=tool_root or working_dir,
        is_tool_repo=True,
        is_submodule_or_nested=False,
        enclosing_host_project=None,
        confidence=0.10,
        detection_note=(
            "Running inside standalone SDAT repository with no enclosing host project. "
            "A target project must be explicitly specified."
        ),
    )
