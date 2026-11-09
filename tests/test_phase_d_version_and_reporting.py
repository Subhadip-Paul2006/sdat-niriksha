"""Comprehensive test suite for Phase D: Version Centralization & AI Execution Mode Reporting."""

from __future__ import annotations

from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]

from sdat import __version__ as root_version
from sdat.ai import __version__ as ai_pkg_version
from sdat.ai.enrichment import enrich_findings, render_remediation_markdown
from sdat.ai.gateway import AIConfig, AIEnrichmentResult, RemediationItem
from sdat.models import Decision, DecisionStatus, Evidence, Priority
from sdat.orchestrator import run_audit_pipeline
from sdat.renderer.renderer import (
    SDAT_VERSION,
    render_gaps,
    render_inventory,
    render_misconfigurations,
)


def test_d1_authoritative_version_centralization():
    """All internal modules and templates reference the single authoritative package version."""
    assert root_version == "1.0.1"
    assert ai_pkg_version == root_version
    assert SDAT_VERSION == root_version

    # pyproject.toml matches
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    with open(pyproject_path, "rb") as f:
        pyproject_data = tomllib.load(f)
    assert pyproject_data["project"]["version"] == root_version

    # Markdown templates output the authoritative version
    sample_decisions = [
        Decision(
            concept_id="foundation.caching",
            concept_name="caching",
            status=DecisionStatus.IMPLEMENTED,
            confidence=0.9,
            priority=Priority.INFO,
            evidence=[Evidence(file="cache.py", line=1, snippet="import redis")],
        ),
        Decision(
            concept_id="foundation.circuit-breaker",
            concept_name="circuit-breaker",
            status=DecisionStatus.MISSING,
            confidence=0.85,
            priority=Priority.HIGH,
            gaps=["No breaker wrapper"],
            recommendation="Add pybreaker",
        ),
        Decision(
            concept_id="foundation.retries",
            concept_name="retries",
            status=DecisionStatus.MISCONFIGURED,
            confidence=0.88,
            priority=Priority.MEDIUM,
            misconfiguration="Retries without jitter",
        ),
    ]

    inv_md = render_inventory(sample_decisions, "/test")
    assert f"**SDAT version:** {root_version}" in inv_md

    gaps_md = render_gaps(sample_decisions, "/test")
    assert f"**SDAT version:** {root_version}" in gaps_md

    misconfig_md = render_misconfigurations(sample_decisions, "/test")
    assert f"**SDAT version:** {root_version}" in misconfig_md


def test_d2_mode_1_ai_disabled_via_no_ai(tmp_path: Path):
    """Mode 1: --no-ai produces 'Deterministic Mode (AI Disabled)' without claiming Live Inference."""
    sample_decisions = [
        Decision(
            concept_id="foundation.circuit-breaker",
            concept_name="circuit-breaker",
            status=DecisionStatus.MISSING,
            confidence=0.85,
            priority=Priority.HIGH,
            gaps=["No breaker"],
            recommendation="Add pybreaker",
        )
    ]

    result = enrich_findings(
        decisions=sample_decisions,
        target_root=str(tmp_path),
        enable_ai=False,
    )

    assert result.available is False
    assert result.provider == "deterministic"
    assert result.execution_mode == "Deterministic Mode (AI Disabled)"

    # Remediation report check
    rem_md = render_remediation_markdown(result, sample_decisions, str(tmp_path))
    assert "**AI Reasoning Engine:** Deterministic Mode (AI Disabled)" in rem_md
    assert "Live Inference" not in rem_md
    assert "Offline Cached" not in rem_md


