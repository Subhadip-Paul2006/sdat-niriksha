# Configuration Reference

This guide details the runtime configuration system for **SDAT (System Design Audit Tool / NIRĪKṢĀ)**, including configuration file schemas, loading precedence, environment variable overrides, and provider-specific AI settings.

---

## 1. Configuration Resolution & Loading Precedence

SDAT resolves its configuration deterministically using a three-tier hierarchy via `sdat.resources.resolver.get_config_path`:

```
┌────────────────────────────────────────────────────────┐
│ 1. Explicit CLI flag: `--config <path>`                │ (Highest precedence; fails if missing)
├────────────────────────────────────────────────────────┤
│ 2. Repository Checkout: `config/sdat.config.yaml`     │ (Active when running from source checkout)
├────────────────────────────────────────────────────────┤
│ 3. Bundled Package Resource: `sdat/resources/config/`  │ (Default fallback when installed via wheel/pip)
└────────────────────────────────────────────────────────┘
```

> [!IMPORTANT]
> SDAT **never** searches the target codebase being audited for its own configuration. This prevents accidental cross-contamination or malicious configuration injection from untrusted repositories.

---

## 2. Configuration Schema (`sdat.config.yaml`)

Below is the annotated schema of `sdat.config.yaml`:

```yaml
# ==============================================================================
# SDAT Configuration File — sdat.config.yaml
# ==============================================================================

# Target project workload classification
# Options: backend, frontend, fullstack, distributed, cli, library
project_type: backend

# ------------------------------------------------------------------------------
# Source Scanners Configuration
# ------------------------------------------------------------------------------
scanners:
  # Enabled static analysis AST scanners
  # Supported: [python, typescript, go, rust, c_cpp, php, java]
  enabled:
    - python
    - typescript
    - go
    - rust
    - c_cpp
    - php
    - java

  # Guardrails against scanning massive monorepos or generated directories
  max_files_per_scan: 50000
  file_size_limit_mb: 5

  # Paths to exclude relative to the target root
  exclude_paths:
    - node_modules
    - .git
    - dist
    - build
    - __pycache__
    - vendor
    - .next
    - .sdat-cache
    - .venv
    - venv

# ------------------------------------------------------------------------------
# Auditor Execution & AI Enrichment
# ------------------------------------------------------------------------------
auditor:
  # AI Provider: "none" for offline deterministic mode (zero external network calls)
  # Supported: none, openrouter, openai, anthropic, gemini, gemma, google_genai, groq, mistral, cohere, ollama
  provider: none

  # Model selection (optional; defaults to provider-specific default if null)
  model: null

  # Execution timeouts and token limits
  timeout_seconds: 30
  context_budget_tokens: 4000
  max_output_tokens: 2048

  # Failure handling
  retry_on_malformed: true
  max_retries: 1

# ------------------------------------------------------------------------------
# Report Renderer
# ------------------------------------------------------------------------------
renderer:
  # Output directory relative to target or working directory
  output_dir: docs/audit

  # Decision grouping in markdown tables: "category" or "priority"
  group_by: category

  # Maximum source code lines displayed in evidence snippets
  snippet_max_lines: 8

# ------------------------------------------------------------------------------
# Swarm Agent Orchestration
# ------------------------------------------------------------------------------
agents:
  # Maximum concurrent worker threads for agent execution
  max_concurrent_agents: 4

  # Individual agent execution timeout (in seconds)
  timeout_seconds: 30

  # Tier 1: Foundation Agents (General distributed systems patterns)
  foundation:
    enabled:
      - F-01  # Caching
      - F-02  # Retries & Backoff
      - F-03  # Circuit Breakers
      - F-04  # Rate Limiting
      - F-05  # Load Balancing
      - F-06  # Health Checks
      - F-07  # Observability & Metrics
      - F-08  # Distributed Tracing
      - F-09  # Structured Logging
      - F-10  # Secrets Management
      - F-11  # Authentication & Authorization
      - F-12  # Database Indexing & Querying
      - F-13  # Connection Pooling
      - F-14  # Idempotency
      - F-15  # Asynchronous Processing & Queues
      - F-16  # Graceful Degradation
      - F-17  # Service Discovery
      - F-18  # Data Partitioning
      - F-19  # Replication & Consistency
      - F-20  # Deployment Strategies

  # Tier 2: Domain Agents (Workload-specific patterns)
  domain:
    enabled:
      - D-01  # API Design & Contracts
      - D-21  # DevOps & CI/CD Pipelines
      - D-22  # Frontend Perceived Performance
      - D-23  # Web3 & Smart Contracts

  # Fallback catch-all agent
  fallback_agent: F-99

# ------------------------------------------------------------------------------
# Autonomous Research (External Reference Context)
# ------------------------------------------------------------------------------
research:
  # Note: External literature/peer search is strictly contextual and disabled by default
  enabled: false

# ------------------------------------------------------------------------------
# Global Path Exclusions
# ------------------------------------------------------------------------------
paths:
  exclude:
    - node_modules
    - .git
    - dist
    - build
    - __pycache__
    - vendor
    - .next
    - .sdat-cache
```

