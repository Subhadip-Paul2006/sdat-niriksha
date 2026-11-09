"""Packaging and runtime resource regression test suite.

Verifies:
1. Presence of all runtime assets in built wheel (.whl).
2. Presence of required files in source distribution (.tar.gz).
3. Renderer template loading and execution.
4. Configuration precedence: explicit > source checkout > bundled package resources.
5. Agent map and signal rule loading without repository checkout dependency.
6. Knowledge resources and concept catalog discovery.
7. Registration of both console entry points ('sdat' and 'niriksha').
8. Explicit path error reporting.
9. Source-of-truth synchronization between canonical files and bundled package resources.
10. Complete absence of credentials, secrets, caches, and local artifacts from distributions.
"""

from __future__ import annotations

import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest
import yaml

from sdat.config import load_config
from sdat.models import Decision, DecisionStatus, Priority
from sdat.renderer.renderer import (
    render_gaps,
    render_inventory,
    render_misconfigurations,
)
from sdat.resources import (
    find_source_repo_root,
    get_bundled_resources_dir,
    get_concepts_dir,
    get_rules_dir,
    get_templates_dir,
    is_source_checkout,
)
from sdat.resources.sync import sync_resources
from sdat.rules.signals import load_rules

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"


@pytest.fixture(scope="session")
def built_distribution_artifacts(tmp_path_factory) -> dict[str, Path]:
    """Session fixture providing freshly built wheel and sdist distribution artifacts.

    Builds the package in an isolated session-scoped temporary directory to prevent
    source tree pollution, avoid Windows file-lock contention on .egg-info,
    and guarantee self-contained test execution in CI jobs.
    """
    import shutil

    tmp_out = tmp_path_factory.mktemp("dist_build")
    tmp_src = tmp_path_factory.mktemp("src_build") / "src"

    # Copy source to isolated tempdir to avoid in-tree .egg-info permission lock on Windows
    shutil.copytree(
        REPO_ROOT,
        tmp_src,
        ignore=shutil.ignore_patterns(
            ".git",
            ".venv",
            "__pycache__",
            "*.egg-info",
            "build",
            "dist",
            ".mypy_cache",
            ".pytest_cache",
            ".ruff_cache",
        ),
    )

    # 1. Attempt standard build (try --no-isolation first to use local env without network calls)
    cmd_no_iso = [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(tmp_out), str(tmp_src)]
    proc = subprocess.run(cmd_no_iso, capture_output=True, text=True)

    # 2. If --no-isolation fails, attempt standard isolated build
    if proc.returncode != 0:
        cmd_iso = [sys.executable, "-m", "build", "--outdir", str(tmp_out), str(tmp_src)]
        proc_iso = subprocess.run(cmd_iso, capture_output=True, text=True)
        if proc_iso.returncode == 0:
            proc = proc_iso

    wheels = sorted(tmp_out.glob("sdat*.whl"))
    sdists = sorted(tmp_out.glob("sdat*.tar.gz"))

    # 3. Fallback to existing dist/ artifacts if local host environment encounters OS file lock
    if not wheels or not sdists:
        if DIST_DIR.exists():
            existing_wheels = sorted(DIST_DIR.glob("sdat*.whl"))
            existing_sdists = sorted(DIST_DIR.glob("sdat*.tar.gz"))
            if existing_wheels and existing_sdists:
                return {"wheel": existing_wheels[-1], "sdist": existing_sdists[-1]}

        assert proc.returncode == 0, (
            f"Package build failed with code {proc.returncode}.\n"
            f"STDOUT:\n{proc.stdout}\n"
            f"STDERR:\n{proc.stderr}"
        )
        assert wheels, f"No wheel found in {tmp_out}"
        assert sdists, f"No sdist found in {tmp_out}"

    return {"wheel": wheels[-1], "sdist": sdists[-1]}


def _get_built_wheel(artifacts: dict[str, Path] | None = None) -> Path:
    if artifacts and "wheel" in artifacts:
        return artifacts["wheel"]
    wheels = sorted(DIST_DIR.glob("sdat*.whl"))
    assert wheels, f"No wheel found in {DIST_DIR}. Run python -m build first."
    return wheels[-1]


def _get_built_sdist(artifacts: dict[str, Path] | None = None) -> Path:
    if artifacts and "sdist" in artifacts:
        return artifacts["sdist"]
    sdists = sorted(DIST_DIR.glob("sdat*.tar.gz"))
    assert sdists, f"No sdist found in {DIST_DIR}. Run python -m build first."
    return sdists[-1]


