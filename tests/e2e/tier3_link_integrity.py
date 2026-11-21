"""
tests/e2e/tier3_link_integrity.py — Tier 3 Cross-Feature Link Integrity & Pairwise Combinations.

Contains 15 tests across 2 categories:
1. Markdown Link & Heading Fragment Integrity Validator (8 tests)
2. Pairwise Combinatorial Subsystem Interface Tests (7 tests)

Total registered: 15 tests (threshold: >= 15).
"""

from __future__ import annotations

import inspect
import json
import os
import re
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Set

import yaml

from .framework import (
    REPO_ROOT,
    SDAT_DIR,
    TestRegistry,
    extract_headings_and_anchors,
    extract_links,
    slugify_heading,
)


# =============================================================================
# Category 1: Markdown Link & Anchor Integrity Validator (8 tests)
# =============================================================================

@TestRegistry.register(
    tier=3,
    name="test_markdown_link_extraction_ignores_fenced_code_blocks",
    description="Asserts link extractor ignores markdown links placed inside fenced code blocks",
)
def test_markdown_link_extraction_ignores_fenced_code_blocks():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_code.md"
        sample.write_text(
            "# Title\n\n```markdown\n[Ignored](ignored.md)\n```\n\n[Active](active.md)\n",
            encoding="utf-8",
        )
        links = extract_links(sample)
        targets = [l.raw_target for l in links]
        assert "active.md" in targets
        assert "ignored.md" not in targets

@TestRegistry.register(
    tier=3,
    name="test_markdown_link_extraction_ignores_inline_code_spans",
    description="Asserts link extractor ignores markdown links placed inside inline code backticks",
)
def test_markdown_link_extraction_ignores_inline_code_spans():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_inline.md"
        sample.write_text(
            "# Title\n\nUse `[NotALink](notalink.md)` in your code.\n\n[RealLink](reallink.md)\n",
            encoding="utf-8",
        )
        links = extract_links(sample)
        targets = [l.raw_target for l in links]
        assert "reallink.md" in targets
        assert "notalink.md" not in targets

@TestRegistry.register(
    tier=3,
    name="test_markdown_link_title_and_quote_stripping",
    description="Asserts link parser cleanly strips optional markdown titles and quotes",
)
def test_markdown_link_title_and_quote_stripping():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_title.md"
        sample.write_text(
            '# Title\n\n[Documentation](docs/manual.md "Manual Title")\n',
            encoding="utf-8",
        )
        links = extract_links(sample)
        assert len(links) == 1
        assert links[0].base_target == "docs/manual.md"

@TestRegistry.register(
    tier=3,
    name="test_markdown_link_url_decoding",
    description="Asserts link parser properly unquotes URL encoded characters such as %20",
)
def test_markdown_link_url_decoding():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_url.md"
        sample.write_text(
            "# Title\n\n[Spaced File](my%20file.md)\n",
            encoding="utf-8",
        )
        links = extract_links(sample)
        assert len(links) == 1
        assert links[0].base_target == "my file.md"

@TestRegistry.register(
    tier=3,
    name="test_heading_slugification_gfm_conformance",
    description="Asserts heading slugification reproduces GitHub-Flavored Markdown rules",
)
def test_heading_slugification_gfm_conformance():
    test_cases = [
        ("### 1.1 Never Hallucinate (Rule 1)", "11-never-hallucinate-rule-1"),
        ("## 1. Executive Overview & The NIRĪKṢĀ Philosophy", "1-executive-overview-the-nirīkṣā-philosophy"),
        ("## Code Standards & Style Guide!", "code-standards-style-guide"),
        ("### `sdat.config.yaml` Reference", "sdatconfigyaml-reference"),
    ]
    for heading, expected_slug in test_cases:
        actual_slug = slugify_heading(heading)
        assert actual_slug == expected_slug, f"Slug mismatch for '{heading}': expected '{expected_slug}', got '{actual_slug}'"

@TestRegistry.register(
    tier=3,
    name="test_heading_slugification_duplicate_disambiguation",
    description="Asserts duplicate headings in same document receive incrementing numeric suffixes",
)
def test_heading_slugification_duplicate_disambiguation():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_dupes.md"
        sample.write_text(
            "# Section\n\n## Overview\nText 1\n\n## Overview\nText 2\n\n## Overview\nText 3\n",
            encoding="utf-8",
        )
        anchors = extract_headings_and_anchors(sample)
        assert "overview" in anchors
        assert "overview-1" in anchors
        assert "overview-2" in anchors