def test_d2_mode_2_deterministic_fallback_when_provider_unavailable(tmp_path: Path):
    """Mode 2: AI enabled but no usable provider / missing credentials produces 'Deterministic Fallback'."""
    sample_decisions = [
        Decision(
            concept_id="foundation.retries",
            concept_name="retries",
            status=DecisionStatus.MISCONFIGURED,
            confidence=0.88,
            priority=Priority.HIGH,
            misconfiguration="No backoff",
        )
    ]

    # Explicit config with no credentials
    dummy_config = AIConfig(
        provider="openrouter",
        model="qwen/qwen-2.5-coder-32b-instruct",
        api_key=None,
    )

    result = enrich_findings(
        decisions=sample_decisions,
        target_root=str(tmp_path),
        enable_ai=True,
        ai_config=dummy_config,
    )

    assert result.available is False
    assert result.provider == "deterministic_fallback"
    assert result.execution_mode == "Deterministic Fallback"

    rem_md = render_remediation_markdown(result, sample_decisions, str(tmp_path))
    assert "**AI Reasoning Engine:** Deterministic Fallback" in rem_md
    assert "Live Inference" not in rem_md


def test_d2_mode_3_offline_cached_response(tmp_path: Path):
    """Mode 3: Cached AI response produces 'Offline Cached'."""
    cached_res = AIEnrichmentResult(
        available=True,
        provider="openrouter",
        model="qwen-2.5-coder",
        executive_summary="Cached architectural review summary.",
        remediations=[
            RemediationItem(
                concept_id="foundation.caching",
                concept_name="caching",
                status="implemented",
                severity="low",
                confidence=0.9,
                finding="Caching implemented",
                evidence=[],
                why_it_matters="Reduces DB latency",
                architectural_impact="Improves throughput",
                recommended_solution="Ensure TTL is set",
                implementation_steps=["Set TTL"],
                validation="Run cache benchmark",
            )
        ],
        is_cached=True,
    )

    assert cached_res.execution_mode == "Offline Cached"

    rem_md = render_remediation_markdown(cached_res, [], str(tmp_path))
    assert "**AI Reasoning Engine:** `qwen-2.5-coder` (Offline Cached Artifact)" in rem_md
    assert "Live Inference" not in rem_md


def test_d2_mode_4_live_inference_response(tmp_path: Path):
    """Mode 4: Successful live provider call produces 'Live Inference'."""
    live_res = AIEnrichmentResult(
        available=True,
        provider="openrouter",
        model="qwen-2.5-coder",
        executive_summary="Live architectural review summary.",
        remediations=[
            RemediationItem(
                concept_id="foundation.caching",
                concept_name="caching",
                status="implemented",
                severity="low",
                confidence=0.95,
                finding="Redis caching active",
                evidence=[],
                why_it_matters="Reduces latency",
                architectural_impact="High throughput",
                recommended_solution="Configure LRU maxmemory",
                implementation_steps=["Set maxmemory"],
                validation="Monitor Redis memory",
            )
        ],
        is_cached=False,
    )

    assert live_res.execution_mode == "Live Inference"

    rem_md = render_remediation_markdown(live_res, [], str(tmp_path))
    assert "**AI Reasoning Engine:** `qwen-2.5-coder` (Live Inference via Openrouter)" in rem_md
    assert "Offline Cached" not in rem_md


def test_d2_pipeline_inventory_banner_truthfulness(tmp_path: Path):
    """Orchestrator pipeline renders truthful inventory banner matching execution mode."""
    # Create simple project fixture
    proj_dir = tmp_path / "sample_app"
    proj_dir.mkdir()
    (proj_dir / "app.py").write_text("import redis\nclient = redis.Redis()", encoding="utf-8")
    out_dir = tmp_path / "reports"

    # Run audit pipeline with enable_ai=False
    _ = run_audit_pipeline(
        target_root=proj_dir,
        output_dir=out_dir,
        enable_ai=False,
    )

    inv_content = (out_dir / "01-inventory.md").read_text(encoding="utf-8")
    # Must NOT claim Live Inference
    assert "Live Inference" not in inv_content
    # Must describe Deterministic Mode
    assert "Deterministic Mode - AI Disabled" in inv_content or "Deterministic Mode" in inv_content
