"""Comprehensive tests for SDAT Case 1: GitHub Source Checkout & Submodule Interactive CLI Workflow.

Tests verify:
1. CLI startup behavior (interactive wizard, non-interactive help, setup, config show, providers).
2. 7-screen onboarding wizard (welcome, what it does, privacy notice, target discovery, storage summary, provider selection, preview).
3. Git submodule / nested target discovery and accidental SDAT audit prevention.
4. Provider connectivity verification with zero code transmission.
5. Typed event emissions during real pipeline execution without cosmetic delays.
6. Filesystem safety and run-isolated report persistence.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from sdat import __version__
from sdat.ai.config import AIConfig
from sdat.ai.validation import validate_provider_connection
from sdat.cli import main
from sdat.discovery import discover_target_project
from sdat.events import (
    AuditCompleteEvent,
    DiscoveryProgressEvent,
    EvidenceAggregationEvent,
    ReportRenderEvent,
    ScannerCompleteEvent,
    ScannerStartEvent,
    SwarmDispatchEvent,
    TargetValidatedEvent,
)
from sdat.orchestrator import run_audit_pipeline
from sdat.wizard import OnboardingWizard

# ─────────────────────────────────────────────────────────────────────────────
# 1. CLI Startup Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_cli_version_flag(capsys):
    """sdat --version should display authoritative version and exit 0."""
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert __version__ in captured.out


def test_cli_version_subcommand(capsys):
    """sdat version should display authoritative version and exit 0."""
    code = main(["version"])
    assert code == 0
    captured = capsys.readouterr()
    assert __version__ in captured.out



def test_cli_no_args_non_interactive(capsys):
    """sdat without args in a non-interactive shell should display help and exit 0."""
    with patch("sys.stdin.isatty", return_value=False):
        code = main([])
        assert code == 0
        captured = capsys.readouterr()
        assert "usage: sdat" in captured.out
        assert "audit" in captured.out
        assert "setup" in captured.out


def test_cli_no_args_interactive_launches_wizard():
    """sdat without args in an interactive TTY should invoke OnboardingWizard."""
    with patch("sys.stdin.isatty", return_value=True):
        with patch.object(OnboardingWizard, "run_wizard") as mock_run:
            mock_res = MagicMock()
            mock_res.decisions = []
            mock_res.inventory_path = None
            mock_res.total_decisions = 0
            mock_res.implemented_count = 0
            mock_res.missing_count = 0
            mock_res.misconfigured_count = 0
            mock_res.ai_enrichment = None
            mock_run.return_value = mock_res

            code = main([])
            assert code == 0
            mock_run.assert_called_once()


def test_cli_setup_command():
    """sdat setup should launch the onboarding wizard."""
    with patch.object(OnboardingWizard, "run_wizard") as mock_run:
        mock_res = MagicMock()
        mock_res.decisions = []
        mock_res.inventory_path = None
        mock_res.total_decisions = 0
        mock_res.implemented_count = 0
        mock_res.missing_count = 0
        mock_res.misconfigured_count = 0
        mock_res.ai_enrichment = None
        mock_run.return_value = mock_res

        code = main(["setup"])
        assert code == 0
        mock_run.assert_called_once()


def test_cli_config_show_command(capsys):
    """sdat config show should display sanitized, non-secret configuration."""
    code = main(["config", "show"])
    assert code == 0
    captured = capsys.readouterr()
    assert "SDAT Active Configuration" in captured.out or "Workload Classification" in captured.out
    # Confirms secrets notice
    assert "Never stored" in captured.out or "Zero secrets" in captured.out or "Process Memory" in captured.out


def test_cli_providers_command(capsys):
    """sdat providers should list supported providers and their status."""
    code = main(["providers"])
    assert code == 0
    captured = capsys.readouterr()
    assert "deterministic" in captured.out.lower()
    assert "openrouter" in captured.out.lower()
    assert "ollama" in captured.out.lower()


# ─────────────────────────────────────────────────────────────────────────────
# 2. Target Discovery and Submodule Resolution Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_discovery_explicit_target_overrides(tmp_path):
    """Explicitly provided target overrides any inferred directory."""
    project_dir = tmp_path / "my_project"
    project_dir.mkdir()
    res = discover_target_project(explicit_target=str(project_dir))
    assert res.resolved_target == project_dir.resolve()
    assert res.is_safe_to_audit is True


def test_discovery_detects_submodule_structure(tmp_path):
    """When SDAT is placed in a submodule (<host>/system-design-tool), parent host project is detected."""
    host_project = tmp_path / "super_service"
    host_project.mkdir()
    (host_project / "package.json").write_text("{}", encoding="utf-8")
    (host_project / ".git").mkdir()

    submodule_dir = host_project / ".system-design-tool"
    submodule_dir.mkdir()
    (submodule_dir / "sdat").mkdir()
    (submodule_dir / "config").mkdir()
    (submodule_dir / "config" / "sdat.config.yaml").write_text("scanners: [python]", encoding="utf-8")

    res = discover_target_project(cwd=submodule_dir)
    assert res.is_submodule_or_nested is True
    assert res.enclosing_host_project == host_project.resolve()
    assert res.resolved_target == host_project.resolve()


def test_discovery_prevents_accidental_sdat_audit(tmp_path):
    """Standalone SDAT repository without host project is marked unsafe to audit by default."""
    sdat_dir = tmp_path / "sdat_standalone"
    sdat_dir.mkdir()
    (sdat_dir / "sdat").mkdir()
    (sdat_dir / "config").mkdir()
    (sdat_dir / "config" / "sdat.config.yaml").write_text("scanners: [python]", encoding="utf-8")

    with patch("sdat.discovery.find_source_repo_root", return_value=sdat_dir.resolve()):
        res = discover_target_project(cwd=sdat_dir)
        assert res.is_tool_repo is True
        assert res.is_safe_to_audit is False


# ─────────────────────────────────────────────────────────────────────────────
# 3. Provider Connection Validation Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_provider_validation_deterministic():
    """Deterministic mode requires no network and always returns True."""
    conf = AIConfig(enabled=False, provider="none")
    ok, msg = validate_provider_connection(conf)
    assert ok is True
    assert "Deterministic mode" in msg


def test_provider_validation_missing_key():
    """Remote provider with missing API key returns False with clear message."""
    conf = AIConfig(enabled=True, provider="openrouter", api_key=None)
    ok, msg = validate_provider_connection(conf)
    assert ok is False
    assert "API key is missing" in msg


def test_provider_validation_mock_openrouter_success():
    """Valid OpenRouter test ping succeeds without sending source code."""
    conf = AIConfig(enabled=True, provider="openrouter", api_key="test-key-mock")

    mock_resp = MagicMock()
    mock_resp.read.return_value = b'{"choices": [{"message": {"content": "OK"}}]}'
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_resp) as mock_urlopen:
        ok, msg = validate_provider_connection(conf)
        assert ok is True
        assert "Successfully connected" in msg

        # Inspect the request payload to verify NO source code was sent
        req = mock_urlopen.call_args[0][0]
        payload = req.data.decode("utf-8")
        assert "Health check: respond with 'OK'." in payload
        assert "def " not in payload
        assert "class " not in payload


# ─────────────────────────────────────────────────────────────────────────────
# 4. Onboarding Wizard Screen & Navigation Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_wizard_screen_welcome_guided():
    """Screen 1 allows selecting guided setup."""
    wizard = OnboardingWizard(non_interactive=True)
    with patch.object(wizard, "prompt_choice", return_value="1"):
        choice = wizard.screen_welcome()
        assert choice == "1"


def test_wizard_screen_privacy_notice_acknowledged():
    """Screen 3 records user acknowledgement of privacy and data notice."""
    wizard = OnboardingWizard(non_interactive=True)
    with patch.object(wizard, "prompt_choice", return_value="1"):
        wizard.screen_privacy_notice()
        assert wizard.terms_acknowledged is True


def test_wizard_screen_target_selection(tmp_path):
    """Screen 4 resolves target path."""
    target_dir = tmp_path / "app"
    target_dir.mkdir()
    wizard = OnboardingWizard(non_interactive=True)
    with patch.object(wizard, "prompt_text", return_value=str(target_dir)):
        resolved = wizard.screen_target_discovery(initial_target=str(target_dir))
        assert resolved == target_dir.resolve()
        assert wizard.target_path == target_dir.resolve()


def test_wizard_storage_summary(tmp_path):
    """Screen 5 resolves per-run report directory inside .sdat/reports/."""
    target_dir = tmp_path / "app"
    target_dir.mkdir()
    wizard = OnboardingWizard(non_interactive=True)
    wizard.target_path = target_dir
    with patch.object(wizard, "prompt_choice", return_value=""):
        wizard.screen_storage_summary()
        assert wizard.output_dir is not None
        assert ".sdat" in str(wizard.output_dir)
        assert "reports" in str(wizard.output_dir)
        assert wizard.cache_dir == target_dir / ".sdat" / "cache"


def test_wizard_mode_deterministic():
    """Screen 6 deterministic choice sets mode correctly."""
    wizard = OnboardingWizard(non_interactive=True)
    with patch.object(wizard, "prompt_choice", return_value="1"):
        wizard.screen_execution_mode()
        assert wizard.execution_mode == "deterministic"
        assert wizard.selected_provider == "none"


# ─────────────────────────────────────────────────────────────────────────────
# 5. Typed Event Emission Tests during Pipeline Execution
# ─────────────────────────────────────────────────────────────────────────────


def test_pipeline_emits_real_typed_events(tmp_path):
    """Audit pipeline emits typed events for validation, discovery, scanning, swarm, reports."""
    sample_target = tmp_path / "sample_service"
    sample_target.mkdir()
    (sample_target / "main.py").write_text(
        "import redis\n\ndef get_cache():\n    client = redis.Redis()\n    return client\n",
        encoding="utf-8",
    )

    events_received: list[Any] = []

    def event_collector(event: Any) -> None:
        events_received.append(event)

    out_dir = sample_target / ".sdat" / "reports" / "run_test"

    result = run_audit_pipeline(
        target_root=sample_target,
        output_dir=out_dir,
        enable_ai=False,
        event_callback=event_collector,
        isolate_runs=False,
    )

    assert result.total_decisions > 0

    # Verify event types were emitted
    event_types = [type(e) for e in events_received]
    assert TargetValidatedEvent in event_types
    assert DiscoveryProgressEvent in event_types
    assert ScannerStartEvent in event_types
    assert ScannerCompleteEvent in event_types
    assert EvidenceAggregationEvent in event_types
    assert SwarmDispatchEvent in event_types
    assert ReportRenderEvent in event_types
    assert AuditCompleteEvent in event_types


# ─────────────────────────────────────────────────────────────────────────────
# 6. Filesystem Safety & Run Isolation Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_audit_preserves_target_source_files(tmp_path):
    """Audit execution never modifies or deletes target application code or files."""
    sample_target = tmp_path / "user_project"
    sample_target.mkdir()

    src_file = sample_target / "server.py"
    original_code = "from fastapi import FastAPI\napp = FastAPI()\n"
    src_file.write_text(original_code, encoding="utf-8")

    readme_file = sample_target / "README.md"
    original_readme = "# My Project\nDo not modify this.\n"
    readme_file.write_text(original_readme, encoding="utf-8")

    out_dir_1 = sample_target / ".sdat" / "reports" / "run_01"
    run_audit_pipeline(target_root=sample_target, output_dir=out_dir_1, enable_ai=False)

    # Verify target project files are completely unchanged
    assert src_file.read_text(encoding="utf-8") == original_code
    assert readme_file.read_text(encoding="utf-8") == original_readme

    # Verify report artifacts exist
    assert (out_dir_1 / "01-inventory.md").is_file()
    assert (out_dir_1 / "02-gaps.md").is_file()
    assert (out_dir_1 / "03-misconfigurations.md").is_file()
    assert (out_dir_1 / "telemetry.json").is_file()

    # Second audit run into a new run directory preserves run_01
    out_dir_2 = sample_target / ".sdat" / "reports" / "run_02"
    run_audit_pipeline(target_root=sample_target, output_dir=out_dir_2, enable_ai=False)

    assert (out_dir_1 / "01-inventory.md").is_file()
    assert (out_dir_2 / "01-inventory.md").is_file()