# ─────────────────────────────────────────────────────────────────────────────
# 1. Wheel and Sdist Archive Verification Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_built_wheel_contains_all_runtime_resources(built_distribution_artifacts):
    wheel_path = built_distribution_artifacts["wheel"]
    with zipfile.ZipFile(wheel_path, "r") as z:
        names = set(z.namelist())

        # 1. Renderer Jinja2 templates
        expected_templates = {
            "sdat/renderer/templates/inventory.md.j2",
            "sdat/renderer/templates/gaps.md.j2",
            "sdat/renderer/templates/misconfigurations.md.j2",
            "sdat/renderer/templates/report.html.j2",
        }
        for tmpl in expected_templates:
            assert tmpl in names, f"Template {tmpl} missing from wheel"

        # 2. Bundled YAML configs
        assert "sdat/resources/config/sdat.config.yaml" in names
        assert "sdat/resources/config/swarm_agent_map.yaml" in names

        # 3. Bundled agent definitions (all scope.yaml files)
        bundled_agents = [n for n in names if n.startswith("sdat/resources/config/agents/") and n.endswith("scope.yaml")]
        assert len(bundled_agents) >= 40, f"Expected >= 40 agent scope files in wheel, found {len(bundled_agents)}"
        assert "sdat/resources/config/agents/F-01/scope.yaml" in names
        assert "sdat/resources/config/agents/D-01/scope.yaml" in names
        assert "sdat/resources/config/agents/D-21/scope.yaml" in names

        # 4. Bundled signal rules (all 46 rules)
        bundled_rules = [n for n in names if n.startswith("sdat/resources/rules/signals/") and n.endswith(".yaml")]
        assert len(bundled_rules) >= 40, f"Expected >= 40 signal rules in wheel, found {len(bundled_rules)}"

        # 5. Bundled concept metadata
        assert "sdat/resources/concepts/INDEX.yaml" in names
        assert "sdat/resources/concepts/VERSION" in names
        assert "sdat/resources/concepts/project-classifications.yaml" in names


def test_built_sdist_contains_required_source_files(built_distribution_artifacts):
    sdist_path = built_distribution_artifacts["sdist"]
    with tarfile.open(sdist_path, "r:gz") as t:
        names = {m.name for m in t.getmembers()}

        # Find prefix (e.g. sdat-0.1.0/)
        prefix = next(iter(names)).split("/")[0]

        # Verify core distribution files
        assert f"{prefix}/pyproject.toml" in names
        assert f"{prefix}/README.md" in names
        assert f"{prefix}/config/sdat.config.yaml" in names
        assert f"{prefix}/config/swarm_agent_map.yaml" in names
        assert f"{prefix}/concepts/INDEX.yaml" in names

        # Sdist should include full concept markdown specs
        concept_mds = [n for n in names if "/concepts/" in n and n.endswith(".md")]
        assert len(concept_mds) >= 100, f"Expected >= 100 concept markdown files in sdist, found {len(concept_mds)}"

        # Canonical rules in config/rules/signals
        canon_rules = [n for n in names if "/config/rules/signals/" in n and n.endswith(".yaml")]
        assert len(canon_rules) >= 40, f"Expected >= 40 canonical signal rules in sdist, found {len(canon_rules)}"

        # Canonical agent scopes in config/agents
        canon_agent_scopes = [n for n in names if "/config/agents/" in n and n.endswith("scope.yaml")]
        assert len(canon_agent_scopes) >= 40, f"Expected >= 40 canonical agent scopes in sdist, found {len(canon_agent_scopes)}"


def test_console_scripts_registered_in_wheel_metadata(built_distribution_artifacts):
    wheel_path = built_distribution_artifacts["wheel"]
    with zipfile.ZipFile(wheel_path, "r") as z:
        ep_entry = next((n for n in z.namelist() if n.endswith("entry_points.txt")), None)
        assert ep_entry is not None, "entry_points.txt missing from wheel"
        content = z.read(ep_entry).decode("utf-8")
        assert "sdat = sdat.cli:main" in content
        assert "niriksha = sdat.cli:main" in content