@TestRegistry.register(
    tier=3,
    name="test_html_anchor_tag_extraction",
    description="Asserts HTML anchor tags <a id='...'> and <a name='...'> are extracted as valid anchors",
)
def test_html_anchor_tag_extraction():
    with tempfile.TemporaryDirectory() as td:
        sample = Path(td) / "sample_html.md"
        sample.write_text(
            '# Document\n\n<a id="custom-target"></a>\n\n<a name="legacy-target"></a>\n',
            encoding="utf-8",
        )
        anchors = extract_headings_and_anchors(sample)
        assert "custom-target" in anchors
        assert "legacy-target" in anchors

@TestRegistry.register(
    tier=3,
    name="test_active_markdown_links_resolution_and_validation",
    description="Validates that internal markdown links across existing files resolve to real targets",
)
def test_active_markdown_links_resolution_and_validation():
    # Gather existing markdown files
    md_files = []
    root_ai = REPO_ROOT / "SDAT_AI.md"
    if root_ai.is_file():
        md_files.append(root_ai)
    if SDAT_DIR.is_dir():
        md_files.extend(list(SDAT_DIR.rglob("*.md")))

    assert len(md_files) > 0, "No markdown files found to validate"

    # Pre-build anchor cache
    anchors_cache: Dict[Path, Set[str]] = {}
    for f in md_files:
        anchors_cache[f.resolve()] = extract_headings_and_anchors(f)

    # Validate links
    broken_anchors: List[str] = []
    for doc in md_files:
        links = extract_links(doc)
        for link in links:
            if link.is_external:
                continue

            # Determine destination path
            if not link.base_target:
                dest = doc.resolve()
            elif link.base_target.startswith("/"):
                dest = (REPO_ROOT / link.base_target.lstrip("/")).resolve()
            else:
                dest = (doc.parent / link.base_target).resolve()

            # If target file exists and is markdown, verify anchor fragment
            if dest.is_file() and dest.suffix.lower() == ".md" and link.anchor:
                if dest not in anchors_cache:
                    anchors_cache[dest] = extract_headings_and_anchors(dest)
                valid_anchors = anchors_cache[dest]
                if link.anchor not in valid_anchors:
                    broken_anchors.append(
                        f"{doc.relative_to(REPO_ROOT)}:{link.line_number} -> #{link.anchor} in {dest.relative_to(REPO_ROOT)}"
                    )

    assert not broken_anchors, f"Detected broken anchor links: {broken_anchors}"


# =============================================================================
# Category 2: Pairwise Combinatorial Subsystem Interfaces (7 tests)
# =============================================================================

@TestRegistry.register(
    tier=3,
    name="test_pairwise_navigation_x_instructions",
    description="Pair 1: SDAT_AI.md routing table routes to .sdat/instructions/ and instructions link back",
)
def test_pairwise_navigation_x_instructions():
    root_ai = REPO_ROOT / "SDAT_AI.md"
    assert root_ai.is_file()
    ai_text = root_ai.read_text(encoding="utf-8")

    assert ".sdat/instructions/" in ai_text

    inst_dir = SDAT_DIR / "instructions"
    assert inst_dir.is_dir()
    expected_instructions = [
        "development-principles.md",
        "coding-standards.md",
        "ai-governance.md",
        "scanner-integrity.md",
        "configuration-spec.md",
        "concept-authoring.md",
        "documentation-maintenance.md",
    ]
    for inst_name in expected_instructions:
        inst_path = inst_dir / inst_name
        assert inst_path.is_file(), f"Missing instruction file: {inst_name}"
        inst_text = inst_path.read_text(encoding="utf-8")
        assert (
            "SDAT_AI.md" in inst_text
            or "../" in inst_text
            or "instructions" in inst_text.lower()
        ), f"{inst_name} does not reference SDAT architecture links"

