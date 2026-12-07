"""
tests/e2e/framework.py — Standalone Lightweight E2E Test Framework for SDAT Phase 0.

Provides:
- Test registration decorators and execution engine.
- Shared fixtures, path helpers, and markdown/anchor parsers.
- Threshold validation and Rich / ASCII formatted summary reporting.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import traceback
import urllib.parse
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Set, Union

# Root paths
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SDAT_DIR = REPO_ROOT / ".sdat"
BASELINE_MANIFEST_FILENAME = "baseline_manifest.json"
DEFAULT_BASELINE_DIR = Path(__file__).resolve().parent / "baseline"

_ACTIVE_EXPLICIT_BASELINE_DIR: Optional[Path] = None


def set_active_baseline_dir(baseline_dir: Optional[Union[Path, str]]) -> None:
    """Set or clear the explicit CLI baseline directory for active E2E tests."""
    global _ACTIVE_EXPLICIT_BASELINE_DIR
    if baseline_dir is None or str(baseline_dir).strip() == "":
        _ACTIVE_EXPLICIT_BASELINE_DIR = None
    else:
        _ACTIVE_EXPLICIT_BASELINE_DIR = Path(baseline_dir)


def get_active_baseline_dir() -> Optional[Path]:
    """Return the active explicit CLI baseline directory, if configured."""
    return _ACTIVE_EXPLICIT_BASELINE_DIR


def resolve_baseline_dir(
    explicit_dir: Optional[Union[Path, str]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Path:
    """Resolve baseline directory using strict precedence:
    1. Explicit --baseline-dir option
    2. SDAT_BASELINE_DIR environment variable
    3. Repository-local version-controlled v1.2 baseline directory

    Explicitly supplied invalid paths fail immediately without fallback.
    """
    if explicit_dir is not None and str(explicit_dir).strip() != "":
        candidate = Path(explicit_dir)
        if not candidate.is_dir():
            raise FileNotFoundError(
                f"Explicit --baseline-dir does not exist or is not a directory: {candidate}"
            )
        manifest_path = candidate / BASELINE_MANIFEST_FILENAME
        if not manifest_path.is_file():
            raise FileNotFoundError(
                f"Explicit --baseline-dir is missing {BASELINE_MANIFEST_FILENAME}: {candidate}"
            )
        return candidate

    env_map = env if env is not None else os.environ
    env_dir = env_map.get("SDAT_BASELINE_DIR", "").strip()
    if env_dir:
        candidate = Path(env_dir)
        if not candidate.is_dir():
            raise FileNotFoundError(
                f"SDAT_BASELINE_DIR does not exist or is not a directory: {candidate}"
            )
        manifest_path = candidate / BASELINE_MANIFEST_FILENAME
        if not manifest_path.is_file():
            raise FileNotFoundError(
                f"SDAT_BASELINE_DIR is missing {BASELINE_MANIFEST_FILENAME}: {candidate}"
            )
        return candidate

    if not DEFAULT_BASELINE_DIR.is_dir():
        raise FileNotFoundError(
            f"Default repository baseline directory does not exist: {DEFAULT_BASELINE_DIR}"
        )
    if not (DEFAULT_BASELINE_DIR / BASELINE_MANIFEST_FILENAME).is_file():
        raise FileNotFoundError(
            f"Default repository baseline directory is missing {BASELINE_MANIFEST_FILENAME}: {DEFAULT_BASELINE_DIR}"
        )
    return DEFAULT_BASELINE_DIR


def load_baseline_manifest(
    baseline_dir: Optional[Union[Path, str]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Load and structurally validate baseline_manifest.json."""
    resolved_dir = resolve_baseline_dir(baseline_dir, env=env)
    manifest_path = resolved_dir / BASELINE_MANIFEST_FILENAME
    try:
        raw_text = manifest_path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed baseline manifest JSON at {manifest_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError(f"Baseline manifest root must be a JSON object: {manifest_path}")

    required_keys = (
        "schema_version",
        "baseline_label",
        "baseline_commit",
        "original_main_anchor",
        "generation_method",
        "generated_at",
        "tracked_file_count",
        "tracked_files",
        "documentation_file_count",
        "documentation_files",
        "pytest_baseline",
    )
    missing = [k for k in required_keys if k not in data]
    if missing:
        raise ValueError(f"Baseline manifest missing required keys {missing}: {manifest_path}")

    sha_re = re.compile(r"^[0-9a-f]{40}$")
    sha256_re = re.compile(r"^[0-9a-f]{64}$")

    if not isinstance(data["baseline_commit"], str) or not sha_re.match(data["baseline_commit"]):
        raise ValueError(f"Invalid baseline_commit SHA in manifest: {data['baseline_commit']!r}")
    if not isinstance(data["original_main_anchor"], str) or not sha_re.match(data["original_main_anchor"]):
        raise ValueError(
            f"Invalid original_main_anchor SHA in manifest: {data['original_main_anchor']!r}"
        )

    tracked_count = data["tracked_file_count"]
    if isinstance(tracked_count, bool) or not isinstance(tracked_count, int):
        raise ValueError("tracked_file_count must be an integer")
    tracked_files = data["tracked_files"]
    if not isinstance(tracked_files, list) or len(tracked_files) != tracked_count:
        raise ValueError("tracked_files count does not match tracked_file_count")
    for entry in tracked_files:
        if not isinstance(entry, dict) or "path" not in entry or "sha256" not in entry:
            raise ValueError(f"Invalid tracked_files entry: {entry!r}")
        if not isinstance(entry["sha256"], str) or not sha256_re.match(entry["sha256"]):
            raise ValueError(f"Invalid SHA-256 in tracked_files for {entry.get('path')!r}")

    doc_count = data["documentation_file_count"]
    if isinstance(doc_count, bool) or not isinstance(doc_count, int):
        raise ValueError("documentation_file_count must be an integer")
    doc_files = data["documentation_files"]
    if not isinstance(doc_files, list) or len(doc_files) != doc_count:
        raise ValueError("documentation_files count does not match documentation_file_count")
    for entry in doc_files:
        if not isinstance(entry, dict) or "path" not in entry or "sha256" not in entry:
            raise ValueError(f"Invalid documentation_files entry: {entry!r}")
        if not isinstance(entry["sha256"], str) or not sha256_re.match(entry["sha256"]):
            raise ValueError(f"Invalid SHA-256 in documentation_files for {entry.get('path')!r}")

    pytest_base = data["pytest_baseline"]
    if not isinstance(pytest_base, dict):
        raise ValueError("pytest_baseline must be a JSON object")
    test_count = pytest_base.get("test_count")
    if isinstance(test_count, bool) or not isinstance(test_count, int) or test_count < 0:
        raise ValueError("pytest_baseline.test_count must be a non-negative integer")
    if not isinstance(pytest_base.get("test_files"), list) or not all(
        isinstance(p, str) for p in pytest_base["test_files"]
    ):
        raise ValueError("pytest_baseline.test_files must be a list of strings")

    return data

# Minimum test count thresholds per tier
THRESHOLDS = {
    1: 60,
    2: 60,
    3: 15,
    4: 5,
}

# Overall test threshold across all tiers
TOTAL_THRESHOLD = 140


class LinkAnomalyKind(str, Enum):
    DEAD_FILE_LINK = "dead_file_link"
    BROKEN_ANCHOR_LINK = "broken_anchor_link"
    SELF_LINK = "self_link"


@dataclass(frozen=True)
class MarkdownLink:
    source_file: Path
    line_number: int
    link_text: str
    raw_target: str
    base_target: str
    anchor: str
    is_external: bool


@dataclass
class TestCaseResult:
    tier: int
    name: str
    description: str
    status: str  # "PASS", "FAIL", "SKIP"
    duration_seconds: float
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    milestone: Optional[int] = None


class TestRegistry:
    """Central registry for standalone E2E tests grouped by Tier."""

    _tests: Dict[int, List[Dict[str, Any]]] = {1: [], 2: [], 3: [], 4: []}

    @classmethod
    def register(
        cls,
        tier: int,
        name: str,
        description: str,
        milestone: Optional[int] = None,
    ):
        """Decorator to register a test function in a specific tier."""
        def decorator(func: Callable):
            cls._tests[tier].append({
                "tier": tier,
                "name": name,
                "description": description,
                "func": func,
                "milestone": milestone,
            })
            return func
        return decorator

    @classmethod
    def get_tests(
        cls,
        tier: Optional[int] = None,
        milestone: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve tests filtered by tier and/or milestone."""
        if tier is not None:
            tier_tests = list(cls._tests.get(tier, []))
        else:
            tier_tests = []
            for t in sorted(cls._tests.keys()):
                tier_tests.extend(cls._tests[t])

        if milestone is not None:
            return [t for t in tier_tests if t.get("milestone") == milestone]
        return tier_tests


class SkipTestException(Exception):
    """Exception raised when a test should be cleanly skipped (e.g. pending future milestone)."""
    pass


def skip_test(reason: str):
    """Cleanly mark the current test as skipped."""
    if os.environ.get("SDAT_STRICT_E2E") == "1":
        raise AssertionError(f"Strict mode failure: {reason}")
    raise SkipTestException(reason)


def compute_sha256(file_path: Path) -> str:
    """Compute hex-encoded SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def parse_metadata_table(text: str) -> Dict[str, str]:
    """Parse Markdown frontmatter/metadata table into key-value dictionary."""
    metadata: Dict[str, str] = {}
    lines = text.splitlines()
    in_table = False
    for line in lines:
        line_clean = line.strip()
        if "| Metadata | Details |" in line_clean or "| Metadata | Description |" in line_clean:
            in_table = True
            continue
        if in_table:
            if not line_clean.startswith("|"):
                break
            parts = [p.strip() for p in line_clean.strip("|").split("|")]
            if len(parts) >= 2 and not parts[0].startswith(":-"):
                key = parts[0].replace("*", "").strip()
                val = parts[1].strip()
                if key:
                    metadata[key] = val
    return metadata


def slugify_heading(heading_text: str) -> str:
    """Normalize heading text to GitHub-Flavored Markdown (GFM) anchor slug."""
    clean = re.sub(r"^#+\s*", "", heading_text)
    clean = re.sub(r"<[^>]+>", "", clean)
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    clean = re.sub(r"[*_`~]", "", clean)
    clean = clean.strip().lower()
    clean = clean.replace("&", "")
    clean = re.sub(r"[^\w\s-]", "", clean)
    slug = re.sub(r"\s+", "-", clean).strip("-")
    return slug


def extract_headings_and_anchors(file_path: Path) -> Set[str]:
    """Extract all valid anchor slugs and HTML anchor IDs from a Markdown file."""
    anchors: Set[str] = set()
    text = file_path.read_text(encoding="utf-8")

    # Strip multi-line code blocks
    text_no_code = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text_no_code = re.sub(r"~~~.*?~~~", "", text_no_code, flags=re.DOTALL)

    heading_counts: Dict[str, int] = {}

    for line in text_no_code.splitlines():
        line = line.strip()
        m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if m:
            heading_content = m.group(2).strip()
            base_slug = slugify_heading(heading_content)
            if not base_slug:
                continue
            count = heading_counts.get(base_slug, 0)
            slug = base_slug if count == 0 else f"{base_slug}-{count}"
            heading_counts[base_slug] = count + 1
            anchors.add(slug)

        # Also extract HTML anchor tags: <a id="..." or <a name="...">
        for html_anchor in re.finditer(
            r'<a\s+[^>]*(?:id|name)=["\']([^"\']+)["\']', line, flags=re.IGNORECASE
        ):
            anchors.add(html_anchor.group(1))

    return anchors


def extract_links(file_path: Path) -> List[MarkdownLink]:
    """Tokenize Markdown file and extract all inline links, ignoring code blocks."""
    links: List[MarkdownLink] = []
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    in_code_block = False
    for line_idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue

        # Ignore inline code spans
        line_clean = re.sub(r"`[^`]*`", "", line)

        for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", line_clean):
            link_text = m.group(1).strip()
            raw_target = m.group(2).strip()

            target = raw_target.split()[0] if raw_target else ""
            target = target.strip('"\'')
            target = urllib.parse.unquote(target)

            is_external = target.startswith(("http://", "https://", "mailto:", "ftp:", "ssh:"))
            base_part, _, anchor_part = target.partition("#")

            links.append(
                MarkdownLink(
                    source_file=file_path,
                    line_number=line_idx,
                    link_text=link_text,
                    raw_target=raw_target,
                    base_target=base_part.strip(),
                    anchor=anchor_part.strip(),
                    is_external=is_external,
                )
            )
    return links


class TestSuiteRunner:
    """Executes registered tests and formats comprehensive summary reports."""

    def __init__(
        self,
        verbose: bool = False,
        skip_slow_pytest: bool = False,
        strict: bool = False,
        baseline_dir: Optional[Path] = None,
        milestone: Optional[int] = None,
    ):
        self.verbose = verbose
        self.skip_slow_pytest = skip_slow_pytest
        self.strict = strict
        if strict:
            os.environ["SDAT_STRICT_E2E"] = "1"
        set_active_baseline_dir(baseline_dir)
        self.baseline_dir = resolve_baseline_dir(baseline_dir)
        self.milestone = milestone
        self.results: List[TestCaseResult] = []

    def run_tier(self, tier: int) -> List[TestCaseResult]:
        """Execute all tests in a given tier and assert minimum thresholds."""
        tests = TestRegistry.get_tests(tier=tier, milestone=self.milestone)
        min_threshold = THRESHOLDS.get(tier, 0)

        # Threshold assertion on registered test count (enforced when not filtering by milestone)
        if self.milestone is None and len(tests) < min_threshold:
            print(
                f"FATAL: Tier {tier} registered only {len(tests)} tests, below required threshold of {min_threshold}!",
                file=sys.stderr,
            )
            sys.exit(1)

        tier_results: List[TestCaseResult] = []
        for t in tests:
            start_time = time.time()
            name = t["name"]
            desc = t["description"]
            func = t["func"]
            m_num = t.get("milestone")

            # Check if slow pytest should be skipped
            if self.skip_slow_pytest and "full_pytest" in name:
                duration = time.time() - start_time
                res = TestCaseResult(
                    tier=tier,
                    name=name,
                    description=desc,
                    status="SKIP",
                    duration_seconds=duration,
                    error_message="Skipped via --skip-slow-pytest flag (runs collection check instead)",
                    milestone=m_num,
                )
                tier_results.append(res)
                if self.verbose:
                    print(f"  [SKIP] Tier {tier} - {name} (fast mode)")
                continue

            try:
                # Pass runner instance or context if expected
                func()
                duration = time.time() - start_time
                res = TestCaseResult(
                    tier=tier,
                    name=name,
                    description=desc,
                    status="PASS",
                    duration_seconds=duration,
                    milestone=m_num,
                )
            except SkipTestException as e:
                duration = time.time() - start_time
                res = TestCaseResult(
                    tier=tier,
                    name=name,
                    description=desc,
                    status="SKIP",
                    duration_seconds=duration,
                    error_message=str(e),
                    milestone=m_num,
                )
            except Exception as e:
                duration = time.time() - start_time
                tb = traceback.format_exc()
                res = TestCaseResult(
                    tier=tier,
                    name=name,
                    description=desc,
                    status="FAIL",
                    duration_seconds=duration,
                    error_message=str(e),
                    stack_trace=tb,
                    milestone=m_num,
                )

            tier_results.append(res)

            if self.verbose:
                symbol = "[OK]" if res.status == "PASS" else "[SKIP]" if res.status == "SKIP" else "[FAIL]"
                print(f"  {symbol} Tier {tier} - {name} ({duration:.2f}s)")
                if res.status == "FAIL":
                    print(f"      ERROR: {res.error_message}")
                elif res.status == "SKIP":
                    print(f"      NOTE: {res.error_message}")

        self.results.extend(tier_results)
        return tier_results

    def print_summary(self) -> int:
        """Render summary table and return process exit code (0 = success, 1 = failure)."""
        try:
            from rich.console import Console
            from rich.table import Table
            console = Console()
            use_rich = True
        except ImportError:
            use_rich = False

        tier_stats: Dict[int, Dict[str, Any]] = {}
        for tier in [1, 2, 3, 4]:
            t_res = [r for r in self.results if r.tier == tier]
            if not t_res:
                continue
            passed = len([r for r in t_res if r.status == "PASS"])
            failed = len([r for r in t_res if r.status == "FAIL"])
            skipped = len([r for r in t_res if r.status == "SKIP"])
            total = len(t_res)
            thresh = THRESHOLDS.get(tier, 0)
            status_str = "PASS" if failed == 0 and (total >= thresh or self.milestone is not None) else "FAIL"
            tier_stats[tier] = {
                "total": total,
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "threshold": thresh,
                "status": status_str,
            }

        tier_names = {
            1: "Core Navigation & Guidelines (Feature Coverage)",
            2: "Swarm, Hooks & Boundaries (Corner & Negative)",
            3: "Commands, Workflows & Skills (Link Integrity)",
            4: "Real-World Acceptance Scenarios",
        }

        if use_rich:
            table = Table(title="SDAT / NIRĪKṢĀ v1.2 — Standalone E2E Test Suite Results")
            table.add_column("Tier", justify="center", style="cyan")
            table.add_column("Description", style="magenta")
            table.add_column("Executed", justify="right")
            table.add_column("Passed", justify="right", style="green")
            table.add_column("Failed", justify="right", style="red")
            table.add_column("Skipped", justify="right", style="yellow")
            table.add_column("Threshold", justify="right")
            table.add_column("Status", justify="center", style="bold")

            for t, stats in tier_stats.items():
                stat_style = "bold green" if stats["status"] == "PASS" else "bold red"
                table.add_row(
                    f"Tier {t}",
                    tier_names.get(t, ""),
                    str(stats["total"]),
                    str(stats["passed"]),
                    str(stats["failed"]),
                    str(stats["skipped"]),
                    f">={stats['threshold']}",
                    f"[{stat_style}]{stats['status']}[/{stat_style}]",
                )

            console.print(table)
        else:
            print("\n" + "=" * 88)
            print(" SDAT / NIRĪKṢĀ v1.2 — Standalone E2E Test Suite Results")
            print("=" * 88)
            print(f"{'Tier':<8} | {'Executed':<8} | {'Passed':<8} | {'Failed':<8} | {'Skipped':<8} | {'Threshold':<10} | {'Status':<8}")
            print("-" * 88)
            for t, stats in tier_stats.items():
                print(
                    f"Tier {t:<3} | {stats['total']:<8} | {stats['passed']:<8} | "
                    f"{stats['failed']:<8} | {stats['skipped']:<8} | "
                    f">={stats['threshold']:<8} | {stats['status']:<8}"
                )
            print("=" * 88)

        total_failed = sum(s["failed"] for s in tier_stats.values())
        total_executed = sum(s["total"] for s in tier_stats.values())
        total_passed = sum(s["passed"] for s in tier_stats.values())

        if total_failed > 0:
            print(f"\n[FAIL] {total_failed} test(s) failed in E2E suite.")
            for r in self.results:
                if r.status == "FAIL":
                    print(f"\n--- FAILED: Tier {r.tier} - {r.name} ---")
                    print(f"Description: {r.description}")
                    print(f"Error: {r.error_message}")
                    if r.stack_trace and self.verbose:
                        print(r.stack_trace)
            return 1

        print(f"\n[SUCCESS] E2E Suite Completed: {total_passed} passed, {total_executed} total registered/executed.")
        return 0