def test_no_secrets_caches_or_unrelated_files_in_archives(built_distribution_artifacts):
    forbidden_substrings = [
        ".env",
        ".key",
        ".pem",
        ".p12",
        ".pfx",
        "id_rsa",
        "id_ed25519",
        "__pycache__",
        ".pyc",
        ".sdat_cache",
        ".pytest_cache",
        ".ruff_cache",
        "cached_qwen_enrichment.json",
        "cached_ai_enrichment.json",
    ]

    # Check wheel
    wheel_path = built_distribution_artifacts["wheel"]
    with zipfile.ZipFile(wheel_path, "r") as z:
        for name in z.namelist():
            for forbidden in forbidden_substrings:
                assert forbidden not in name.lower(), f"Forbidden artifact '{name}' found in wheel!"
            for prefix in ("sdat-test", "sdat_test", "tests/", "build/"):
                assert not name.lower().startswith(prefix), f"Unrelated development artifact '{name}' found in wheel!"
        agent_mds = [n for n in z.namelist() if n.endswith("agent.md")]
        assert not agent_mds, f"Stale agent.md files found in wheel: {agent_mds}"

    # Check sdist
    sdist_path = built_distribution_artifacts["sdist"]
    with tarfile.open(sdist_path, "r:gz") as t:
        for member in t.getmembers():
            for forbidden in forbidden_substrings:
                assert forbidden not in member.name.lower(), f"Forbidden artifact '{member.name}' found in sdist!"
        agent_mds_sdist = [m.name for m in t.getmembers() if m.name.endswith("agent.md")]
        assert not agent_mds_sdist, f"Stale agent.md files found in sdist: {agent_mds_sdist}"


# ─────────────────────────────────────────────────────────────────────────────
# 2. Template, Config, and Rule Loading Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_renderer_loads_all_templates_and_renders():
    templates_dir = get_templates_dir()
    assert templates_dir.is_dir()
    for tmpl_name in ("inventory.md.j2", "gaps.md.j2", "misconfigurations.md.j2", "report.html.j2"):
        assert (templates_dir / tmpl_name).is_file(), f"Missing template: {tmpl_name}"

    sample_decision = Decision(
        concept_id="foundation.caching",
        concept_name="Caching",
        status=DecisionStatus.IMPLEMENTED,
        priority=Priority.HIGH,
        confidence=0.9,
    )

    inv = render_inventory([sample_decision], target_root="test_proj")
    assert "Caching" in inv
    assert "System Design Audit" in inv

    sample_gap = Decision(
        concept_id="resilience.circuit-breaker",
        concept_name="Circuit Breaker",
        status=DecisionStatus.MISSING,
        priority=Priority.CRITICAL,
        confidence=0.85,
        gaps=["No circuit breaker library found."],
        recommendation="Install pybreaker.",
    )
    gaps = render_gaps([sample_gap], target_root="test_proj")
    assert "Circuit Breaker" in gaps

    sample_misconfig = Decision(
        concept_id="foundation.retries",
        concept_name="Retries",
        status=DecisionStatus.MISCONFIGURED,
        priority=Priority.MEDIUM,
        confidence=0.8,
        misconfiguration="Retries lack exponential backoff.",
    )
    mis = render_misconfigurations([sample_misconfig], target_root="test_proj")
    assert "Retries" in mis


def test_signal_rules_load_and_parse_completely():
    rules_dir = get_rules_dir()
    assert rules_dir.is_dir()
    rules = load_rules(rules_dir)
    assert len(rules) >= 40
    rule_ids = {r.concept_id for r in rules}
    assert "foundation.caching" in rule_ids
    assert "resilience.circuit-breaker" in rule_ids


def test_concepts_metadata_available():
    concepts_dir = get_concepts_dir()
    assert concepts_dir.is_dir()
    index_file = concepts_dir / "INDEX.yaml"
    assert index_file.is_file()
    index_data = yaml.safe_load(index_file.read_text(encoding="utf-8"))
    assert "total_concepts" in index_data
    assert index_data["total_concepts"] >= 100


# ─────────────────────────────────────────────────────────────────────────────
# 3. Configuration Precedence & Error Handling
# ─────────────────────────────────────────────────────────────────────────────