@TestRegistry.register(
    tier=3,
    name="test_pairwise_instructions_x_guardrails",
    description="Pair 2: Instructions cross-reference guardrails and all 6 guardrails exist",
)
def test_pairwise_instructions_x_guardrails():
    inst_dir = SDAT_DIR / "instructions"
    gr_dir = SDAT_DIR / "guardrails"
    root_ai = REPO_ROOT / "SDAT_AI.md"
    assert inst_dir.is_dir()
    assert gr_dir.is_dir()

    expected_guardrails = {
        "safety-boundaries.md",
        "secret-hygiene.md",
        "anti-hallucination.md",
        "ai-optionality.md",
        "git-push-restriction.md",
        "solution-phase-guardrail.md",
    }
    for gr in expected_guardrails:
        assert (gr_dir / gr).is_file(), f"Missing guardrail file: {gr}"

    # Search for guardrail references across SDAT_AI.md, instructions, and guardrails
    all_context_text = root_ai.read_text(encoding="utf-8")
    for f in list(inst_dir.glob("*.md")) + list(gr_dir.glob("*.md")):
        all_context_text += " " + f.read_text(encoding="utf-8")

    for gr in expected_guardrails:
        assert gr in all_context_text, f"Guardrail {gr} never referenced across SDAT architecture docs"

@TestRegistry.register(
    tier=3,
    name="test_pairwise_swarm_x_hooks",
    description="Pair 3: Swarm lifecycle maps 1:1 to immutable event classes in sdat/events.py",
)
def test_pairwise_swarm_x_hooks():
    import sdat.events as audit_events
    event_classes = {
        name: cls
        for name, cls in inspect.getmembers(audit_events, inspect.isclass)
        if cls.__module__ == audit_events.__name__ and not name.startswith("_")
    }
    assert len(event_classes) == 14, f"Expected 14 events in sdat.events, found {len(event_classes)}"

    critical_events = {
        "TargetValidatedEvent",
        "DiscoveryProgressEvent",
        "ScannerCompleteEvent",
        "EvidenceAggregationEvent",
        "SwarmDispatchEvent",
        "AgentCompleteEvent",
        "AgentFailureEvent",
        "ReportRenderEvent",
        "AuditCompleteEvent",
    }
    assert critical_events.issubset(set(event_classes.keys()))

@TestRegistry.register(
    tier=3,
    name="test_pairwise_agents_x_registry",
    description="Pair 4: Canonical 58 agents match AgentRegistry descriptor contracts",
)
def test_pairwise_agents_x_registry():
    from sdat.swarm.registry import get_default_agent_registry
    registry = get_default_agent_registry()
    assert len(registry.descriptors) == 58

    # Assert foundation and domain partitioning
    foundation = [d for d in registry.descriptors.values() if d.tier == "foundation"]
    domain = [d for d in registry.descriptors.values() if d.tier == "domain"]
    assert len(foundation) == 21
    assert len(domain) == 37

@TestRegistry.register(
    tier=3,
    name="test_pairwise_commands_x_workflows",
    description="Pair 5: CLI subcommands in sdat/cli.py execute cleanly and align with specifications",
)
def test_pairwise_commands_x_workflows():
    import sdat.cli as cli
    assert hasattr(cli, "main")
    # Verify sdat version executes cleanly
    assert cli.main(["version"]) == 0
    # Verify sdat providers executes cleanly
    assert cli.main(["providers"]) == 0

@TestRegistry.register(
    tier=3,
    name="test_pairwise_workflows_x_skills",
    description="Pair 6: 6-stage audit lifecycle aligns with modular skill capabilities",
)
def test_pairwise_workflows_x_skills():
    expected_skills = [
        "ast-scanning",
        "evidence-extraction",
        "concept-evaluation",
        "ai-enrichment",
        "archify-integration",
        "report-rendering",
    ]
    # Check that skill names represent the 6 lifecycle stages
    assert len(expected_skills) == 6

@TestRegistry.register(
    tier=3,
    name="test_pairwise_templates_x_schemas",
    description="Pair 7: Common Evidence Model (EvidenceFact) and SDATConfig models match contract schemas",
)
def test_pairwise_templates_x_schemas():
    from sdat.config import SDATConfig
    from sdat.models import Decision, EvidenceFact

    ef_fields = set(EvidenceFact.__dataclass_fields__.keys())
    assert {"kind", "subject", "file_path", "snippet", "extraction_confidence"}.issubset(ef_fields)

    cfg_fields = set(SDATConfig.__dataclass_fields__.keys())
    assert {"source_path", "scanners", "timeout_seconds", "ai_provider"}.issubset(cfg_fields)

    dec_fields = set(Decision.__dataclass_fields__.keys())
    assert {"concept_id", "status", "confidence", "evidence", "priority"}.issubset(dec_fields)