---

## 3. Environment Variables

SDAT supports selective configuration through standard environment variables. Environment variables take precedence over settings defined in `sdat.config.yaml`.

### General Environment Variables

| Variable | Type | Default | Description |
|:---------|:-----|:--------|:------------|
| `SDAT_CONFIG_PATH` | Path | `None` | Path to a custom YAML configuration file. |
| `SDAT_OUTPUT_DIR` | Path | `docs/audit` | Directory where markdown and HTML audit reports are saved. |
| `SDAT_MAX_WORKERS` | Integer | `4` | Concurrency limit for scanning and swarm agent evaluation. |

### AI Provider Settings

| Variable | Type | Default | Description |
|:---------|:-----|:--------|:------------|
| `SDAT_AI_PROVIDER` | String | `none` | AI provider to activate (`none`, `openrouter`, `openai`, `anthropic`, `gemini`, `ollama`, etc.). |
| `SDAT_AI_MODEL` | String | *Provider default* | Specific model identifier (e.g., `qwen/qwen3-coder:free`, `gpt-4o-mini`). |
| `SDAT_AI_BASE_URL` | URL | *Provider default* | Custom endpoint URL (e.g., `http://localhost:11434` for Ollama). |
| `SDAT_AI_TIMEOUT_SECONDS` | Float | `30.0` | Timeout per enrichment request in seconds. |
| `SDAT_AI_MAX_TOKENS` | Integer | `2048` | Maximum output tokens per remediation response. |
| `SDAT_AI_CONTEXT_BUDGET_TOKENS` | Integer | `4000` | Token ceiling on evidence text provided to the AI. |
| `SDAT_AI_TEMPERATURE` | Float | `0.2` | Sampling temperature for structured and grounded output. |
| `SDAT_AI_MAX_RETRIES` | Integer | `1` | Max retries before treating AI enrichment as a graceful no-op. |
| `SDAT_AI_RETRY_ON_MALFORMED`| Boolean | `true` | Silently discard malformed JSON responses rather than polluting reports. |

### Provider API Keys

Provider credentials must be set in your environment or via a local `.env` file (never committed to Git):

```bash
# OpenRouter (Recommended for free tier Qwen 3 Coder)
export OPENROUTER_API_KEY="YOUR_API_KEY"

# OpenAI
export OPENAI_API_KEY="YOUR_API_KEY"

# Anthropic Claude
export ANTHROPIC_API_KEY="YOUR_API_KEY"

# Google Gemini / Gemma
export GEMINI_API_KEY="YOUR_API_KEY"
# or
export GOOGLE_API_KEY="YOUR_API_KEY"

# Groq Cloud
export GROQ_API_KEY="YOUR_API_KEY"

# Mistral AI
export MISTRAL_API_KEY="YOUR_API_KEY"

# Cohere
export COHERE_API_KEY="YOUR_API_KEY"
```

> [!NOTE]
> Local **Ollama** requires no API key. Simply ensure the Ollama daemon is running locally on port 11434 (`http://localhost:11434`).

---

## 4. Common Configuration Overrides

### Disabling Scanners for Specific Languages

If your project is purely Python and TypeScript, you can disable unnecessary scanners to reduce CPU overhead:

```yaml
scanners:
  enabled:
    - python
    - typescript
```

To run with custom scanner settings, specify your configuration file via the `--config` CLI option:
```bash
sdat audit /path/to/project --config my-sdat.config.yaml
```

### Excluding Monorepo Test Fixtures or Generated Assets

To prevent synthetic tests from corrupting audit findings:

```yaml
scanners:
  exclude_paths:
    - tests/fixtures
    - generated_proto
    - third_party
```

### Enabling Local Ollama Offline Enrichment

For completely offline AI enrichment with zero data leaving your machine:

```yaml
auditor:
  provider: ollama
  model: qwen2.5-coder
```

Or run via CLI:
```bash
export SDAT_AI_PROVIDER=ollama
export SDAT_AI_MODEL=qwen2.5-coder
sdat audit .
```