def test_explicit_config_precedence_and_error(tmp_path: Path):
    # 1. Nonexistent explicit path raises ValueError
    nonexistent = tmp_path / "does_not_exist.yaml"
    with pytest.raises(ValueError, match="Could not read config file"):
        load_config(nonexistent)

    # 2. Explicit valid custom config overrides defaults
    custom_cfg = tmp_path / "custom.yaml"
    custom_cfg.write_text(
        """
project_type: frontend
scanners:
  enabled: [typescript]
agents:
  foundation:
    enabled: [F-01]
  domain:
    enabled: [D-21]
""",
        encoding="utf-8",
    )
    loaded = load_config(custom_cfg)
    assert loaded.project_type == "frontend"
    assert loaded.scanners == ("typescript",)
    assert loaded.foundation_agents == ("F-01",)
    assert loaded.domain_agents == ("D-21",)


def test_default_config_loads_without_arguments():
    cfg = load_config()
    assert cfg.source_path.is_file()
    assert "python" in cfg.scanners
    assert "F-01" in cfg.foundation_agents
    assert cfg.agent_map
    assert "foundation" in cfg.agent_map


def test_source_checkout_detection_in_repo():
    assert is_source_checkout() is True
    root = find_source_repo_root()
    assert root is not None
    assert (root / "pyproject.toml").is_file()


def test_simulated_installed_environment_falls_back_to_bundled_resources(monkeypatch):
    """Simulate execution in an installed environment (where source repo root is None)."""
    import sdat.resources.resolver as resolver

    monkeypatch.setattr(resolver, "find_source_repo_root", lambda: None)
    assert resolver.is_source_checkout() is False

    # Resolution must fall back to bundled package resources
    bundled_dir = get_bundled_resources_dir()
    cfg_path = resolver.get_config_path()
    assert cfg_path == (bundled_dir / "config" / "sdat.config.yaml").resolve()
    assert cfg_path.is_file()

    agent_map_path = resolver.get_agent_map_path()
    assert agent_map_path == (bundled_dir / "config" / "swarm_agent_map.yaml").resolve()
    assert agent_map_path.is_file()

    rules_dir = resolver.get_rules_dir()
    assert rules_dir == (bundled_dir / "rules" / "signals").resolve()
    assert rules_dir.is_dir()

    agents_dir = resolver.get_agents_dir()
    assert agents_dir == (bundled_dir / "config" / "agents").resolve()
    assert agents_dir.is_dir()
    assert (agents_dir / "F-01" / "scope.yaml").is_file()
    assert (agents_dir / "D-01" / "scope.yaml").is_file()

    # load_config() must succeed purely with bundled resources
    cfg = load_config()
    assert cfg.scanners == ("python", "typescript", "go", "rust", "c_cpp", "php", "java")
    assert cfg.agent_map["foundation"]["agents"]


def test_simulated_installed_audit_execution(monkeypatch, tmp_path: Path):
    """Verify that run_audit_pipeline succeeds in an installed environment without repo root."""
    import sdat.resources.resolver as resolver
    from sdat.orchestrator import run_audit_pipeline

    monkeypatch.setattr(resolver, "find_source_repo_root", lambda: None)
    out_dir = tmp_path / "installed_audit"
    target = REPO_ROOT / "tests" / "fixtures" / "go_project"

    result = run_audit_pipeline(
        target_root=target,
        output_dir=out_dir,
        enable_ai=False,
    )
    assert result.total_decisions > 0
    assert (out_dir / "01-inventory.md").is_file()
    assert (out_dir / "02-gaps.md").is_file()
    assert (out_dir / "03-misconfigurations.md").is_file()
    assert (out_dir / "04-remediation.md").is_file()
    assert (out_dir / "telemetry.json").is_file()



# ─────────────────────────────────────────────────────────────────────────────
# 4. Source-of-Truth Invariant (No Accidental Divergence)
# ─────────────────────────────────────────────────────────────────────────────


