"""SDAT CLI Entry Point — NIRĪKṢĀ (तन्त्रविन्यास-निरीक्षा).

Production-grade developer tool CLI with Rich styling, truthful real-time progress,
severity breakdown, Gemma 4 reasoning status, and actionable remediation cards.

Supported Commands:
- sdat (no args): Interactive onboarding wizard (when run in TTY) or help display.
- sdat setup: Interactive first-run onboarding wizard.
- sdat audit <target>: Run a full system-design audit on a codebase.
- sdat config show: Display sanitized, non-secret configuration settings.
- sdat providers: List supported AI providers and their current readiness.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

# Ensure clean UTF-8 encoding in Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from sdat import __version__
from sdat.ai.config import AIConfig
from sdat.ai.validation import validate_provider_connection
from sdat.concepts import Priority
from sdat.config import load_config
from sdat.discovery import discover_target_project
from sdat.events import (
    AgentCompleteEvent,
    AgentFailureEvent,
    AgentRetryEvent,
    AgentStartEvent,
    AIEnrichmentCompleteEvent,
    AIEnrichmentStartEvent,
    AuditCompleteEvent,
    AuditEventCallback,
    DiscoveryProgressEvent,
    EvidenceAggregationEvent,
    ReportRenderEvent,
    ScannerCompleteEvent,
    ScannerStartEvent,
    SwarmDispatchEvent,
    TargetValidatedEvent,
)
from sdat.models import DecisionStatus
from sdat.orchestrator import run_audit_pipeline
from sdat.ui.console import (
    create_panel,
    get_console,
    get_layout_width,
    is_stream_interactive,
    print_brand,
    print_terminal_diagnostics,
    print_version,
    render_config_panel,
)
from sdat.wizard import OnboardingWizard


def _get_console():
    """Centralized console accessor (backward compatibility alias)."""
    return get_console()


def _print_brand() -> None:
    """Print NIRĪKṢĀ brand header banner (backward compatibility alias)."""
    print_brand(get_console())


def _create_cli_event_callback(console: Any) -> AuditEventCallback:
    """Create a progress event sink displaying truthful, real-time audit milestones."""
    def _callback(event: Any) -> None:
        if isinstance(event, TargetValidatedEvent):
            msg = f"[bold green]✓ Target verified:[/bold green] {event.target_root}"
            if console:
                console.print(msg)
            else:
                print(f"✓ Target verified: {event.target_root}")

        elif isinstance(event, DiscoveryProgressEvent):
            langs = ", ".join(event.scanners_enabled[:5])
            msg = f"[bold cyan]• Scanners active:[/bold cyan] {len(event.scanners_enabled)} ({langs})"
            if console:
                console.print(msg)
            else:
                print(f"• Scanners active: {len(event.scanners_enabled)} ({langs})")

        elif isinstance(event, ScannerStartEvent):
            msg = f"[dim]  ▶ Scanner [{event.language}]: scanning {event.files_to_scan} files...[/dim]"
            if console:
                console.print(msg)
            else:
                print(f"  ▶ Scanner [{event.language}]: scanning {event.files_to_scan} files...")

        elif isinstance(event, ScannerCompleteEvent):
            msg = f"[green]  ✓ Scanner [{event.language}]:[/green] {event.files_scanned} files, {event.facts_extracted} facts ({event.duration_ms:.1f}ms)"
            if console:
                console.print(msg)
            else:
                print(f"  ✓ Scanner [{event.language}]: {event.files_scanned} files, {event.facts_extracted} facts ({event.duration_ms:.1f}ms)")

        elif isinstance(event, EvidenceAggregationEvent):
            msg = f"[bold cyan]• Evidence Model:[/bold cyan] {event.total_raw_facts} raw facts correlated into {event.bundles_created} evidence bundles"
            if console:
                console.print(msg)
            else:
                print(f"• Evidence Model: {event.total_raw_facts} raw facts correlated into {event.bundles_created} bundles")

        elif isinstance(event, SwarmDispatchEvent):
            msg = f"[bold cyan]• Swarm Dispatch:[/bold cyan] {len(event.active_agents)} agents active (concurrency limit={event.max_workers})"
            if console:
                console.print(msg)
            else:
                print(f"• Swarm Dispatch: {len(event.active_agents)} agents active (workers={event.max_workers})")

        elif isinstance(event, AgentStartEvent):
            msg = f"[dim]  ▶ Agent [{event.agent_id}]: {event.agent_name} running...[/dim]"
            if console:
                console.print(msg)
            else:
                print(f"  ▶ Agent [{event.agent_id}]: {event.agent_name} running...")

        elif isinstance(event, AgentCompleteEvent):
            msg = f"[green]  ✓ Agent [{event.agent_id}]:[/green] evaluated {event.decisions_count} concepts ({event.duration_ms:.1f}ms)"
            if console:
                console.print(msg)
            else:
                print(f"  ✓ Agent [{event.agent_id}]: evaluated {event.decisions_count} concepts ({event.duration_ms:.1f}ms)")

        elif isinstance(event, AgentRetryEvent):
            msg = f"[yellow]  ⚠ Agent [{event.agent_id}]: retry {event.attempt}/{event.max_retries} ({event.error})[/yellow]"
            if console:
                console.print(msg)
            else:
                print(f"  ⚠ Agent [{event.agent_id}]: retry {event.attempt}/{event.max_retries} ({event.error})")

        elif isinstance(event, AgentFailureEvent):
            msg = f"[red]  ✗ Agent [{event.agent_id}]: execution failed ({event.error})[/red]"
            if console:
                console.print(msg)
            else:
                print(f"  ✗ Agent [{event.agent_id}]: execution failed ({event.error})")

        elif isinstance(event, AIEnrichmentStartEvent):
            status = "enabled" if event.is_enabled else "disabled / deterministic"
            msg = f"[bold magenta]• AI Reasoning:[/bold magenta] provider={event.provider}, model={event.model} ({status})"
            if console:
                console.print(msg)
            else:
                print(f"• AI Reasoning: provider={event.provider}, model={event.model} ({status})")

        elif isinstance(event, AIEnrichmentCompleteEvent):
            if event.success:
                cached_tag = " [cached]" if event.is_cached else ""
                msg = f"[bold green]✓ AI Reasoning Complete:[/bold green] {event.remediations_count} remediation cards generated ({event.duration_seconds:.2f}s){cached_tag}"
            else:
                reason = event.error or "Deterministic offline mode"
                msg = f"[bold cyan]• AI Reasoning Notice:[/bold cyan] Deterministic analysis active ({reason})"
            if console:
                console.print(msg)
            else:
                from sdat.ui.console import strip_markup
                print(strip_markup(msg))

        elif isinstance(event, ReportRenderEvent):
            msg = f"[dim]  ▶ Report generated: {event.report_name}[/dim]"
            if console:
                console.print(msg)
            else:
                print(f"  ▶ Report generated: {event.report_name}")

        elif isinstance(event, AuditCompleteEvent):
            msg = f"[bold green]✓ Audit Pipeline Finished:[/bold green] {event.total_decisions} concepts evaluated in {event.duration_seconds:.2f}s"
            if console:
                console.print(msg)
            else:
                print(f"✓ Audit Pipeline Finished: {event.total_decisions} concepts evaluated in {event.duration_seconds:.2f}s")

    return _callback


def _render_audit_summary(res, elapsed: float, target_name: str, reports_dir: str | None = None) -> None:
    reports_location = reports_dir or res.inventory_path or "docs/audit"
    console = _get_console()
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout

    crit_count = sum(1 for d in res.decisions if d.priority == Priority.CRITICAL and d.status in (DecisionStatus.MISSING, DecisionStatus.MISCONFIGURED))
    high_count = sum(1 for d in res.decisions if d.priority == Priority.HIGH and d.status in (DecisionStatus.MISSING, DecisionStatus.MISCONFIGURED))
    med_count = sum(1 for d in res.decisions if d.priority == Priority.MEDIUM and d.status in (DecisionStatus.MISSING, DecisionStatus.MISCONFIGURED))
    low_count = sum(1 for d in res.decisions if d.priority == Priority.LOW and d.status in (DecisionStatus.MISSING, DecisionStatus.MISCONFIGURED))
    info_count = sum(1 for d in res.decisions if d.priority == Priority.INFO or d.status == DecisionStatus.IMPLEMENTED)

    ai_res = res.ai_enrichment

    is_interactive = is_stream_interactive(target_file) or bool(console and getattr(console, "is_terminal", False))

    # Clean plain-text fallback for redirected streams (D3.2, D3.5)
    if not is_interactive:
        bar = "=" * min(get_layout_width(console), 60)
        print(f"\n{bar}", file=target_file)
        print("AUDIT COMPLETE", file=target_file)
        print(bar, file=target_file)
        print(f"Project: {target_name}", file=target_file)
        print(f"Concepts evaluated: {res.total_decisions}", file=target_file)
        print(f"Implemented: {res.implemented_count} | Missing: {res.missing_count} | Misconfigured: {res.misconfigured_count}", file=target_file)
        print(f"Severity: CRITICAL={crit_count}, HIGH={high_count}, MEDIUM={med_count}, LOW/INFO={low_count}/{info_count}", file=target_file)
        ai_label = ai_res.execution_mode if ai_res and hasattr(ai_res, "execution_mode") else "Deterministic Mode (AI Disabled)"
        print(f"AI Reasoning Engine: {ai_label}", file=target_file)
        print(f"Audit duration: {elapsed:.2f}s", file=target_file)
        print(f"Reports: {reports_location}", file=target_file)
        print(f"{bar}\n", file=target_file)
        return

    try:
        from rich import box
        from rich.table import Table

        if not console:
            raise RuntimeError("Rich console unavailable")

        if ai_res:
            exec_mode = getattr(ai_res, "execution_mode", "")
            if exec_mode == "Live Inference":
                prov_str = f" via {ai_res.provider.title()}" if ai_res.provider not in ("none", "deterministic") else ""
                ai_badge = f"[bold green]{ai_res.model} ✓[/bold green] [dim](Live Inference{prov_str})[/dim]"
            elif exec_mode == "Offline Cached":
                ai_badge = f"[bold green]{ai_res.model} (Cached) ✓[/bold green] [dim](Offline Cached)[/dim]"
            elif exec_mode == "Deterministic Fallback":
                ai_badge = f"[yellow]Deterministic Fallback[/yellow] [dim]({ai_res.error or 'provider unavailable'})[/dim]"
            else:
                ai_badge = "[bold cyan]Deterministic Mode (AI Disabled)[/bold cyan]"
        else:
            ai_badge = "[bold cyan]Deterministic Mode (AI Disabled)[/bold cyan]"

        target_w = get_layout_width(console)
        table_title = "[bold green]AUDIT COMPLETE[/bold green]"

        if target_w < 55:
            # Stacked 1-column layout for narrow terminals (D3.3)
            table = Table(
                title=table_title,
                border_style="green",
                box=box.ROUNDED,
                show_header=False,
                width=target_w,
                expand=True,
            )
            table.add_column("Summary", style="bold white")
            table.add_row(f"[bold white]Target Project:[/bold white] [bold yellow]{target_name}[/bold yellow]")
            table.add_row(f"[bold white]Concepts Evaluated:[/bold white] {res.total_decisions}")
            table.add_row(f"[bold white]Implemented Patterns:[/bold white] [green]{res.implemented_count}[/green]")
            table.add_row(f"[bold white]Architectural Gaps:[/bold white] [red]{res.missing_count}[/red]")
            table.add_row(f"[bold white]Misconfigurations:[/bold white] [yellow]{res.misconfigured_count}[/yellow]")
            table.add_row(f"[bold white]Severity (Crit/High/Med):[/bold white] [bold red]{crit_count}[/bold red] / [red]{high_count}[/red] / [yellow]{med_count}[/yellow]")
            table.add_row(f"[bold white]AI Reasoning Engine:[/bold white] {ai_badge}")
            table.add_row(f"[bold white]Audit Duration:[/bold white] {elapsed:.2f}s")
            table.add_row(f"[bold white]Reports Location:[/bold white] [underline cyan]{reports_location}[/underline cyan]")
        else:
            metric_w = 26 if target_w >= 75 else 20
            table = Table(
                title=table_title,
                border_style="green",
                box=box.ROUNDED,
                show_header=True,
                width=target_w,
                expand=True,
            )
            table.add_column("Metric", style="bold white", width=metric_w)
            table.add_column("Value", style="bold cyan")

            table.add_row("Target Project", f"[bold yellow]{target_name}[/bold yellow]")
            table.add_row("Concepts Evaluated", str(res.total_decisions))
            table.add_row("Implemented Patterns", f"[green]{res.implemented_count}[/green]")
            table.add_row("Architectural Gaps", f"[red]{res.missing_count}[/red]")
            table.add_row("Misconfigurations", f"[yellow]{res.misconfigured_count}[/yellow]")
            table.add_row("Severity: CRITICAL", f"[bold red]{crit_count}[/bold red]")
            table.add_row("Severity: HIGH", f"[red]{high_count}[/red]")
            table.add_row("Severity: MEDIUM", f"[yellow]{med_count}[/yellow]")
            table.add_row("Severity: LOW / INFO", f"[blue]{low_count}[/blue] / [dim]{info_count}[/dim]")
            table.add_row("AI Reasoning Engine", ai_badge)
            table.add_row("Audit Duration", f"{elapsed:.2f}s")
            table.add_row("Reports Location", f"[underline cyan]{reports_location}[/underline cyan]")

        console.print()
        console.print(table)

        # Top Risk Card
        top_risk = None
        if ai_res and ai_res.remediations:
            top_risk = ai_res.remediations[0]

        if top_risk:
            ev_summary = (
                f"{top_risk.evidence[0].get('file', '')}:{top_risk.evidence[0].get('line', '')} "
                f"({top_risk.evidence[0].get('snippet', '')[:60]}...)"
                if top_risk.evidence and top_risk.evidence[0].get("file")
                else "Structural absence in repository AST facts"
            )
            ai_model_name = ai_res.model if ai_res and ai_res.model != "none" else "Rule Engine"
            reasoning = top_risk.ai_reasoning or top_risk.gemma_reasoning
            risk_text = (
                f"[bold red]Finding:[/bold red] {top_risk.finding}\n"
                f"[bold cyan]Evidence:[/bold cyan] {ev_summary}\n"
                f"[bold magenta]AI Reasoning ({ai_model_name}):[/bold magenta] {reasoning}\n"
                f"[bold green]Recommended Solution:[/bold green] {top_risk.recommended_solution}\n"
                f"[dim]See 04-remediation.md for step-by-step implementation and validation criteria.[/dim]"
            )
            console.print()
            console.print(
                create_panel(
                    risk_text,
                    title=f"[bold red]Top Architectural Risk ({top_risk.severity.upper()}): {top_risk.concept_name}[/bold red]",
                    border_style="red",
                    console=console,
                )
            )

        console.print()
        console.print("[dim]Generated Report Artifacts:[/dim]")
        console.print("  • [green]01-inventory.md[/green]           [dim]Implemented architecture inventory[/dim]")
        console.print("  • [yellow]02-gaps.md[/yellow]                [dim]Missing foundational concepts[/dim]")
        console.print("  • [red]03-misconfigurations.md[/red]   [dim]Architecture smells and antipatterns[/dim]")
        console.print("  • [bold cyan]04-remediation.md[/bold cyan]        [dim]Actionable remediation action plans & validation[/dim]")
        console.print("  • [dim]telemetry.json[/dim]           [dim]Scanner timers & swarm telemetry[/dim]")
        console.print()
        console.print(f"[bold]Next Steps:[/bold] Open [underline cyan]{reports_location}[/underline cyan] to review findings.")
        console.print()

    except Exception:
        print("\n" + "=" * 60)
        print("AUDIT COMPLETE")
        print("=" * 60)
        print(f"Project: {target_name}")
        print(f"Concepts evaluated: {res.total_decisions}")
        print(f"Implemented: {res.implemented_count} | Missing: {res.missing_count} | Misconfigured: {res.misconfigured_count}")
        print(f"Reports: {reports_location}")
        print("=" * 60 + "\n")


def _cmd_config_show(config_path: str | None = None, diagnose: bool = False) -> int:
    """Display sanitized, non-secret configuration settings."""
    console = _get_console()
    _print_brand()
    try:
        conf = load_config(config_path)
    except Exception as exc:
        print(f"ERROR: Could not load configuration: {exc}", file=sys.stderr)
        return 1

    ai_conf = conf.to_ai_config()
    scanners_str = (
        ", ".join(conf.scanners.keys())
        if isinstance(conf.scanners, dict)
        else ", ".join(conf.scanners)
    )

    items = [
        ("Workload Classification", conf.project_type),
        ("Max Concurrency Workers", str(conf.max_workers)),
        ("Agent Timeout", f"{conf.agent_timeout_seconds}s"),
        ("Active Scanners", scanners_str),
        ("Foundation Agents", ", ".join(conf.foundation_agents)),
        ("Domain Agents", ", ".join(conf.domain_agents)),
        ("AI Provider", ai_conf.provider),
        ("AI Model", str(ai_conf.model)),
        ("AI Context Budget", f"{ai_conf.context_budget_tokens} tokens"),
        ("API Key Storage", "Environment / Process Memory Only (Never stored in file)"),
    ]

    render_config_panel(items, console=console)
    if diagnose:
        print_terminal_diagnostics(console=console)
    return 0


def _cmd_providers() -> int:
    """List supported AI providers and check their current readiness."""
    _print_brand()
    providers_info = [
        ("deterministic", "None (Built-in)", "Offline AST scanners and 46 rules", True, "Always Ready (100% offline)"),
        ("ollama", "None (Local HTTP)", "Local Ollama runtime", None, "Check local endpoint"),
        ("openrouter", "OPENROUTER_API_KEY", "OpenRouter (Qwen3-Coder, DeepSeek)", bool(os.environ.get("OPENROUTER_API_KEY")), "BYOK API Key"),
        ("gemini", "GEMINI_API_KEY", "Google Gemini / Gemma", bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")), "BYOK API Key"),
        ("anthropic", "ANTHROPIC_API_KEY", "Anthropic Claude", bool(os.environ.get("ANTHROPIC_API_KEY")), "BYOK API Key"),
        ("openai", "OPENAI_API_KEY", "OpenAI / Compatible", bool(os.environ.get("OPENAI_API_KEY")), "BYOK API Key"),
    ]

    console = _get_console()
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout
    is_interactive = is_stream_interactive(target_file) or bool(console and getattr(console, "is_terminal", False))

    # Clean plain-text fallback for redirected output (D3.2, D3.5)
    if not is_interactive:
        print("\n--- Supported AI Providers ---", file=target_file)
        for pid, env_var, desc, ready, _ in providers_info:
            ready_str = "READY" if ready else ("RUNNING" if ready is None else "NEEDS_KEY")
            print(f"• {pid:14} (Env: {env_var:20}) -> {ready_str}", file=target_file)
        print("-" * 50 + "\n", file=target_file)
        return 0

    if console:
        from rich import box
        from rich.table import Table
        target_w = get_layout_width(console)

        title_str = "[bold green]Supported AI Providers & Runtime Status[/bold green]"
        if target_w < 45:
            title_str = "[bold green]Supported AI Providers[/bold green]"
        if target_w < 32:
            title_str = "[bold green]AI Providers[/bold green]"

        if target_w < 65:
            # Responsive stacked layout for narrow terminals (D3.3)
            table = Table(
                title=title_str,
                border_style="cyan",
                box=box.ROUNDED,
                width=target_w,
                show_header=False,
                expand=True,
            )
            table.add_column("Provider", style="bold white")
            for pid, env_var, desc, ready, note in providers_info:
                if pid == "deterministic":
                    status = "[green]✓ Ready (Offline)[/green]"
                elif pid == "ollama":
                    ollama_conf = AIConfig(enabled=True, provider="ollama", timeout_seconds=1.0)
                    ok, _ = validate_provider_connection(ollama_conf)
                    status = "[green]✓ Running[/green]" if ok else "[dim]Not Running (Offline)[/dim]"
                else:
                    status = "[green]✓ Key Set in Env[/green]" if ready else "[yellow]Missing Env Key[/yellow]"
                table.add_row(
                    f"[bold white]{pid}[/bold white] — {status}\n"
                    f"  [yellow]Env:[/yellow] {env_var}\n"
                    f"  [dim]{desc}[/dim]"
                )
        else:
            table = Table(
                title=title_str,
                border_style="cyan",
                box=box.ROUNDED,
                width=target_w,
                expand=True,
            )
            pid_w = 16 if target_w >= 75 else 13
            table.add_column("Provider ID", style="bold white", width=pid_w)
            table.add_column("Credential Variable", style="yellow")
            table.add_column("Description", style="dim")
            table.add_column("Status", style="bold")

            for pid, env_var, desc, ready, note in providers_info:
                if pid == "deterministic":
                    status = "[green]✓ Ready (Offline)[/green]"
                elif pid == "ollama":
                    ollama_conf = AIConfig(enabled=True, provider="ollama", timeout_seconds=1.0)
                    ok, _ = validate_provider_connection(ollama_conf)
                    status = "[green]✓ Running[/green]" if ok else "[dim]Not Running (Offline)[/dim]"
                else:
                    status = "[green]✓ Key Set in Env[/green]" if ready else "[yellow]Missing Env Key[/yellow]"
                table.add_row(pid, env_var, desc, status)

        console.print()
        console.print(table)
        console.print()
        return 0

    print("\n--- Supported AI Providers ---")
    for pid, env_var, desc, ready, _ in providers_info:
        ready_str = "Configured" if ready else "Unset"
        print(f"• {pid:14} (Env: {env_var:20}) -> {ready_str}")
    print("------------------------------\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sdat",
        description="निरीक्षा (तन्त्रविन्यास-निरीक्षा) — System Design Audit Tool. Developed by Subhadip Paul.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"SDAT {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: audit
    audit_parser = subparsers.add_parser("audit", help="Run a full system-design audit on a codebase")
    audit_parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Target repository path (defaults to auto-detected host project or current directory)",
    )
    audit_parser.add_argument(
        "--config",
        default=None,
        help="Path to SDAT configuration file",
    )
    audit_parser.add_argument(
        "-o",
        "--output-dir",
        "--output",
        dest="output_dir",
        default=None,
        help="Directory to write audit reports into (default: <target>/.sdat/reports/<run-id>)",
    )
    audit_parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Disable AI reasoning and run purely deterministic offline audit",
    )
    audit_parser.add_argument(
        "--model",
        default=None,
        help="AI model identifier override (e.g. qwen/qwen3-coder:free, gemma-2-9b-it)",
    )
    audit_parser.add_argument(
        "--project-type",
        default=None,
        help="Explicit workload classification (for example backend, frontend, ml, or nlp)",
    )
    audit_parser.add_argument(
        "--isolate-runs",
        action="store_true",
        help="Store reports in a dedicated timestamped subdirectory (<output_dir>/<run_id>)",
    )
    audit_parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Run without prompting (fail fast on ambiguous targets or missing required settings)",
    )

    # Command: setup
    setup_parser = subparsers.add_parser("setup", help="Launch interactive first-run onboarding wizard")
    setup_parser.add_argument(
        "--target",
        default=None,
        help="Initial target path for setup wizard",
    )
    setup_parser.add_argument(
        "--config",
        default=None,
        help="Path to SDAT configuration file",
    )

    # Command: config
    config_parser = subparsers.add_parser("config", help="Inspect SDAT configuration")
    config_sub = config_parser.add_subparsers(dest="config_action", help="Config actions")
    show_parser = config_sub.add_parser("show", help="Display sanitized non-secret settings")
    show_parser.add_argument("--config", default=None, help="Path to config file")
    show_parser.add_argument("--diagnose", action="store_true", help="Include terminal capability diagnosis")

    diag_parser = config_sub.add_parser("diagnose", help="Diagnose terminal rendering capabilities and environment")
    diag_parser.add_argument("--config", default=None, help="Path to config file")

    # Command: providers
    subparsers.add_parser("providers", help="List supported AI providers and check status")

    # Command: version
    subparsers.add_parser("version", help="Display SDAT version and system release status")

    args = parser.parse_args(argv)

    # Version command
    if args.command == "version":
        print_version(_get_console())
        return 0

    # 1. No subcommand provided: `sdat`
    if args.command is None:
        if sys.stdin.isatty():
            # Interactive terminal -> Launch Wizard
            wizard = OnboardingWizard()
            console = _get_console()
            event_cb = _create_cli_event_callback(console)
            start_time = time.time()
            try:
                res = wizard.run_wizard(event_callback=event_cb)
                elapsed = time.time() - start_time
                target_name = wizard.target_path.name if wizard.target_path else "target"
                _render_audit_summary(res, elapsed, target_name, str(wizard.output_dir))
                return 0
            except KeyboardInterrupt:
                print("\nAudit interrupted by user.")
                return 130
            except Exception as exc:
                print(f"\nERROR: Wizard execution failed: {exc}", file=sys.stderr)
                return 1
        else:
            # Non-interactive shell (CI / script) -> print help and exit
            parser.print_help()
            return 0

    # 2. Command: `setup`
    if args.command == "setup":
        wizard = OnboardingWizard(config=load_config(getattr(args, "config", None)))
        console = _get_console()
        event_cb = _create_cli_event_callback(console)
        start_time = time.time()
        try:
            res = wizard.run_wizard(initial_target=args.target, event_callback=event_cb)
            elapsed = time.time() - start_time
            target_name = wizard.target_path.name if wizard.target_path else "target"
            _render_audit_summary(res, elapsed, target_name, str(wizard.output_dir))
            return 0
        except KeyboardInterrupt:
            print("\nSetup cancelled.")
            return 130
        except Exception as exc:
            print(f"\nERROR: Setup failed: {exc}", file=sys.stderr)
            return 1

    # 3. Command: `config`
    if args.command == "config":
        if getattr(args, "config_action", None) == "diagnose":
            _print_brand()
            print_terminal_diagnostics(_get_console())
            return 0
        return _cmd_config_show(
            getattr(args, "config", None),
            diagnose=getattr(args, "diagnose", False),
        )

    # 4. Command: `providers`
    if args.command == "providers":
        return _cmd_providers()

    # 5. Command: `audit`
    if args.command == "audit":
        try:
            config = load_config(args.config)
        except (ValueError, FileNotFoundError) as exc:
            print(f"\nERROR: Invalid SDAT config: {exc}", file=sys.stderr)
            return 2

        _print_brand()

        # Discover / validate target safely
        discovery = discover_target_project(explicit_target=args.target)
        if not discovery.is_safe_to_audit:
            # Prevent auditing SDAT repo itself unless explicitly confirmed or submoduled
            if discovery.is_submodule_or_nested and discovery.enclosing_host_project:
                target_path = discovery.enclosing_host_project
                print(f"Notice: SDAT launched inside submodule; auditing host project: {target_path}")
            elif args.non_interactive or not sys.stdin.isatty():
                print(
                    f"\nERROR: Target directory points to the SDAT tool repository itself ({discovery.resolved_target}).\n"
                    f"Please specify a target project to audit: sdat audit <path_to_project>",
                    file=sys.stderr,
                )
                return 1
            else:
                print(f"\nWarning: Target points to the SDAT tool repository itself ({discovery.resolved_target}).")
                prompt_val = input("Enter target project path to audit: ").strip()
                if not prompt_val:
                    print("Audit cancelled.")
                    return 1
                target_path = Path(prompt_val).resolve()
        else:
            target_path = discovery.resolved_target

        if not target_path.exists() or not target_path.is_dir():
            print(f"\nERROR: Target directory does not exist or is not a directory: {target_path}", file=sys.stderr)
            return 1

        target_name = target_path.name

        # Resolve output directory
        run_id = f"audit_{int(time.time())}"
        if args.output_dir:
            output_dir = Path(args.output_dir)
            isolate_runs = args.isolate_runs
        else:
            # Default isolated output directory per run
            output_dir = target_path / ".sdat" / "reports" / run_id
            isolate_runs = False

        console = _get_console()
        event_cb = _create_cli_event_callback(console)
        start_time = time.time()

        try:
            result = run_audit_pipeline(
                target_root=target_path,
                output_dir=output_dir,
                project_type=args.project_type,
                max_workers=config.max_workers,
                agent_timeout_seconds=config.agent_timeout_seconds,
                enable_ai=not args.no_ai,
                ai_model=args.model,
                config=config,
                event_callback=event_cb,
                isolate_runs=isolate_runs,
            )
            elapsed = time.time() - start_time
            _render_audit_summary(result, elapsed, target_name, str(output_dir))
            return 0
        except FileNotFoundError as exc:
            print(f"\nERROR: Target directory not found: {exc}", file=sys.stderr)
            return 1
        except PermissionError as exc:
            print(f"\nERROR: Permission denied: {exc}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            print("\nAudit cancelled by user.")
            return 130
        except Exception as exc:
            print(f"\nERROR: Audit execution error: {exc}", file=sys.stderr)
            return 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
