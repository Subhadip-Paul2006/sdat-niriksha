"""Interactive First-Run Onboarding Wizard for SDAT (NIRĪKṢĀ).

Implements the complete interactive onboarding flow for source checkouts and Git submodules:
- Screen 1: Welcome & Branding with authoritative version
- Screen 2: What SDAT does (capabilities, architecture, CEM, agents)
- Screen 3: Transparent Usage, Privacy, and Data-Handling Notice
- Screen 4: Target Project Discovery and Submodule Resolution
- Screen 5: Storage Summary Table and Confirmation
- Screen 6: Execution Mode and Provider Selection (Deterministic, Local Ollama, Remote AI)
- Screen 7: Configuration Preview and Final Confirmation
"""

from __future__ import annotations

import getpass
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional

from sdat import __version__
from sdat.ai.config import AIConfig
from sdat.ai.validation import validate_provider_connection
from sdat.config import SDATConfig, load_config
from sdat.discovery import discover_target_project, is_sdat_tool_repo
from sdat.events import AuditEventCallback
from sdat.orchestrator import AuditResult, run_audit_pipeline
from sdat.ui.console import create_panel, get_console, get_layout_width


def _get_console():
    """Centralized console accessor (backward compatibility alias)."""
    return get_console()


class OnboardingWizard:
    """Manages the 7-screen interactive onboarding flow."""

    def __init__(
        self,
        config: Optional[SDATConfig] = None,
        console: Any = None,
        non_interactive: bool = False,
    ) -> None:
        self.config = config or load_config()
        self.console = console if console is not None else _get_console()
        self.non_interactive = non_interactive

        # Wizard state
        self.target_path: Optional[Path] = None
        self.execution_mode: str = "deterministic"  # "deterministic", "local", "remote"
        self.selected_provider: str = "none"
        self.selected_model: Optional[str] = None
        self.api_key: Optional[str] = None
        self.base_url: Optional[str] = None
        self.output_dir: Optional[Path] = None
        self.cache_dir: Optional[Path] = None
        self.terms_acknowledged: bool = False
        self.run_id: str = f"audit_{int(time.time())}"

    # ─────────────────────────────────────────────────────────────────────────
    # Helper print / input methods supporting Rich and plain terminal
    # ─────────────────────────────────────────────────────────────────────────

    def print_text(self, text: str = "", style: str = "") -> None:
        if self.console:
            try:
                self.console.print(text, style=style) if style else self.console.print(text)
                return
            except Exception:
                pass
        # Strip simple rich tags if printing to plain console
        import re
        plain = re.sub(r"\[/?[\w\s=#\.-]+\]", "", text)
        print(plain)

    def print_panel(self, text: str, title: str = "", border_style: str = "cyan") -> None:
        if self.console:
            try:
                p = create_panel(text, title=title, border_style=border_style, console=self.console)
                self.console.print(p)
                return
            except Exception:
                pass
        target_w = get_layout_width(self.console)
        print("\n" + "=" * min(target_w, 60))
        if title:
            print(f"--- {title} ---")
        import re
        plain = re.sub(r"\[/?[\w\s=#\.-]+\]", "", text)
        print(plain)
        print("=" * min(target_w, 60) + "\n")

    def prompt_choice(self, prompt: str, default: str = "1") -> str:
        if self.non_interactive:
            return default
        try:
            val = input(f"{prompt} [{default}]: ").strip()
            return val if val else default
        except (EOFError, KeyboardInterrupt):
            print("\nSetup cancelled.")
            sys.exit(0)

    def prompt_text(self, prompt: str, default: str = "") -> str:
        if self.non_interactive:
            return default
        try:
            display = f"{prompt} [{default}]: " if default else f"{prompt}: "
            val = input(display).strip()
            return val if val else default
        except (EOFError, KeyboardInterrupt):
            print("\nSetup cancelled.")
            sys.exit(0)

    def prompt_password(self, prompt: str) -> str:
        if self.non_interactive:
            return ""
        try:
            val = getpass.getpass(f"{prompt} (masked): ").strip()
            return val
        except (EOFError, KeyboardInterrupt):
            print("\nSetup cancelled.")
            sys.exit(0)

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 1: Welcome & Branding
    # ─────────────────────────────────────────────────────────────────────────

    def screen_welcome(self) -> str:
        """Display Screen 1: Welcome and return choice ('1'=wizard, '2'=quick, '3'=exit)."""
        banner = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]  •  [bold white]तन्त्रविन्यास-निरीक्षा[/bold white]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue] — Version [bold green]{__version__}[/bold green]\n"
            f"[dim italic]Production System Architecture & Safeguards Auditor[/dim italic]\n\n"
            f"SDAT evaluates software codebases against production system-design concepts,\n"
            f"identifying missing architectural safeguards, reliability gaps, and misconfigurations."
        )
        self.print_panel(banner, title="Welcome to SDAT", border_style="cyan")

        self.print_text("[bold]Please select an option:[/bold]")
        self.print_text("  [cyan]1[/cyan]) Guided Setup & Interactive Audit [dim](Recommended for first-time use)[/dim]")
        self.print_text("  [cyan]2[/cyan]) Quick Offline Audit [dim](Deterministic offline mode with auto-detected target)[/dim]")
        self.print_text("  [cyan]3[/cyan]) Exit\n")

        choice = self.prompt_choice("Select an option (1-3)", default="1")
        if choice == "3":
            self.print_text("[yellow]Exiting SDAT. Goodbye![/yellow]")
            sys.exit(0)
        return choice

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 2: What SDAT Does
    # ─────────────────────────────────────────────────────────────────────────

    def screen_what_sdat_does(self) -> None:
        """Display Screen 2: What SDAT does."""
        content = (
            "[bold white]SDAT Architecture & Audit Capabilities:[/bold white]\n\n"
            "• [bold green]Multi-Language AST Fact Scanning:[/bold green]\n"
            "  Scans Python, TypeScript/JavaScript, Go, Rust, C/C++, PHP, and Java for structural\n"
            "  calls, imports, instantiations, and configuration patterns.\n\n"
            "• [bold green]Common Evidence Model (CEM):[/bold green]\n"
            "  Correlates cross-file structural facts into verifiable EvidenceBundles.\n"
            "  'Names are clues; behavior is evidence.'\n\n"
            "• [bold green]Concept Rules & KnowledgePacks:[/bold green]\n"
            "  Evaluates 46 canonical signal rules covering resilience (circuit breakers, retries),\n"
            "  data consistency, security, observability, and caching.\n\n"
            "• [bold green]Autonomous Agent Swarm:[/bold green]\n"
            "  Dispatches bounded Foundation (F-01..F-20) and Domain (D-01..D-24) audit agents.\n\n"
            "• [bold green]Optional AI Enhancement Layer:[/bold green]\n"
            "  Generates plain-language executive summaries and remediation cards. Strictly optional;\n"
            "  core deterministic analysis runs 100% offline without AI.\n\n"
            "• [bold green]Audit Reports & Telemetry:[/bold green]\n"
            "  Generates Markdown reports (Inventory, Gaps, Misconfigurations, Remediation)\n"
            "  and structured JSON telemetry with per-scanner and agent timers."
        )
        self.print_panel(content, title="Screen 2 of 7 — What SDAT Does", border_style="blue")
        self.prompt_choice("Press Enter to continue to Usage & Privacy Notice", default="")

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 3: Usage, Privacy, and Data-Handling Notice
    # ─────────────────────────────────────────────────────────────────────────

    def screen_privacy_notice(self) -> None:
        """Display Screen 3: Usage, privacy, data-handling notice, and license."""
        notice = (
            "[bold yellow]IMPORTANT: TRANSPARENT DATA-HANDLING & PRIVACY NOTICE[/bold yellow]\n\n"
            "1. [bold white]Project Files Read:[/bold white]\n"
            "   SDAT inspects source files matching enabled scanner extensions up to the configured\n"
            "   file size limit (default 2MB). All AST parsing is read-only.\n\n"
            "2. [bold white]Secret & Credential Exclusion:[/bold white]\n"
            "   SDAT strictly ignores confidential files: .env*, id_rsa, id_ed25519, *.key,\n"
            "   *.pem, *.p12, *.pfx, *.pkcs12, *.keystore, *.jks, and virtualenv/build directories.\n\n"
            "3. [bold white]Local Deterministic Mode (Default):[/bold white]\n"
            "   100% OFFLINE. No network requests are made. No source code or telemetry leaves your machine.\n\n"
            "4. [bold white]Remote AI Transmission Notice:[/bold white]\n"
            "   If you choose a remote AI provider (OpenRouter, Google Gemini, Anthropic, OpenAI):\n"
            "   SDAT will transmit project metadata, concept summaries, and [bold red]up to 3 raw code snippets[/bold red]\n"
            "   per finding to the chosen provider API to generate architectural remediation cards.\n"
            "   [italic]Never enable remote AI if your repository contains proprietary code prohibited from third-party APIs.[/italic]\n\n"
            "5. [bold white]Storage & Artifact Locations:[/bold white]\n"
            "   Reports and cache are stored strictly in the target's .sdat/ directory.\n"
            "   SDAT will NEVER modify your project's application source code, tests, or configurations.\n\n"
            "6. [bold white]License & Threat Model:[/bold white]\n"
            "   SDAT is licensed under the MIT License (Subhadip Paul, 2026). See LICENSE.\n"
            "   Threat boundaries and defense invariants are detailed in SECURITY.md.\n"
            "   (Note: No commercial terms-of-use contract is required or imposed.)"
        )
        self.print_panel(notice, title="Screen 3 of 7 — Usage, Privacy & Data Handling", border_style="yellow")

        self.print_text("Do you acknowledge and accept this notice to proceed?")
        self.print_text("  [cyan]1[/cyan]) Yes, I understand and agree to proceed")
        self.print_text("  [cyan]2[/cyan]) No, exit SDAT\n")

        ack = self.prompt_choice("Select an option (1-2)", default="1")
        if ack != "1":
            self.print_text("[yellow]Notice declined. Exiting SDAT without reading files or modifying system.[/yellow]")
            sys.exit(0)
        self.terms_acknowledged = True

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 4: Target Project Discovery and Selection
    # ─────────────────────────────────────────────────────────────────────────

    def screen_target_discovery(self, initial_target: str | None = None) -> Path:
        """Display Screen 4: Target project discovery with submodule resolution."""
        discovery = discover_target_project(explicit_target=initial_target)

        info = (
            f"[bold white]Target Project Discovery:[/bold white]\n\n"
            f"• Detected Working Directory: [cyan]{Path.cwd().resolve()}[/cyan]\n"
            f"• SDAT Tool Root: [cyan]{discovery.tool_root or 'Installed Package'}[/cyan]\n"
            f"• Detection Strategy: [italic]{discovery.detection_note}[/italic]\n\n"
        )

        if discovery.is_submodule_or_nested:
            info += (
                f"[bold green]Submodule / Nested Deployment Detected:[/bold green]\n"
                f"SDAT is located inside host project: [bold yellow]{discovery.enclosing_host_project}[/bold yellow]\n"
                f"Defaulting audit target to enclosing project rather than SDAT repository itself."
            )
        elif discovery.is_tool_repo:
            info += (
                "[bold red]Safety Notice:[/bold red] You are currently inside the standalone SDAT repository checkout.\n"
                "To prevent accidentally auditing the audit tool itself, please enter the path to the project you wish to audit."
            )
        else:
            info += f"Inferred Audit Target: [bold green]{discovery.resolved_target}[/bold green]"

        self.print_panel(info, title="Screen 4 of 7 — Target Project Selection", border_style="cyan")

        default_target = str(discovery.resolved_target)
        if discovery.is_tool_repo and not discovery.is_submodule_or_nested:
            default_target = ""

        while True:
            target_input = self.prompt_text(
                "Enter target project path" if not default_target else "Confirm or change target project path",
                default=default_target,
            )
            candidate = Path(target_input).resolve()
            if not candidate.exists():
                self.print_text(f"[bold red]Error:[/bold red] Path does not exist: {candidate}")
                continue
            if not candidate.is_dir():
                self.print_text(f"[bold red]Error:[/bold red] Path is not a directory: {candidate}")
                continue

            # Check if user accidentally selected SDAT repository itself
            if is_sdat_tool_repo(candidate):
                self.print_text(
                    f"[bold red]Warning:[/bold red] '{candidate}' is the SDAT repository itself.\n"
                    f"SDAT should be run against your target software application."
                )
                confirm = self.prompt_choice("Are you sure you want to audit the SDAT repository? (y/n)", default="n")
                if confirm.lower() not in ("y", "yes"):
                    continue

            self.target_path = candidate
            break

        return self.target_path

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 5: Storage Summary Table and Confirmation
    # ─────────────────────────────────────────────────────────────────────────

    def screen_storage_summary(self) -> None:
        """Display Screen 5: Storage paths and artifact confirmation."""
        assert self.target_path is not None
        sdat_dir = self.target_path / ".sdat"
        self.output_dir = sdat_dir / "reports" / self.run_id
        self.cache_dir = sdat_dir / "cache"

        config_path_display = "Source checkout config/sdat.config.yaml"
        if not is_sdat_tool_repo(Path.cwd()):
            config_path_display = "Bundled package configuration"

        if self.console:
            try:
                from rich import box
                from rich.table import Table
                target_w = get_layout_width(self.console)

                title_str = "[bold green]Storage Locations & Data Isolation[/bold green]"
                if target_w < 45:
                    title_str = "[bold green]Storage Locations[/bold green]"

                storage_rows = [
                    ("Target Project", str(self.target_path), "Repository being audited (READ-ONLY)"),
                    ("Runtime Config", config_path_display, "Audit rules & scanner settings"),
                    ("Credentials", "Process Memory / Env Vars Only", "Never written to files or reports"),
                    ("Cache Directory", str(self.cache_dir), "Content-hashed file scan cache"),
                    ("Audit Reports", str(self.output_dir), "Isolated per-run markdown audit reports"),
                    ("Telemetry & Diagnostics", str(self.output_dir / "telemetry.json"), "Timers, counts & agent health"),
                ]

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
                    table.add_column("Storage", style="bold white")
                    for item, loc, purp in storage_rows:
                        table.add_row(
                            f"[bold white]{item}:[/bold white] [cyan]{loc}[/cyan]\n"
                            f"  [dim]{purp}[/dim]"
                        )
                else:
                    table = Table(
                        title=title_str,
                        border_style="cyan",
                        box=box.ROUNDED,
                        width=target_w,
                        expand=True,
                    )
                    item_w = 22 if target_w >= 75 else 16
                    table.add_column("Item", style="bold white", width=item_w)
                    table.add_column("Resolved Location", style="cyan")
                    table.add_column("Purpose", style="dim")
                    for item, loc, purp in storage_rows:
                        table.add_row(item, loc, purp)

                self.print_panel(
                    "All generated artifacts are isolated in the target project's '.sdat/' folder.\n"
                    "SDAT will NOT modify any of your application source code, tests, or git settings.",
                    title="Screen 5 of 7 — Storage Paths",
                    border_style="green",
                )
                self.console.print(table)
                self.console.print()
                self.prompt_choice("Press Enter to accept storage locations and proceed", default="")
                return
            except Exception:
                pass

        # Plain fallback
        print("\n" + "=" * 60)
        print("Screen 5 of 7 — Storage Locations & Data Isolation")
        print("=" * 60)
        print(f"Target Project:          {self.target_path} (READ-ONLY)")
        print(f"Runtime Config:          {config_path_display}")
        print("Credentials:             Process Memory / Env Vars Only")
        print(f"Cache Directory:         {self.cache_dir}")
        print(f"Audit Reports:           {self.output_dir}")
        print(f"Telemetry & Diagnostics: {self.output_dir / 'telemetry.json'}")
        print("=" * 60)
        self.prompt_choice("Press Enter to accept storage locations and proceed", default="")

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 6: Execution Mode & Provider Selection
    # ─────────────────────────────────────────────────────────────────────────

    def screen_execution_mode(self) -> None:
        """Display Screen 6: Execution mode and provider selection."""
        header = (
            "[bold white]Choose Execution Mode for this Audit:[/bold white]\n\n"
            "• [bold green][1] Deterministic Offline Mode (Recommended):[/bold green]\n"
            "  100% offline. Uses multi-language AST scanners, 46 canonical rules, and swarm agents.\n"
            "  Zero external AI calls, zero network access, zero API key required.\n\n"
            "• [bold cyan][2] Local AI Runtime (Ollama):[/bold cyan]\n"
            "  Uses a local Ollama instance running on your machine (e.g. Qwen2.5-Coder or Gemma).\n"
            "  Data stays local; no third-party API or internet required.\n\n"
            "• [bold magenta][3] Remote AI Provider (BYOK — Bring Your Own Key):[/bold magenta]\n"
            "  Uses OpenRouter, Google Gemini, Anthropic Claude, or OpenAI.\n"
            "  Generates deep architectural remediation cards. Requires valid API key.\n"
            "  (Transmits metadata and code snippets across the network to provider)."
        )
        self.print_panel(header, title="Screen 6 of 7 — Execution Mode & AI Provider", border_style="magenta")

        mode_choice = self.prompt_choice("Select mode (1=Deterministic, 2=Local Ollama, 3=Remote AI)", default="1")

        if mode_choice == "2":
            # Mode 2: Local Ollama
            self.execution_mode = "local"
            self.selected_provider = "ollama"
            base_url = self.prompt_text("Enter Ollama base URL", default="http://localhost:11434")
            model = self.prompt_text("Enter Ollama model name", default="qwen2.5-coder")
            self.base_url = base_url
            self.selected_model = model

            # Test connection
            self.print_text("\n[dim]Testing local Ollama connection...[/dim]")
            test_conf = AIConfig(
                enabled=True,
                provider="ollama",
                model=model,
                base_url=base_url,
                timeout_seconds=5.0,
            )
            success, msg = validate_provider_connection(test_conf)
            if success:
                self.print_text(f"[bold green]✓ Connection test succeeded:[/bold green] {msg}\n")
            else:
                self.print_text(f"[bold red]✗ Connection check warning:[/bold red] {msg}")
                self.print_text("[yellow]You can still proceed, but AI calls will fall back to deterministic mode if unreachable.[/yellow]\n")
                cont = self.prompt_choice("Proceed with Ollama anyway, or switch to Deterministic? (1=Ollama, 2=Deterministic)", default="2")
                if cont == "2":
                    self.execution_mode = "deterministic"
                    self.selected_provider = "none"

        elif mode_choice == "3":
            # Mode 3: Remote AI Provider
            self.execution_mode = "remote"
            self.print_text("\n[bold]Select Remote Provider:[/bold]")
            self.print_text("  [cyan]1[/cyan]) OpenRouter (Supports Qwen3-Coder 480B, open-weight models) [Env: OPENROUTER_API_KEY]")
            self.print_text("  [cyan]2[/cyan]) Google Gemini / Gemma (Gemini 2.5 Flash) [Env: GEMINI_API_KEY]")
            self.print_text("  [cyan]3[/cyan]) Anthropic Claude (Claude 3.5 Sonnet) [Env: ANTHROPIC_API_KEY]")
            self.print_text("  [cyan]4[/cyan]) OpenAI / OpenAI-compatible (GPT-4o mini) [Env: OPENAI_API_KEY]\n")

            prov_choice = self.prompt_choice("Select provider (1-4)", default="1")
            prov_map = {
                "1": ("openrouter", "OPENROUTER_API_KEY", "qwen/qwen3-coder:free"),
                "2": ("gemini", "GEMINI_API_KEY", "gemini-2.5-flash"),
                "3": ("anthropic", "ANTHROPIC_API_KEY", "claude-3-5-sonnet-latest"),
                "4": ("openai", "OPENAI_API_KEY", "gpt-4o-mini"),
            }
            provider, env_var, default_model = prov_map.get(prov_choice, prov_map["1"])
            self.selected_provider = provider

            # Check if key is already in environment
            existing_key = os.environ.get(env_var)
            if existing_key:
                masked = f"{existing_key[:4]}...{existing_key[-4:]}" if len(existing_key) > 8 else "***"
                self.print_text(f"[green]Found existing API key in environment ({env_var}: {masked}).[/green]")
                use_existing = self.prompt_choice("Use this existing key? (y/n)", default="y")
                if use_existing.lower() in ("y", "yes"):
                    self.api_key = existing_key
                else:
                    self.api_key = self.prompt_password(f"Enter {provider.capitalize()} API Key")
            else:
                self.print_text(f"[dim]No existing {env_var} found in environment.[/dim]")
                self.api_key = self.prompt_password(f"Enter {provider.capitalize()} API Key")

            # Store in process memory for this run
            if self.api_key:
                os.environ[env_var] = self.api_key
                if provider == "gemini":
                    os.environ["GOOGLE_API_KEY"] = self.api_key

            model = self.prompt_text(f"Enter model identifier for {provider}", default=default_model)
            self.selected_model = model

            # Offer connection test
            test_now = self.prompt_choice("Run safe connection test? (Zero source code sent) (y/n)", default="y")
            if test_now.lower() in ("y", "yes") and self.api_key:
                self.print_text("\n[dim]Testing provider connection with non-source ping...[/dim]")
                test_conf = AIConfig(
                    enabled=True,
                    provider=provider,
                    api_key=self.api_key,
                    model=model,
                    timeout_seconds=10.0,
                )
                success, msg = validate_provider_connection(test_conf)
                if success:
                    self.print_text(f"[bold green]✓ Provider connection verified:[/bold green] {msg}\n")
                else:
                    self.print_text(f"[bold red]✗ Provider connection test failed:[/bold red] {msg}")
                    self.print_text("[yellow]Falling back to Deterministic Mode is recommended if credentials are invalid.[/yellow]\n")
                    fb = self.prompt_choice("Keep remote provider anyway or switch to Deterministic? (1=Keep, 2=Deterministic)", default="2")
                    if fb == "2":
                        self.execution_mode = "deterministic"
                        self.selected_provider = "none"

        else:
            # Mode 1: Deterministic
            self.execution_mode = "deterministic"
            self.selected_provider = "none"
            self.selected_model = None

    # ─────────────────────────────────────────────────────────────────────────
    # Screen 7: Configuration Preview and Final Confirmation
    # ─────────────────────────────────────────────────────────────────────────

    def screen_preview_and_confirm(self) -> bool:
        """Display Screen 7: Configuration summary and final confirmation. Returns True if confirmed."""
        assert self.target_path is not None
        assert self.output_dir is not None

        enabled_scanners = [
            lang for lang, conf in self.config.scanners.items()
            if conf and lang != "all"
        ] if isinstance(self.config.scanners, dict) else list(self.config.scanners)

        preview = (
            f"[bold white]Pre-Audit Configuration Summary:[/bold white]\n\n"
            f"• [bold]Target Repository:[/bold]      [bold yellow]{self.target_path}[/bold yellow]\n"
            f"• [bold]Execution Mode:[/bold]         [bold green]{self.execution_mode.upper()}[/bold green]\n"
            f"• [bold]AI Provider / Model:[/bold]    {self.selected_provider} / {self.selected_model or 'None (Deterministic)'}\n"
            f"• [bold]Network Transmission:[/bold]   {'NO — 100% Offline' if self.execution_mode != 'remote' else 'YES — Code snippets sent to provider'}\n"
            f"• [bold]Active Scanners:[/bold]        {', '.join(enabled_scanners[:6]) or 'All default scanners'}\n"
            f"• [bold]Report Output Dir:[/bold]      [cyan]{self.output_dir}[/cyan]\n"
            f"• [bold]Cache Storage:[/bold]          [dim]{self.cache_dir}[/dim]\n"
            f"• [bold]File Safety:[/bold]            Target project application files are [bold green]UNTOUCHED[/bold green].\n"
        )
        self.print_panel(preview, title="Screen 7 of 7 — Ready to Audit", border_style="green")

        self.print_text("Options:")
        self.print_text("  [cyan]1[/cyan]) Start Audit Now")
        self.print_text("  [cyan]2[/cyan]) Change Settings")
        self.print_text("  [cyan]3[/cyan]) Cancel & Exit\n")

        choice = self.prompt_choice("Select an option (1-3)", default="1")
        if choice == "1":
            return True
        elif choice == "2":
            return False  # Re-run configuration
        else:
            self.print_text("[yellow]Audit cancelled by user.[/yellow]")
            sys.exit(0)

    # ─────────────────────────────────────────────────────────────────────────
    # Complete Workflow Execution
    # ─────────────────────────────────────────────────────────────────────────

    def run_wizard(
        self,
        initial_target: str | None = None,
        event_callback: Optional[AuditEventCallback] = None,
    ) -> AuditResult:
        """Run the complete 7-screen wizard and execute the audit."""
        # Screen 1
        welcome_choice = self.screen_welcome()
        if welcome_choice == "2":
            # Quick deterministic mode
            self.execution_mode = "deterministic"
            self.selected_provider = "none"
            self.target_path = self.screen_target_discovery(initial_target)
            self.screen_storage_summary()
        else:
            # Full 7-screen flow
            self.screen_what_sdat_does()
            self.screen_privacy_notice()

            while True:
                self.target_path = self.screen_target_discovery(initial_target)
                self.screen_storage_summary()
                self.screen_execution_mode()
                confirmed = self.screen_preview_and_confirm()
                if confirmed:
                    break
                self.print_text("\n[yellow]Restarting configuration wizard...[/yellow]\n")

        # Execute the audit with real progress
        assert self.target_path is not None
        assert self.output_dir is not None

        enable_ai = self.execution_mode in ("local", "remote")
        ai_model = self.selected_model

        self.print_text("\n[bold cyan]Starting System Design Audit...[/bold cyan]\n")

        return run_audit_pipeline(
            target_root=self.target_path,
            output_dir=self.output_dir,
            enable_ai=enable_ai,
            ai_model=ai_model,
            config=self.config,
            event_callback=event_callback,
            isolate_runs=False,  # Output dir is already isolated: output_dir contains run_id!
        )
