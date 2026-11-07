# CLI Syntax Reference — SDAT / NIRĪKṢĀ

This document is the authoritative reference for the **SDAT (`sdat`)** and **NIRĪKṢĀ (`niriksha`)** command-line interface. Both console script names point to the same binary entry point (`sdat.cli:main`).

---

## 1. Top-Level Command Synopsis

```bash
sdat [-h] [--version] {audit,setup,config,providers,version} ...
```

### Global Options
| Flag | Description |
|---|---|
| `-h`, `--help` | Display top-level usage syntax and exit. |
| `--version` | Display SDAT version number and exit (e.g. `sdat 1.0.0`). |

### Available Subcommands
| Command | Description |
|---|---|
| `audit` | Run a full system-design audit on a codebase. |
| `setup` | Launch the interactive first-run onboarding wizard. |
| `config` | Inspect active configuration and settings. |
| `providers` | List supported AI providers and check runtime credentials. |
| `version` | Display SDAT version and system release status. |

---

## 2. `sdat audit` — Run System Design Audit

The primary command for scanning codebases and generating architectural health reports.

### Synopsis
```bash
sdat audit [target] [OPTIONS]
```

### Positional Arguments
| Argument | Description | Default |
|---|---|---|
| `target` | Path to target repository directory. | Auto-detected host project root or `.` |

### Audit Options
| Option | Type | Description | Default |
|---|---|---|---|
| `--config <path>` | Path | Explicit path to `sdat.config.yaml`. | Auto-discovered or bundled default |
| `--output-dir <dir>` | Path | Directory where markdown reports are written. | `.sdat/reports` (or `<target>/reports`) |
| `--no-ai` | Flag | Disable AI enhancement layer and run purely deterministic offline audit. | `false` |
| `--model <id>` | String | AI model override (e.g. `qwen/qwen3-coder:free`, `gpt-4o-mini`, `gemma-2-9b-it`). | Configured model |
| `--project-type <type>` | String | Explicit workload classification (e.g. `backend`, `frontend`, `ml`, `nlp`, `web3`). | Auto-classified |
| `--isolate-runs` | Flag | Store reports in a dedicated timestamped subdirectory (`<output_dir>/<run_id>`). | `false` |
| `--non-interactive` | Flag | Fail fast on ambiguous target paths or missing settings without prompting. | `false` |

### Examples

#### Offline Deterministic Audit (Local Developer)
```bash
# Unix (Bash / Zsh):
sdat audit /path/to/project --no-ai --project-type backend

# Windows (PowerShell):
sdat audit D:\Projects\MyService --no-ai --output-dir .\docs\audit
```

#### Headless CI Pipeline Execution
```bash
sdat audit . --no-ai --non-interactive --output-dir reports/audit
```

#### AI-Enhanced Audit with Local Ollama
```bash
sdat audit . --model ollama/qwen2.5-coder:7b
```

---

## 3. `sdat setup` — Interactive First-Run Wizard

Launches an interactive Rich-powered terminal wizard for configuring project root, workload types, scanner exclusions, and optional AI providers.

```bash
sdat setup
```

The wizard prompts for:
1. Target repository directory verification.
2. Primary workload classification (Backend, Frontend, ML/AI, Full-Stack, Web3).
3. Active language scanners to enable.
4. Optional AI provider selection (Offline Deterministic, Ollama, OpenRouter, Google, OpenAI).
5. Writes verified configuration to `sdat.config.yaml`.

---

## 4. `sdat config` — Configuration Inspection

Inspects active configuration, scanner lists, agent settings, and secret exclusions.

### Synopsis
```bash
sdat config show
```

### Output
Displays a sanitized table of all active settings, excluding any sensitive tokens or secrets:
- Workload classification
- Worker concurrency limit (`max_workers`)
- Agent timeout limit (`agent_timeout_seconds`)
- Enabled scanners (Python, Go, TypeScript, Rust, Java, PHP, C/C++)
- Dispatched foundation and domain agents
- Active AI provider and model

---

## 5. `sdat providers` — Provider Status & Diagnostics

Displays a status table of all supported AI providers and verifies environment variable presence.

### Synopsis
```bash
sdat providers
```

### Diagnostic Output Example
| Provider ID | Credential Variable | Description | Runtime Status |
|---|---|---|---|
| `deterministic` | None (Built-in) | Offline AST scanners and 46 rules | ✓ Ready (Offline) |
| `ollama` | None (Local HTTP) | Local Ollama runtime | ✓ Running / Not Found |
| `openrouter` | `OPENROUTER_API_KEY` | OpenRouter (Qwen3-Coder, DeepSeek) | Key Set / Missing |
| `gemini` | `GEMINI_API_KEY` | Google Gemini / Gemma | Key Set / Missing |
| `anthropic` | `ANTHROPIC_API_KEY` | Anthropic Claude | Key Set / Missing |
| `openai` | `OPENAI_API_KEY` | OpenAI / Compatible | Key Set / Missing |

---

## 6. `sdat version` — Version & Release Status

Displays the running SDAT package version, Sanskrit codename (NIRĪKṢĀ), and release channel status.

```bash
sdat version
# or
niriksha version
```

---

## 7. Exit Codes

SDAT emits standard POSIX exit codes suitable for CI/CD scripting:

| Exit Code | Meaning |
|:---:|---|
| `0` | **Success:** Audit completed cleanly. |
| `1` | **Audit Finding Alert / Fatal Error:** Critical architectural misconfigurations detected or runtime failure encountered. |
| `2` | **CLI Usage Error:** Invalid argument, unrecognized flag, or malformed syntax. |
