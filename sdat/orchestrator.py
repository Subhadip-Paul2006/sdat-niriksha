"""SDAT Orchestrator — wires together discovery, scanning, rule evaluation, and reporting.

Pipeline:
1. Discover files in the target directory.
2. Scan each file to produce Signals.
3. Run the Rule Engine to produce Decisions.
4. Render reports (inventory, gaps, misconfigurations).
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Set

from sdat.models import FileSignals, Decision, DecisionStatus, Evidence
from sdat.rules.engine import build_decisions
from sdat.renderer.renderer import (
    render_inventory,
    render_gaps,
    render_misconfigurations,
)


def _resolve_target(target: str | Path) -> Path:
    """Resolve a target path to an absolute Path, rejecting dangerous roots."""
    p = Path(target).resolve()
    # Reject drive roots (e.g., C:\) as too broad / dangerous
    if p.parent == p or str(p) in (r"\\", "/"):
        raise PermissionError(f"Target path too broad or unsafe: {p}")
    return p


@dataclass(frozen=True)
class AuditResult:
    """Final output of an SDAT audit run."""
    target_root: str
    timestamp: str
    decisions: List[Decision] = field(default_factory=list)
    inventory_path: Optional[str] = None
    gaps_path: Optional[str] = None
    misconfigurations_path: Optional[str] = None

    @property
    def total_decisions(self) -> int:
        return len(self.decisions)

    @property
    def implemented_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.IMPLEMENTED)

    @property
    def missing_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.MISSING)

    @property
    def misconfigured_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.MISCONFIGURED)


# ─────────────────────────────────────────────────────────────────────────────
# File discovery (generic)
# ─────────────────────────────────────────────────────────────────────────────

def discover_files(
    target_root: str | Path,
    extensions: Set[str],
    exclude_dirs: Optional[Set[str]] = None,
) -> List[Path]:
    """Return all files under *target_root* matching one of *extensions*."""
    if exclude_dirs is None:
        exclude_dirs = {"venv", ".venv", "__pycache__", "node_modules", ".git", "dist", "build"}
    root = Path(target_root)
    if not root.exists():
        return []
    return [
        f
        for f in root.rglob("*")
        if f.is_file()
        and f.suffix.lower().lstrip(".") in extensions
        and not any(part in exclude_dirs for part in f.parts)
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────────────────────────────────────

def run_audit_pipeline(
    target_root: str | Path,
    output_dir: str | Path,
    project_type: str = "backend",
) -> AuditResult:
    """Run a complete SDAT audit and write reports to *output_dir*.

    Args:
        target_root: Root of the project to audit.
        output_dir:   Directory to write report files into.
        project_type: Project category (backend, frontend, ml, etc.).

    Returns:
        AuditResult with paths and counts.
    """
    target_root = _resolve_target(target_root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Phase 1: Scan — discover and scan files
    file_signals: List[FileSignals] = []

    # Python files
    py_files = discover_files(target_root, {"py"})
    for f in py_files:
        try:
            from sdat.scanners.python import _scan_python_file
            sigs = _scan_python_file(f)
            if sigs:
                file_signals.append(FileSignals(file=str(f), signals=sigs))
        except Exception:
            continue

    # JavaScript/TypeScript files (stub for now)
    js_files = discover_files(target_root, {"js", "ts", "jsx", "tsx"})
    for f in js_files:
        try:
            from sdat.scanners.javascript import _scan_javascript_file
            sigs = _scan_javascript_file(f)
            if sigs:
                file_signals.append(FileSignals(file=str(f), signals=sigs))
        except Exception:
            continue

    # Phase 2: Rule Engine — convert signals to decisions
    decisions = build_decisions(file_signals, project_type=project_type)

    # Phase 3: Render reports
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    inventory_md = render_inventory(decisions, str(target_root))
    gaps_md = render_gaps(decisions, str(target_root))
    misconfig_md = render_misconfigurations(decisions, str(target_root))

    inv_path = output_dir / "01-inventory.md"
    gaps_path = output_dir / "02-gaps.md"
    misconfig_path = output_dir / "03-misconfigurations.md"

    inv_path.write_text(inventory_md, encoding="utf-8")
    gaps_path.write_text(gaps_md, encoding="utf-8")
    misconfig_path.write_text(misconfig_md, encoding="utf-8")

    return AuditResult(
        target_root=str(target_root),
        timestamp=timestamp,
        decisions=decisions,
        inventory_path=str(inv_path),
        gaps_path=str(gaps_path),
        misconfigurations_path=str(misconfig_path),
    )
