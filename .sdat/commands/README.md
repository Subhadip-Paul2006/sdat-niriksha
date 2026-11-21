# SDAT CLI Commands Reference — `.sdat/commands/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Canonical documentation of all SDAT CLI commands, their arguments, flags, event flow, and output contracts. This is a documentation-only specification — it does not alter any CLI execution behavior. |
| **Primary Responsibility** | Provide a single authoritative reference for every public CLI surface area, with direct traceability to `sdat/cli.py`. |
| **Intended Consumers** | Developers, CI/CD pipeline engineers, documentation generators, users. |
| **Scope** | `sdat/cli.py` (lines 1–724), `sdat/orchestrator.py::run_audit_pipeline()`. |
| **Source References** | `sdat/cli.py` docstring (lines 1–12), argparse configuration, `run_audit_pipeline()` signature. |

> [!IMPORTANT]
> This document is **read-only specification**. It documents existing behavior. No content here activates, modifies, or replaces any CLI runtime functionality.

---

## 1. Command Overview

SDAT exposes a single binary entry point (`sdat`) with four subcommands:

| Command | Description |
|:---|:---|
| `sdat` (no args) | Interactive onboarding wizard (TTY) or help display |
| `sdat setup` | Interactive first-run configuration wizard |
| `sdat audit <target>` | Run a full system-design audit on a codebase |
| `sdat config show` | Display sanitized, non-secret configuration settings |
| `sdat providers` | List supported AI providers and their current readiness |

---

## 2. `sdat audit <target>`

The primary command. Runs a complete 6-phase audit pipeline on the specified project.

### Synopsis

```
sdat audit <TARGET_PATH>
           [--output-dir OUTPUT_DIR]
           [--project-type {auto,backend,frontend,ml-pipeline,ml-serving,nlp,blockchain,blockchain-web3,devops,game,cli,library,unknown}]
           [--max-workers N]
           [--no-cache]
           [--cache-dir CACHE_DIR]
           [--agent-timeout SECONDS]
           [--no-ai]
           [--model MODEL_ID]
           [--isolate-runs]
           [--verbose]
```

### Arguments

| Argument | Type | Default | Description |
|:---|:---|:---|:---|
| `TARGET_PATH` | positional, required | — | Absolute or relative path to the project root to audit. |
| `--output-dir` | string | `docs/audit` | Directory where report files are written. |
| `--project-type` | string | `auto` | Force a specific workload classification instead of auto-detection. |
| `--max-workers` | int | `4` | Maximum concurrent threads for scanners and swarm agents. |
| `--no-cache` | flag | (cache enabled) | Disable content-hashed caching; force re-scan of all files. |
| `--cache-dir` | string | `<output_dir>/.sdat_cache` | Custom directory for persistent scan cache. |
| `--agent-timeout` | float | `30.0` | Per-agent execution timeout in seconds before cancellation. |
| `--no-ai` | flag | (AI enabled) | Disable AI enrichment; run deterministic-only audit. |
| `--model` | string | (from config) | AI model identifier override (e.g., `qwen/qwen3-coder:free`). |
| `--isolate-runs` | flag | (disabled) | Write reports to `output_dir/<run_id>/` subdirectory per run. |
| `--verbose` | flag | (disabled) | Enable verbose event logging to stdout. |

### Execution Phases

The `sdat audit` command executes `run_audit_pipeline()` which triggers 6 sequential phases. The `event_callback` streams real-time progress events to the console:

| Phase | Orchestrator Code | Events Emitted |
|:---:|:---|:---|
| 1 | Target validation & file discovery | `TargetValidatedEvent`, `DiscoveryProgressEvent`, `ScannerStartEvent` |
| 2 | Multi-language AST scanning | `ScannerStartEvent`, `ScannerCompleteEvent` |
| 3 | Evidence aggregation & correlation | `EvidenceAggregationEvent` |
| 4 | Swarm agent dispatch & merging | `SwarmDispatchEvent`, `AgentStartEvent`, `AgentCompleteEvent`, `AgentFailureEvent`, `AgentRetryEvent` |
| 5 | AI enrichment (optional) | `AIEnrichmentStartEvent`, `AIEnrichmentCompleteEvent` |
| 6 | Report & telemetry rendering | `ReportRenderEvent`, `AuditCompleteEvent` |

