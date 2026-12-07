# SDAT CLI Reference Runbook

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative operational reference and command runbook documenting all SDAT CLI subcommands, arguments, options, and exit codes. |
| **Scope** | `sdat/cli.py` (lines 1–724), `sdat/orchestrator.py`, and CLI binaries `sdat` and `niriksha`. |
| **Intended Consumers** | Software engineers, devops teams, CI/CD pipeline integrators, automated scripts. |
| **Source References** | `sdat/cli.py`, `sdat/orchestrator.py::run_audit_pipeline()`, `.sdat/commands/README.md`. |
| **Relationships** | Cross-references [`.sdat/workflows/audit-workflow.md`](../workflows/audit-workflow.md) and [`.sdat/instructions/configuration-spec.md`](../instructions/configuration-spec.md). |

---

## 1. Command-Line Entry Points & Synopsis

SDAT provides two equivalent executable commands registered via `pyproject.toml`:
- `sdat`: Canonical CLI command.
- `niriksha`: Traditional Sanskrit alias (*तन्त्रविन्यास-निरीक्षा*).

Both commands invoke the exact same CLI entry point `sdat.cli.main()`.

### Subcommand Matrix

| Command | Primary Function | Interaction Mode |
|:---|:---|:---:|
| `sdat` (no args) | Launches interactive onboarding wizard or shows help | TTY / Terminal |
| `sdat setup` | First-run interactive provider & path configuration wizard | Interactive |
| `sdat audit [target]` | Executes full 6-phase static system design audit | CLI / CI/CD |
| `sdat config show` | Renders sanitized, non-secret configuration panel | Informational |
| `sdat config diagnose` | Tests terminal rendering capabilities (color, Unicode, VT) | Diagnostic |
| `sdat providers` | Lists supported AI providers and credential connection readiness | Diagnostic |
| `sdat version` | Displays version panel, build metadata, and release notes | Informational |

---

## 2. Core Audit Command: `sdat audit`

The primary execution command for running static system-design inspections.

### Synopsis
```bash
sdat audit [TARGET_PATH] \
    [--config CONFIG_PATH] \
    [-o OUTPUT_DIR | --output-dir OUTPUT_DIR] \
    [--project-type PROJECT_TYPE] \
    [--max-workers N] \
    [--no-cache] \
    [--cache-dir CACHE_DIR] \
    [--agent-timeout SECONDS] \
    [--no-ai] \
    [--model MODEL_ID] \
    [--isolate-runs] \
    [--non-interactive] \
    [--verbose]
```

### Options & Parameter Reference

| Parameter | Type | Default | Description |
|:---|:---|:---|:---|
| `TARGET_PATH` | positional, optional | Current directory (`.`) | Path to the target project repository to inspect. Auto-detects project boundary if omitted. |
| `--config` | path string | `sdat.config.yaml` | Path to explicit SDAT YAML configuration file. |
| `-o`, `--output-dir` | path string | `docs/audit` | Destination directory where reports and telemetry are generated. |
| `--project-type` | string | `auto` | Override auto-classification (e.g. `backend`, `frontend`, `ml-pipeline`, `blockchain-web3`). |
| `--max-workers` | integer | `4` | Concurrency ceiling for multi-threaded AST scanners and swarm agent workers. |
| `--no-cache` | flag | (cache enabled) | Bypass content-hashed caching; forces fresh AST scanning of all files. |
| `--cache-dir` | path string | `.sdat-cache` | Directory storing content-hashed AST scan cache files. |
| `--agent-timeout` | float | `30.0` | Per-agent timeout in seconds before an unresponsive agent is cancelled. |
| `--no-ai` | flag | (AI enabled) | Disables AI enrichment layer; guarantees 100% deterministic offline audit. |
| `--model` | string | (from config) | AI model identifier override (e.g. `qwen/qwen3-coder:free`, `gemini-1.5-pro`). |
| `--isolate-runs` | flag | false | Generates outputs in a dedicated timestamped subfolder: `<output_dir>/<run_id>/`. |
| `--non-interactive` | flag | false | Disables terminal prompts; fails fast on ambiguous inputs or missing settings. |
| `--verbose`, `-v` | flag | false | Enables verbose execution logging and real-time event streaming to stderr. |

### Exit Codes
- `0`: Success. Audit completed cleanly (findings and recommendations may be reported).
- `1`: Fatal error. Invalid target directory, filesystem permission error, or configuration failure.
- `2`: Command-line invocation error. Invalid arguments, unrecognized flags, or invalid types.

---

## 3. Onboarding & Setup: `sdat setup`

Interactive setup wizard designed for first-time repository onboarding.

### Synopsis
```bash
sdat setup [--target TARGET_PATH] [--config CONFIG_PATH]
```

### Operational Steps
1. Analyzes target directory structure and detects primary languages and frameworks.
2. Prompts user for preferred AI reasoning provider (OpenRouter, Ollama, Gemini, Anthropic, OpenAI, or None).
3. Safely validates API connectivity without echoing secrets to the terminal.
4. Generates a local configuration file with tuned defaults matching the project profile.

---

## 4. Configuration Inspection: `sdat config`

### `sdat config show`
Displays active configuration settings with all secrets strictly masked:
```bash
sdat config show [--config CONFIG_PATH]
```

### `sdat config diagnose`
Runs self-tests on the host terminal environment:
```bash
sdat config diagnose
```
Tests terminal width, ANSI color depth (TrueColor, 256-color, 16-color), Unicode character set rendering, and VT emulation sequences.

---

## 5. AI Provider Inspection: `sdat providers`

Tests and tabulates connection readiness across all supported AI providers:
```bash
sdat providers
```

### Output Table
- **Provider:** `deterministic`, `openrouter`, `ollama`, `gemini`, `anthropic`, `openai`.
- **Status:** `✓ Ready`, `✗ Unavailable`, `⚠ Unconfigured`.
- **Model:** Resolved model identifier or default.
- **Latency:** Endpoint ping round-trip latency in milliseconds.

---

## 6. Environment Variable Overrides

All command-line flags can be controlled via standard environment variables:

| Environment Variable | Corresponding Flag / Setting | Default Value |
|:---|:---|:---|
| `SDAT_AI_PROVIDER` | `auditor.provider` | `none` |
| `SDAT_AI_MODEL` | `--model` | Provider default |
| `SDAT_MAX_WORKERS` | `--max-workers` | `4` |
| `SDAT_OUTPUT_DIR` | `--output-dir` | `docs/audit` |
| `SDAT_AGENT_TIMEOUT` | `--agent-timeout` | `30.0` |
| `OPENROUTER_API_KEY` | OpenRouter API authentication | None |
| `GEMINI_API_KEY` | Google Gemini API authentication | None |
| `ANTHROPIC_API_KEY` | Anthropic Claude API authentication | None |
| `OPENAI_API_KEY` | OpenAI API authentication | None |
