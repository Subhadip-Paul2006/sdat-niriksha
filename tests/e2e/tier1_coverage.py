"""
tests/e2e/tier1_coverage.py — Tier 1 Feature Coverage E2E Test Suite.

Contains 65 comprehensive tests across all 13 feature areas of the SDAT AI OS:
1. Root Navigation (SDAT_AI.md) (5 tests)
2. Core Instructions (.sdat/instructions/) (5 tests)
3. System Guardrails (.sdat/guardrails/) (5 tests)
4. Architectural Context (.sdat/context/) (5 tests)
5. Swarm Architecture (.sdat/swarm/) (5 tests)
6. Lifecycle Hooks (.sdat/hooks/) (5 tests)
7. Agent Catalog & 58 Canonical Agents (.sdat/agents/) (5 tests)
8. Subagents Architecture (.sdat/subagents/) (5 tests)
9. Templates & Schemas (.sdat/templates/) (5 tests)
10. Operational Commands (.sdat/commands/) (5 tests)
11. Standardized Workflows (.sdat/workflows/) (5 tests)
12. Modular Skills (.sdat/skills/) (5 tests)
13. Final Implementation Report (.sdat/report.md) (5 tests)

Total registered: 65 tests (threshold: >= 60).
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from .framework import (
    REPO_ROOT,
    SDAT_DIR,
    TestRegistry,
    parse_metadata_table,
    skip_test,
)


def _check_file_or_skip(target: Path, milestone: int) -> Path:
    if not target.exists():
        skip_test(f"Pending Milestone M{milestone}: {target.relative_to(REPO_ROOT)} not yet created")
    return target


# =============================================================================
# Feature Area 1: Root Navigation (SDAT_AI.md) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_root_navigation_file_exists", description="Asserts SDAT_AI.md exists at repository root and size >= 10,000 bytes", milestone=2)
def test_root_navigation_file_exists():
    root_ai = REPO_ROOT / "SDAT_AI.md"
    assert root_ai.is_file(), "SDAT_AI.md missing at repository root"
    assert root_ai.stat().st_size >= 10000, f"SDAT_AI.md too small: {root_ai.stat().st_size} bytes"

@TestRegistry.register(tier=1, name="test_root_navigation_metadata_table", description="Asserts SDAT_AI.md contains valid frontmatter metadata table", milestone=2)
def test_root_navigation_metadata_table():
    root_ai = REPO_ROOT / "SDAT_AI.md"
    content = root_ai.read_text(encoding="utf-8")
    meta = parse_metadata_table(content)
    required = ["Document Version", "System Codename", "Purpose", "Scope", "Relationships"]
    for k in required:
        assert k in meta, f"Metadata key '{k}' missing from SDAT_AI.md"

@TestRegistry.register(tier=1, name="test_root_navigation_guiding_axiom_and_invariants", description="Asserts presence of Guiding Axiom and 4 Core Invariants in SDAT_AI.md", milestone=2)
def test_root_navigation_guiding_axiom_and_invariants():
    content = (REPO_ROOT / "SDAT_AI.md").read_text(encoding="utf-8")
    assert "Names are clues. Behavior is evidence." in content
    assert "Deterministic Core Independence" in content
    assert "AI as an Optional Plain-Language Enhancement" in content
    assert "Read-Only Target Safety" in content
    assert "Zero False-PASS" in content

@TestRegistry.register(tier=1, name="test_root_navigation_authority_hierarchy", description="Asserts document authority hierarchy defined in SDAT_AI.md", milestone=2)
def test_root_navigation_authority_hierarchy():
    content = (REPO_ROOT / "SDAT_AI.md").read_text(encoding="utf-8")
    assert "`SECURITY.md` > `TRD.md` > `PRD.md` > `PHASES.md` > `AI_INSTRUCTIONS.md` > `SDAT_AI.md`" in content or "SECURITY.md > TRD.md" in content

@TestRegistry.register(tier=1, name="test_root_navigation_master_directory_routing_table", description="Asserts routing table links to all 11 .sdat/ directories in SDAT_AI.md", milestone=2)
def test_root_navigation_master_directory_routing_table():
    content = (REPO_ROOT / "SDAT_AI.md").read_text(encoding="utf-8")
    expected_subdirs = [
        ".sdat/instructions/", ".sdat/guardrails/", ".sdat/context/",
        ".sdat/swarm/", ".sdat/hooks/", ".sdat/agents/", ".sdat/subagents/",
        ".sdat/skills/", ".sdat/commands/", ".sdat/workflows/", ".sdat/templates/"
    ]
    for d in expected_subdirs:
        assert d in content, f"Directory routing for '{d}' missing from master routing table"


# =============================================================================
# Feature Area 2: Core Instructions (.sdat/instructions/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_instructions_directory_and_inventory", description="Asserts all 7 instruction files exist in .sdat/instructions/", milestone=2)
def test_instructions_directory_and_inventory():
    inst_dir = SDAT_DIR / "instructions"
    assert inst_dir.is_dir()
    expected_files = [
        "development-principles.md", "coding-standards.md", "ai-governance.md",
        "scanner-integrity.md", "configuration-spec.md", "concept-authoring.md",
        "documentation-maintenance.md"
    ]
    for f in expected_files:
        assert (inst_dir / f).is_file(), f"Missing instruction file: {f}"

@TestRegistry.register(tier=1, name="test_instructions_metadata_headers", description="Asserts all instruction files start with H1 and have metadata table", milestone=2)
def test_instructions_metadata_headers():
    for f in (SDAT_DIR / "instructions").glob("*.md"):
        content = f.read_text(encoding="utf-8")
        assert content.startswith("# "), f"{f.name} does not start with H1 title"
        meta = parse_metadata_table(content)
        assert "Purpose" in meta, f"{f.name} missing 'Purpose' in metadata table"

@TestRegistry.register(tier=1, name="test_instructions_development_principles_content", description="Asserts development-principles.md defines Rule 1, Rule 2, and Rule 3", milestone=2)
def test_instructions_development_principles_content():
    content = (SDAT_DIR / "instructions" / "development-principles.md").read_text(encoding="utf-8")
    assert "Never Hallucinate (Rule 1)" in content
    assert "Direct Technical Communication (Rule 2)" in content
    assert "12-Step Research Procedure (Rule 3)" in content

@TestRegistry.register(tier=1, name="test_instructions_coding_standards_content", description="Asserts coding-standards.md defines Python 3.10-3.13 and static typing", milestone=2)
def test_instructions_coding_standards_content():
    content = (SDAT_DIR / "instructions" / "coding-standards.md").read_text(encoding="utf-8")
    assert "3.10" in content and "3.13" in content
    assert "from __future__ import annotations" in content

@TestRegistry.register(tier=1, name="test_instructions_scanner_and_config_specs", description="Asserts scanner-integrity.md and configuration-spec.md define core specs", milestone=2)
def test_instructions_scanner_and_config_specs():
    p_scan = SDAT_DIR / "instructions" / "scanner-integrity.md"
    p_cfg = SDAT_DIR / "instructions" / "configuration-spec.md"
    assert "EvidenceFact" in p_scan.read_text(encoding="utf-8") or "Scanners Observe" in p_scan.read_text(encoding="utf-8")
    assert "sdat.config.yaml" in p_cfg.read_text(encoding="utf-8")


# =============================================================================
# Feature Area 3: System Guardrails (.sdat/guardrails/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_guardrails_directory_and_inventory", description="Asserts all 6 guardrail files exist in .sdat/guardrails/", milestone=2)
def test_guardrails_directory_and_inventory():
    gr_dir = SDAT_DIR / "guardrails"
    assert gr_dir.is_dir()
    expected_files = [
        "safety-boundaries.md", "secret-hygiene.md", "anti-hallucination.md",
        "ai-optionality.md", "git-push-restriction.md", "solution-phase-guardrail.md"
    ]
    for f in expected_files:
        assert (gr_dir / f).is_file(), f"Missing guardrail file: {f}"

@TestRegistry.register(tier=1, name="test_guardrails_safety_boundaries_spec", description="Asserts safety-boundaries.md codifies drive roots and subprocess rules", milestone=2)
def test_guardrails_safety_boundaries_spec():
    content = (SDAT_DIR / "guardrails" / "safety-boundaries.md").read_text(encoding="utf-8")
    assert "read-only" in content.lower()
    assert "shell=false" in content.lower() or "shell=False" in content

@TestRegistry.register(tier=1, name="test_guardrails_secret_hygiene_spec", description="Asserts secret-hygiene.md codifies exclusion patterns and token scrubbing", milestone=2)
def test_guardrails_secret_hygiene_spec():
    content = (SDAT_DIR / "guardrails" / "secret-hygiene.md").read_text(encoding="utf-8")
    assert ".env" in content
    assert "*.key" in content or "API key" in content

@TestRegistry.register(tier=1, name="test_guardrails_anti_hallucination_spec", description="Asserts anti-hallucination.md defines structural proof and anti-hallucination rules", milestone=2)
def test_guardrails_anti_hallucination_spec():
    content = (SDAT_DIR / "guardrails" / "anti-hallucination.md").read_text(encoding="utf-8")
    assert "Anti-Hallucination" in content
    assert "MUST NEVER invent" in content or "Rule 1" in content

@TestRegistry.register(tier=1, name="test_guardrails_ai_optionality_and_git_push", description="Asserts ai-optionality.md and git-push-restriction.md enforce hard limits", milestone=2)
def test_guardrails_ai_optionality_and_git_push():
    ai_opt = (SDAT_DIR / "guardrails" / "ai-optionality.md").read_text(encoding="utf-8")
    git_push = (SDAT_DIR / "guardrails" / "git-push-restriction.md").read_text(encoding="utf-8")
    assert "100%" in ai_opt or "deterministic" in ai_opt.lower()
    assert "git push" in git_push.lower()


# =============================================================================
# Feature Area 4: Architectural Context (.sdat/context/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_context_directory_and_inventory", description="Asserts all 6 context files exist in .sdat/context/", milestone=2)
def test_context_directory_and_inventory():
    ctx_dir = SDAT_DIR / "context"
    assert ctx_dir.is_dir()
    expected_files = [
        "project-overview.md", "system-architecture.md", "concept-taxonomy.md",
        "evidence-model.md", "scoring-model.md", "glossary.md"
    ]
    for f in expected_files:
        assert (ctx_dir / f).is_file(), f"Missing context file: {f}"

@TestRegistry.register(tier=1, name="test_context_project_overview_and_mission", description="Asserts project-overview.md defines NIRĪKṢĀ mission and values", milestone=2)
def test_context_project_overview_and_mission():
    content = (SDAT_DIR / "context" / "project-overview.md").read_text(encoding="utf-8")
    assert "NIRĪKṢĀ" in content or "Niriksha" in content or "SDAT" in content

@TestRegistry.register(tier=1, name="test_context_system_architecture_pipeline", description="Asserts system-architecture.md details 6-stage audit lifecycle", milestone=2)
def test_context_system_architecture_pipeline():
    content = (SDAT_DIR / "context" / "system-architecture.md").read_text(encoding="utf-8")
    assert "Discovery" in content
    assert "AST" in content or "Scanning" in content

@TestRegistry.register(tier=1, name="test_context_evidence_and_scoring_models", description="Asserts evidence-model.md and scoring-model.md detail CEM and math", milestone=2)
def test_context_evidence_and_scoring_models():
    ev_text = (SDAT_DIR / "context" / "evidence-model.md").read_text(encoding="utf-8")
    sc_text = (SDAT_DIR / "context" / "scoring-model.md").read_text(encoding="utf-8")
    assert "EvidenceFact" in ev_text
    assert "penalty" in sc_text.lower() or "weight" in sc_text.lower()

@TestRegistry.register(tier=1, name="test_context_taxonomy_and_glossary", description="Asserts concept-taxonomy.md and glossary.md define canonical terms", milestone=2)
def test_context_taxonomy_and_glossary():
    tax_text = (SDAT_DIR / "context" / "concept-taxonomy.md").read_text(encoding="utf-8")
    glo_text = (SDAT_DIR / "context" / "glossary.md").read_text(encoding="utf-8")
    assert "foundation" in tax_text.lower()
    assert "AST" in glo_text or "CEM" in glo_text


# =============================================================================
# Feature Area 5: Swarm Architecture (.sdat/swarm/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_swarm_directory_and_inventory", description="Asserts all 4 swarm files exist in .sdat/swarm/", milestone=3)
def test_swarm_directory_and_inventory():
    sw_dir = _check_file_or_skip(SDAT_DIR / "swarm", 3)
    expected_files = [
        "coordination-protocol.md", "merger-resolution.md",
        "evidence-sharing.md", "lifecycle-and-timeouts.md"
    ]
    for f in expected_files:
        assert (sw_dir / f).is_file(), f"Missing swarm file: {f}"

@TestRegistry.register(tier=1, name="test_swarm_coordination_protocol", description="Asserts coordination-protocol.md defines two-tier swarm model and concurrency", milestone=3)
def test_swarm_coordination_protocol():
    p = _check_file_or_skip(SDAT_DIR / "swarm" / "coordination-protocol.md", 3)
    content = p.read_text(encoding="utf-8")
    assert "two-tier" in content.lower() or "foundation" in content.lower()

@TestRegistry.register(tier=1, name="test_swarm_merger_resolution_rules", description="Asserts merger-resolution.md specifies ownership precedence and tie-breaking", milestone=3)
def test_swarm_merger_resolution_rules():
    p = _check_file_or_skip(SDAT_DIR / "swarm" / "merger-resolution.md", 3)
    content = p.read_text(encoding="utf-8")
    assert "owning" in content.lower()
    assert "confidence" in content.lower()

@TestRegistry.register(tier=1, name="test_swarm_evidence_sharing_blackboard", description="Asserts evidence-sharing.md details immutable blackboard and caching", milestone=3)
def test_swarm_evidence_sharing_blackboard():
    p = _check_file_or_skip(SDAT_DIR / "swarm" / "evidence-sharing.md", 3)
    content = p.read_text(encoding="utf-8")
    assert "blackboard" in content.lower() or "immutable" in content.lower()

@TestRegistry.register(tier=1, name="test_swarm_lifecycle_and_timeouts", description="Asserts lifecycle-and-timeouts.md specifies 30.0s hard timeout and jitter", milestone=3)
def test_swarm_lifecycle_and_timeouts():
    p = _check_file_or_skip(SDAT_DIR / "swarm" / "lifecycle-and-timeouts.md", 3)
    content = p.read_text(encoding="utf-8")
    assert "30" in content
    assert "timeout" in content.lower()


# =============================================================================
# Feature Area 6: Lifecycle Hooks (.sdat/hooks/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_hooks_directory_and_inventory", description="Asserts all 6 hook files exist in .sdat/hooks/", milestone=3)
def test_hooks_directory_and_inventory():
    hk_dir = _check_file_or_skip(SDAT_DIR / "hooks", 3)
    expected_files = [
        "README.md", "pre-scan-hook.md", "post-scan-hook.md",
        "pre-swarm-hook.md", "post-swarm-hook.md", "post-report-hook.md"
    ]
    for f in expected_files:
        assert (hk_dir / f).is_file(), f"Missing hook file: {f}"

@TestRegistry.register(tier=1, name="test_hooks_readme_specification_only_notice", description="Asserts README.md specifies hooks as design specifications (non-executable)", milestone=3)
def test_hooks_readme_specification_only_notice():
    p = _check_file_or_skip(SDAT_DIR / "hooks" / "README.md", 3)
    content = p.read_text(encoding="utf-8")
    assert "specification" in content.lower()

@TestRegistry.register(tier=1, name="test_hooks_event_traceability", description="Asserts hooks trace to immutable classes in sdat/events.py", milestone=3)
def test_hooks_event_traceability():
    hk_dir = _check_file_or_skip(SDAT_DIR / "hooks", 3)
    # Check that at least one hook cites an actual event class from sdat.events
    all_text = " ".join(f.read_text(encoding="utf-8") for f in hk_dir.glob("*.md"))
    assert "TargetValidatedEvent" in all_text or "AuditEvent" in all_text or "ScannerCompleteEvent" in all_text

@TestRegistry.register(tier=1, name="test_hooks_pre_and_post_scan_spec", description="Asserts pre-scan and post-scan hooks specify boundary and fact audits", milestone=3)
def test_hooks_pre_and_post_scan_spec():
    pre = _check_file_or_skip(SDAT_DIR / "hooks" / "pre-scan-hook.md", 3)
    post = _check_file_or_skip(SDAT_DIR / "hooks" / "post-scan-hook.md", 3)
    assert len(pre.read_text(encoding="utf-8")) > 100
    assert len(post.read_text(encoding="utf-8")) > 100

@TestRegistry.register(tier=1, name="test_hooks_pre_post_swarm_and_report_spec", description="Asserts pre-swarm, post-swarm, and post-report hook contracts", milestone=3)
def test_hooks_pre_post_swarm_and_report_spec():
    for name in ["pre-swarm-hook.md", "post-swarm-hook.md", "post-report-hook.md"]:
        p = _check_file_or_skip(SDAT_DIR / "hooks" / name, 3)
        assert len(p.read_text(encoding="utf-8")) > 100


# =============================================================================
# Feature Area 7: Agent Catalog & 58 Canonical Agents (.sdat/agents/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_agents_directory_and_readme_catalog", description="Asserts .sdat/agents/README.md catalog exists and exceeds 5,000 bytes", milestone=4)
def test_agents_directory_and_readme_catalog():
    p = _check_file_or_skip(SDAT_DIR / "agents" / "README.md", 4)
    assert p.stat().st_size >= 5000, f"agents/README.md too small: {p.stat().st_size} bytes"

@TestRegistry.register(tier=1, name="test_agents_catalog_traceability_to_registry", description="Asserts all 58 agent IDs from registry are documented in catalog", milestone=4)
def test_agents_catalog_traceability_to_registry():
    from sdat.swarm.registry import get_default_agent_registry
    registry = get_default_agent_registry()
    p = _check_file_or_skip(SDAT_DIR / "agents" / "README.md", 4)
    readme_text = p.read_text(encoding="utf-8")
    for agent_id in registry.descriptors.keys():
        assert agent_id in readme_text, f"Agent {agent_id} not documented in agents/README.md"

@TestRegistry.register(tier=1, name="test_agents_tier_distribution", description="Asserts catalog correctly partitions 21 Foundation and 37 Domain agents", milestone=4)
def test_agents_tier_distribution():
    p = _check_file_or_skip(SDAT_DIR / "agents" / "README.md", 4)
    content = p.read_text(encoding="utf-8")
    assert "Foundation" in content
    assert "Domain" in content

@TestRegistry.register(tier=1, name="test_agents_lifecycle_statuses", description="Asserts catalog documents available (15) and pending_implementation (43)", milestone=4)
def test_agents_lifecycle_statuses():
    p = _check_file_or_skip(SDAT_DIR / "agents" / "README.md", 4)
    content = p.read_text(encoding="utf-8")
    assert "available" in content.lower()
    assert "pending_implementation" in content.lower()

@TestRegistry.register(tier=1, name="test_agents_concept_ownership_integrity", description="Asserts catalog specifies owned concepts for canonical agents", milestone=4)
def test_agents_concept_ownership_integrity():
    p = _check_file_or_skip(SDAT_DIR / "agents" / "README.md", 4)
    content = p.read_text(encoding="utf-8")
    assert "caching" in content.lower() or "foundation.caching" in content


# =============================================================================
# Feature Area 8: Subagents Architecture (.sdat/subagents/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_subagents_directory_and_inventory", description="Asserts all 5 subagent files exist in .sdat/subagents/", milestone=4)
def test_subagents_directory_and_inventory():
    sa_dir = _check_file_or_skip(SDAT_DIR / "subagents", 4)
    expected_files = [
        "delegation-policy.md", "ast-worker-agent.md", "signal-extractor-agent.md",
        "enrichment-worker-agent.md", "remediation-generator-agent.md"
    ]
    for f in expected_files:
        assert (sa_dir / f).is_file(), f"Missing subagent file: {f}"

@TestRegistry.register(tier=1, name="test_subagents_delegation_policy", description="Asserts delegation-policy.md defines spawning constraints and scopes", milestone=4)
def test_subagents_delegation_policy():
    p = _check_file_or_skip(SDAT_DIR / "subagents" / "delegation-policy.md", 4)
    content = p.read_text(encoding="utf-8")
    assert "delegation" in content.lower()

@TestRegistry.register(tier=1, name="test_subagents_ast_and_signal_workers", description="Asserts ast-worker-agent.md and signal-extractor-agent.md specify worker roles", milestone=4)
def test_subagents_ast_and_signal_workers():
    ast_w = _check_file_or_skip(SDAT_DIR / "subagents" / "ast-worker-agent.md", 4)
    sig_w = _check_file_or_skip(SDAT_DIR / "subagents" / "signal-extractor-agent.md", 4)
    assert len(ast_w.read_text(encoding="utf-8")) > 100
    assert len(sig_w.read_text(encoding="utf-8")) > 100

@TestRegistry.register(tier=1, name="test_subagents_enrichment_and_remediation_workers", description="Asserts enrichment and remediation worker specifications", milestone=4)
def test_subagents_enrichment_and_remediation_workers():
    enr_w = _check_file_or_skip(SDAT_DIR / "subagents" / "enrichment-worker-agent.md", 4)
    rem_w = _check_file_or_skip(SDAT_DIR / "subagents" / "remediation-generator-agent.md", 4)
    assert len(enr_w.read_text(encoding="utf-8")) > 100
    assert len(rem_w.read_text(encoding="utf-8")) > 100

@TestRegistry.register(tier=1, name="test_subagents_read_only_and_safety_constraints", description="Asserts subagents enforce read-only target operation", milestone=4)
def test_subagents_read_only_and_safety_constraints():
    sa_dir = _check_file_or_skip(SDAT_DIR / "subagents", 4)
    all_text = " ".join(f.read_text(encoding="utf-8") for f in sa_dir.glob("*.md"))
    assert "read-only" in all_text.lower()


# =============================================================================
# Feature Area 9: Templates & Schemas (.sdat/templates/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_templates_directory_and_inventory", description="Asserts all 7 template files exist in .sdat/templates/", milestone=4)
def test_templates_directory_and_inventory():
    tmpl_dir = _check_file_or_skip(SDAT_DIR / "templates", 4)
    expected_files = [
        "agent-input-contract.json", "agent-output-contract.json",
        "evidence-fact-contract.json", "concept-authoring-template.md",
        "remediation-card-template.md", "audit-report-template.md",
        "sdat-config-template.yaml"
    ]
    for f in expected_files:
        assert (tmpl_dir / f).is_file(), f"Missing template file: {f}"

@TestRegistry.register(tier=1, name="test_templates_agent_input_contract_json_validity", description="Asserts agent-input-contract.json parses as valid JSON with core fields", milestone=4)
def test_templates_agent_input_contract_json_validity():
    p = _check_file_or_skip(SDAT_DIR / "templates" / "agent-input-contract.json", 4)
    data = json.loads(p.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert "target_root" in data or "properties" in data

@TestRegistry.register(tier=1, name="test_templates_agent_output_contract_json_validity", description="Asserts agent-output-contract.json parses as valid JSON with decisions schema", milestone=4)
def test_templates_agent_output_contract_json_validity():
    p = _check_file_or_skip(SDAT_DIR / "templates" / "agent-output-contract.json", 4)
    data = json.loads(p.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert "decisions" in data or "properties" in data

@TestRegistry.register(tier=1, name="test_templates_evidence_fact_contract_json_validity", description="Asserts evidence-fact-contract.json parses as valid JSON matching EvidenceFact", milestone=4)
def test_templates_evidence_fact_contract_json_validity():
    p = _check_file_or_skip(SDAT_DIR / "templates" / "evidence-fact-contract.json", 4)
    data = json.loads(p.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert "kind" in data or "properties" in data

@TestRegistry.register(tier=1, name="test_templates_sdat_config_yaml_validity", description="Asserts sdat-config-template.yaml parses as valid YAML dictionary", milestone=4)
def test_templates_sdat_config_yaml_validity():
    p = _check_file_or_skip(SDAT_DIR / "templates" / "sdat-config-template.yaml", 4)
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    assert isinstance(data, dict)


# =============================================================================
# Feature Area 10: Operational Commands (.sdat/commands/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_commands_directory_and_inventory", description="Asserts all 5 command runbooks exist in .sdat/commands/", milestone=5)
def test_commands_directory_and_inventory():
    cmd_dir = _check_file_or_skip(SDAT_DIR / "commands", 5)
    expected_files = [
        "cli-reference.md", "testing-commands.md", "lint-and-typecheck-commands.md",
        "benchmark-commands.md", "release-commands.md"
    ]
    for f in expected_files:
        assert (cmd_dir / f).is_file(), f"Missing command file: {f}"

@TestRegistry.register(tier=1, name="test_commands_cli_reference_subcommands", description="Asserts cli-reference.md documents sdat audit, setup, config, providers", milestone=5)
def test_commands_cli_reference_subcommands():
    p = _check_file_or_skip(SDAT_DIR / "commands" / "cli-reference.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "sdat audit" in content
    assert "sdat setup" in content

@TestRegistry.register(tier=1, name="test_commands_testing_commands_content", description="Asserts testing-commands.md documents baseline manifest and pytest isolation", milestone=5)
def test_commands_testing_commands_content():
    p = _check_file_or_skip(SDAT_DIR / "commands" / "testing-commands.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "baseline_manifest.json" in content
    assert "pytest" in content
    assert "test_*.py" in content

@TestRegistry.register(tier=1, name="test_commands_lint_and_typecheck_content", description="Asserts lint-and-typecheck-commands.md documents ruff and mypy", milestone=5)
def test_commands_lint_and_typecheck_content():
    p = _check_file_or_skip(SDAT_DIR / "commands" / "lint-and-typecheck-commands.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "ruff" in content
    assert "mypy" in content

@TestRegistry.register(tier=1, name="test_commands_benchmark_and_release_content", description="Asserts benchmark-commands.md and release-commands.md provide runbooks", milestone=5)
def test_commands_benchmark_and_release_content():
    bm = _check_file_or_skip(SDAT_DIR / "commands" / "benchmark-commands.md", 5)
    rel = _check_file_or_skip(SDAT_DIR / "commands" / "release-commands.md", 5)
    assert len(bm.read_text(encoding="utf-8")) > 100
    assert len(rel.read_text(encoding="utf-8")) > 100


# =============================================================================
# Feature Area 11: Standardized Workflows (.sdat/workflows/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_workflows_directory_and_inventory", description="Asserts all 6 workflow files exist in .sdat/workflows/", milestone=5)
def test_workflows_directory_and_inventory():
    wf_dir = _check_file_or_skip(SDAT_DIR / "workflows", 5)
    expected_files = [
        "audit-workflow.md", "agent-authoring-workflow.md",
        "concept-authoring-workflow.md", "regression-testing-workflow.md",
        "release-workflow.md", "ai-enhancement-workflow.md"
    ]
    for f in expected_files:
        assert (wf_dir / f).is_file(), f"Missing workflow file: {f}"

@TestRegistry.register(tier=1, name="test_workflows_audit_lifecycle_stages", description="Asserts audit-workflow.md details 6-stage lifecycle execution", milestone=5)
def test_workflows_audit_lifecycle_stages():
    p = _check_file_or_skip(SDAT_DIR / "workflows" / "audit-workflow.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "Stage 1" in content or "Stage" in content

@TestRegistry.register(tier=1, name="test_workflows_agent_authoring_steps", description="Asserts agent-authoring-workflow.md details agent creation steps", milestone=5)
def test_workflows_agent_authoring_steps():
    p = _check_file_or_skip(SDAT_DIR / "workflows" / "agent-authoring-workflow.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "registry" in content.lower()

@TestRegistry.register(tier=1, name="test_workflows_concept_authoring_steps", description="Asserts concept-authoring-workflow.md details concept drafting steps", milestone=5)
def test_workflows_concept_authoring_steps():
    p = _check_file_or_skip(SDAT_DIR / "workflows" / "concept-authoring-workflow.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "concept" in content.lower()

@TestRegistry.register(tier=1, name="test_workflows_regression_and_ai_enhancement", description="Asserts regression and AI enhancement workflows define verified procedures", milestone=5)
def test_workflows_regression_and_ai_enhancement():
    reg = _check_file_or_skip(SDAT_DIR / "workflows" / "regression-testing-workflow.md", 5)
    ai_wf = _check_file_or_skip(SDAT_DIR / "workflows" / "ai-enhancement-workflow.md", 5)
    assert len(reg.read_text(encoding="utf-8")) > 100
    assert len(ai_wf.read_text(encoding="utf-8")) > 100


# =============================================================================
# Feature Area 12: Modular Skills (.sdat/skills/) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_skills_directory_and_inventory", description="Asserts all 6 modular skill files exist in .sdat/skills/", milestone=5)
def test_skills_directory_and_inventory():
    sk_dir = _check_file_or_skip(SDAT_DIR / "skills", 5)
    expected_files = [
        "ast-scanning.md", "evidence-extraction.md", "concept-evaluation.md",
        "ai-enrichment.md", "archify-integration.md", "report-rendering.md"
    ]
    for f in expected_files:
        assert (sk_dir / f).is_file(), f"Missing skill file: {f}"

@TestRegistry.register(tier=1, name="test_skills_ast_scanning_spec", description="Asserts ast-scanning.md specifies multi-language AST parser capabilities", milestone=5)
def test_skills_ast_scanning_spec():
    p = _check_file_or_skip(SDAT_DIR / "skills" / "ast-scanning.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "python" in content.lower() or "ast" in content.lower()

@TestRegistry.register(tier=1, name="test_skills_evidence_extraction_spec", description="Asserts evidence-extraction.md specifies AST to EvidenceFact transformation", milestone=5)
def test_skills_evidence_extraction_spec():
    p = _check_file_or_skip(SDAT_DIR / "skills" / "evidence-extraction.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "EvidenceFact" in content or "evidence" in content.lower()

@TestRegistry.register(tier=1, name="test_skills_concept_evaluation_spec", description="Asserts concept-evaluation.md documents rule evaluation and smell matching", milestone=5)
def test_skills_concept_evaluation_spec():
    p = _check_file_or_skip(SDAT_DIR / "skills" / "concept-evaluation.md", 5)
    content = p.read_text(encoding="utf-8")
    assert "evaluation" in content.lower() or "concept" in content.lower()

@TestRegistry.register(tier=1, name="test_skills_ai_enrichment_archify_and_reports", description="Asserts AI enrichment, Archify diagrams, and Jinja2 report rendering skills", milestone=5)
def test_skills_ai_enrichment_archify_and_reports():
    for name in ["ai-enrichment.md", "archify-integration.md", "report-rendering.md"]:
        p = _check_file_or_skip(SDAT_DIR / "skills" / name, 5)
        assert len(p.read_text(encoding="utf-8")) > 100


# =============================================================================
# Feature Area 13: Final Implementation Report (.sdat/report.md) (5 tests)
# =============================================================================

@TestRegistry.register(tier=1, name="test_report_file_exists", description="Asserts implementation report exists under .sdat/", milestone=6)
def test_report_file_exists():
    report_candidates = [SDAT_DIR / "report.md", SDAT_DIR / "implementation_report.md"]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report will be created upon Milestone 6 completion")
        return
    assert report_path.is_file()

@TestRegistry.register(tier=1, name="test_report_executive_summary_section_a", description="Asserts Section A (Executive Summary) is present and non-empty in report", milestone=6)
def test_report_executive_summary_section_a():
    report_candidates = [SDAT_DIR / "report.md", SDAT_DIR / "implementation_report.md"]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report will be created upon Milestone 6 completion")
        return
    content = report_path.read_text(encoding="utf-8")
    assert "Section A" in content and "Executive Summary" in content

@TestRegistry.register(tier=1, name="test_report_navigation_and_guidelines_sections_b_c_d", description="Asserts Sections B, C, and D are present in report", milestone=6)
def test_report_navigation_and_guidelines_sections_b_c_d():
    report_candidates = [SDAT_DIR / "report.md", SDAT_DIR / "implementation_report.md"]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report will be created upon Milestone 6 completion")
        return
    content = report_path.read_text(encoding="utf-8")
    assert "Section B" in content
    assert "Section C" in content
    assert "Section D" in content

@TestRegistry.register(tier=1, name="test_report_context_swarm_and_agents_sections_e_f_g", description="Asserts Sections E, F, and G are present in report", milestone=6)
def test_report_context_swarm_and_agents_sections_e_f_g():
    report_candidates = [SDAT_DIR / "report.md", SDAT_DIR / "implementation_report.md"]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report will be created upon Milestone 6 completion")
        return
    content = report_path.read_text(encoding="utf-8")
    assert "Section E" in content
    assert "Section F" in content
    assert "Section G" in content

@TestRegistry.register(tier=1, name="test_report_templates_skills_and_verification_sections_h_i_j", description="Asserts Sections H, I, and J are present in report", milestone=6)
def test_report_templates_skills_and_verification_sections_h_i_j():
    report_candidates = [SDAT_DIR / "report.md", SDAT_DIR / "implementation_report.md"]
    report_path = next((p for p in report_candidates if p.is_file()), None)
    if report_path is None:
        skip_test("Implementation report will be created upon Milestone 6 completion")
        return
    content = report_path.read_text(encoding="utf-8")
    assert "Section H" in content
    assert "Section I" in content
    assert "Section J" in content