### Output Files

| File | Description |
|:---|:---|
| `01-inventory.md` | Full decision inventory with agent summary |
| `02-gaps.md` | All MISSING concepts with recommendations |
| `03-misconfigurations.md` | All MISCONFIGURED concepts with evidence |
| `04-remediation.md` | AI remediation cards (when AI enabled) |
| `telemetry.json` | Structured run metrics |

### Exit Codes

| Code | Meaning |
|:---:|:---|
| `0` | Audit completed successfully (may have warnings) |
| `1` | Fatal error (invalid target, permission denied, config error) |
| `2` | Invalid arguments |

---

## 3. `sdat setup`

Interactive first-run onboarding wizard.

### Synopsis

```
sdat setup
```

### Behavior

Launches `OnboardingWizard` (`sdat/wizard.py`) which:
1. Detects current configuration state.
2. Prompts for AI provider selection and API key configuration.
3. Validates provider connectivity (`sdat/ai/validation.py::validate_provider_connection()`).
4. Writes configuration to `~/.config/sdat/sdat.config.yaml` (or platform equivalent).

> [!NOTE]
> `sdat setup` does not modify any project files. It only writes to the user's global SDAT config directory.

---

## 4. `sdat config show`

Display current configuration (non-secret fields only).

### Synopsis

```
sdat config show
```

### Behavior

Calls `load_config()` and renders a sanitized panel via `render_config_panel()` (`sdat/ui/console.py`). Secret fields (API keys, tokens) are **always masked** — they are never echoed to stdout.

### Output Fields Shown

- `project_type` — configured default project type
- `max_workers` — concurrency limit
- `enable_cache` — cache state
- `foundation_agents` — configured foundation agent IDs
- `domain_agents` — configured domain agent IDs
- `research_enabled` — research agent enabled state
- `scanners` — enabled scanner languages

---

## 5. `sdat providers`

List supported AI providers and their current connection readiness.

### Synopsis

```
sdat providers
```

### Behavior

Iterates configured AI providers and calls `validate_provider_connection()` for each. Renders a table showing:
- Provider name
- Model identifier
- Connection status (✓ Ready / ✗ Unavailable / ⚠ Unconfigured)
- Error message if unavailable

---

## 6. `sdat` (no args)

When run interactively in a TTY, launches the onboarding wizard (`OnboardingWizard`). When run non-interactively (pipe, CI), displays help text equivalent to `sdat --help`.

---

## 7. Global Flags

| Flag | Description |
|:---|:---|
| `--version` | Print SDAT version string and exit |
| `--help` | Display help for the specified subcommand |

---

## 8. Environment Variables

SDAT respects the following environment variables (checked by `sdat/config.py::load_config()`):

| Variable | Maps To | Example |
|:---|:---|:---|
| `SDAT_AI_MODEL` | `ai_model` | `qwen/qwen3-coder:free` |
| `SDAT_MAX_WORKERS` | `max_workers` | `8` |
| `SDAT_OUTPUT_DIR` | default `output_dir` | `/tmp/audit_out` |
| `OPENROUTER_API_KEY` | OpenRouter provider key | `sk-or-...` |
| `GEMMA_API_KEY` | Gemma provider key | `...` |

> [!CAUTION]
> Never commit API keys or secrets to version control. Use environment variables or a secrets manager. The `sdat/guardrails/secret-hygiene.md` guardrail defines the full policy.

---

## 9. Related Documentation

- [`../workflows/`](../workflows/) — End-to-end audit workflow specifications.
- [`../skills/`](../skills/) — Specialist skill specifications for different project types.
- [`../context/system-architecture.md`](../context/system-architecture.md) — Six-phase pipeline architecture.
- `sdat/cli.py` — CLI runtime source.