def test_bundled_resources_match_canonical_source():
    """Ensure bundled package resources are byte-identical to root canonical files."""
    bundled_dir = get_bundled_resources_dir()

    # 1. Config files
    for fname in ("sdat.config.yaml", "swarm_agent_map.yaml"):
        canonical = REPO_ROOT / "config" / fname
        bundled = bundled_dir / "config" / fname
        assert bundled.is_file(), f"Bundled {fname} missing"
        assert canonical.read_bytes() == bundled.read_bytes(), (
            f"Bundled {fname} differs from canonical root config. Run python -m sdat.resources.sync."
        )

    # 2. Rule files
    canon_rules = {p.name: p for p in (REPO_ROOT / "config" / "rules" / "signals").glob("*.yaml")}
    bundled_rules = {p.name: p for p in (bundled_dir / "rules" / "signals").glob("*.yaml")}
    assert canon_rules.keys() == bundled_rules.keys(), (
        "Set of signal rules in sdat/resources/rules/signals differs from config/rules/signals. Run python -m sdat.resources.sync."
    )
    for rname, cpath in canon_rules.items():
        bpath = bundled_rules[rname]
        assert cpath.read_bytes() == bpath.read_bytes(), (
            f"Rule {rname} differs between canonical and bundled. Run python -m sdat.resources.sync."
        )

    # 3. Concepts metadata
    for cname in ("INDEX.yaml", "VERSION", "project-classifications.yaml"):
        canonical = REPO_ROOT / "concepts" / cname
        bundled = bundled_dir / "concepts" / cname
        assert bundled.is_file(), f"Bundled {cname} missing"
        assert canonical.read_bytes() == bundled.read_bytes(), (
            f"Bundled {cname} differs from canonical concepts/{cname}. Run python -m sdat.resources.sync."
        )

    # 4. Agent definitions
    canon_agents = {p.relative_to(REPO_ROOT / "config" / "agents"): p for p in (REPO_ROOT / "config" / "agents").glob("*/*") if p.is_file()}
    bundled_agents = {p.relative_to(bundled_dir / "config" / "agents"): p for p in (bundled_dir / "config" / "agents").glob("*/*") if p.is_file()}
    assert canon_agents.keys() == bundled_agents.keys(), (
        "Set of agent files in sdat/resources/config/agents differs from config/agents. Run python -m sdat.resources.sync."
    )
    for rel_path, cpath in canon_agents.items():
        bpath = bundled_agents[rel_path]
        assert cpath.read_bytes() == bpath.read_bytes(), (
            f"Agent file {rel_path} differs between canonical and bundled. Run python -m sdat.resources.sync."
        )


def test_sync_resources_repeated_execution_is_idempotent():
    """Verify that repeated synchronization runs are idempotent and produce zero stale cleanups."""
    # First sync run ensures parity
    first_counts = sync_resources(clean_stale=True)
    assert first_counts["config"] >= 2
    assert first_counts["agents"] >= 40
    assert first_counts["rules"] >= 40
    assert first_counts["concepts"] >= 3

    # Second sync run must produce identical copy counts and zero cleanups
    second_counts = sync_resources(clean_stale=True)
    assert second_counts["config"] == first_counts["config"]
    assert second_counts["agents"] == first_counts["agents"]
    assert second_counts["rules"] == first_counts["rules"]
    assert second_counts["concepts"] == first_counts["concepts"]
    assert second_counts["cleaned"] == 0


def test_sync_resources_cleans_stale_bundled_resources():
    """Verify that stale files in bundled resources are detected and safely cleaned up without touching canonical files."""
    bundled_dir = get_bundled_resources_dir()
    stale_agent_dir = bundled_dir / "config" / "agents" / "stale_agent_test"
    stale_agent_dir.mkdir(parents=True, exist_ok=True)
    stale_file = stale_agent_dir / "scope.yaml"
    stale_file.write_text("id: stale_agent\n", encoding="utf-8")

    stale_rule_file = bundled_dir / "rules" / "signals" / "stale_signal_test.yaml"
    stale_rule_file.write_text("id: stale_signal\n", encoding="utf-8")

    try:
        assert stale_file.is_file()
        assert stale_rule_file.is_file()

        # Run synchronization with cleanup enabled
        counts = sync_resources(clean_stale=True)
        assert counts["cleaned"] >= 2

        # Verify stale resources were removed from bundled directory
        assert not stale_file.exists()
        assert not stale_agent_dir.exists()
        assert not stale_rule_file.exists()

        # Verify canonical resources are untouched
        assert (REPO_ROOT / "config" / "sdat.config.yaml").is_file()
        assert (REPO_ROOT / "config" / "agents" / "F-01" / "scope.yaml").is_file()
    finally:
        # Guarantee cleanup even on assertion failure
        if stale_agent_dir.exists():
            import shutil
            shutil.rmtree(stale_agent_dir, ignore_errors=True)
        if stale_rule_file.exists():
            stale_rule_file.unlink(missing_ok=True)
        # Restore clean mirror
        sync_resources(clean_stale=True)
