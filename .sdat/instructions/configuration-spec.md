# SDAT Runtime Configuration Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish the canonical specification for SDAT runtime configuration schemas, resolution precedence, environment variable overrides, and validator contracts. |
| **Single Responsibility** | Define the complete configuration contract and validation rules governing how SDAT configures scanners, swarm agents, AI gateways, and report renderers. |
| **Intended Consumers** | Core developers, CLI engineers, autonomous agents configuring audit runs, and operations teams managing CI/CD pipelines. |
| **Scope** | `sdat/config.py`, `config/sdat.config.yaml`, CLI flags, environment variables (`SDAT_*`), and bundled package configuration resources. |
| **Source References** | `docs/configuration.md`, `sdat/config.py`, `config/sdat.config.yaml`, `sdat/resources/resolver.py`. |
| **Related Documents** | [`.sdat/guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md), [`.sdat/guardrails/secret-hygiene.md`](../guardrails/secret-hygiene.md), [`.sdat/instructions/ai-governance.md`](ai-governance.md). |

---

## 1. Architectural Philosophy & Resolution Precedence

SDAT operates on an uncompromising isolation principle: **The target codebase being audited is untrusted host data.** SDAT never inspects or loads its own configuration from the target repository directory. This prevents malicious target repositories from injecting configuration, hijacking agent evaluation, or subverting security limits.

### Configuration Resolution Hierarchy

Runtime settings resolve deterministically across four tiers via `sdat.resources.resolver.get_config_path` and `sdat.config.load_config`:

```
┌────────────────────────────────────────────────────────┐
│ 1. Explicit CLI Flags (e.g. --config <path>)          │ (Highest Precedence)
├────────────────────────────────────────────────────────┤
│ 2. Environment Variables (SDAT_*, NO_COLOR, etc.)     │
├────────────────────────────────────────────────────────┤
│ 3. Configuration File (sdat.config.yaml)               │
│    a. Local checkout: config/sdat.config.yaml          │
│    b. Package resource: sdat/resources/config/         │
├────────────────────────────────────────────────────────┤
│ 4. Built-in Dataclass Defaults (SDATConfig)           │ (Lowest Precedence)
└────────────────────────────────────────────────────────┘
```

1. **CLI Flags (`--config <path>`):** Explicitly passed on the command line. If the specified file does not exist, SDAT immediately aborts with an error rather than silently falling back.
2. **Environment Variables:** Values in `os.environ` override file-level settings (e.g., `SDAT_AI_PROVIDER` overrides `auditor.provider`).
3. **Configuration File:** Resolved from repository checkout `config/sdat.config.yaml` or bundled package resources when installed via wheel/pip.
4. **Built-in Defaults:** Encapsulated within the immutable `SDATConfig` dataclass in `sdat/config.py`.

---

## 2. Configuration Schema (`sdat.config.yaml`)

The canonical YAML configuration comprises seven top-level sections:

```yaml
# ==============================================================================
# SDAT Runtime Configuration Schema
# ==============================================================================

# Target project workload classification (auto | backend | frontend | fullstack | distributed | cli | library)
project_type: auto

# ------------------------------------------------------------------------------
# 1. Source Code Scanners
# ------------------------------------------------------------------------------
scanners:
  # Enabled static analysis AST scanners across 7 supported languages
  enabled:
    - python
    - typescript
    - go
    - rust
    - c_cpp
    - php
    - java

  # Guardrails against scanning massive monorepos or generated files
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
# 2. Auditor Execution & AI Enrichment Layer
# ------------------------------------------------------------------------------
auditor:
  # AI Provider: "none" for offline deterministic mode (zero external network calls)
  # Supported: none, openrouter, openai, anthropic, gemini, gemma, google_genai, groq, mistral, cohere, ollama
  provider: none

  # Model selection (null = provider default)
  model: null

  # Execution timeouts and token limits
  timeout_seconds: 30.0
  context_budget_tokens: 4000
  max_output_tokens: 2048

  # Failure handling and retries
  retry_on_malformed: true
  max_retries: 1

# ------------------------------------------------------------------------------
# 3. Swarm Agents
# ------------------------------------------------------------------------------
agents:
  # Max concurrent agent evaluators running in parallel
  max_concurrent_agents: 4
  timeout_seconds: 30.0

  foundation:
    enabled:
      - F-01  # Caching
      - F-02  # Retries
      - F-03  # Circuit Breaker
      - F-04  # Rate Limiting
      - F-09  # Structured Logging
      - F-10  # Secrets & Config
      - F-11  # Authentication

  domain:
    enabled:
      - D-01  # API Design
      - D-21  # DevOps & CI/CD

# ------------------------------------------------------------------------------
# 4. Peer Research & Literature Mining (Optional)
# ------------------------------------------------------------------------------
research:
  enabled: false
  max_peers: 3
  relevance_threshold: 0.70

# ------------------------------------------------------------------------------
# 5. Report Renderer
# ------------------------------------------------------------------------------
renderer:
  output_dir: docs/audit
  group_by: category  # category | priority

# ------------------------------------------------------------------------------
# 6. Global Exclusion Paths
# ------------------------------------------------------------------------------
paths:
  exclude:
    - tests/fixtures
    - tmp

# ------------------------------------------------------------------------------
# 7. Agent Map Specification
# ------------------------------------------------------------------------------
agent_map: null  # Optional relative path string to agent_map.yaml
```

---

## 3. Section-by-Section Validation Rules

### 3.1 `project_type`
- **Type:** String (non-empty).
- **Default:** `"auto"`.
- **Allowed Values:** `"auto"`, `"backend"`, `"frontend"`, `"fullstack"`, `"distributed"`, `"cli"`, `"library"`.
- **Validation Rule:** Must be normalized to lowercase. When set to `"auto"`, SDAT's `WorkloadClassifier` automatically detects the architecture from AST signals and framework markers.

### 3.2 `scanners`
- **`scanners.enabled`:** List of strings. Valid options include `"python"`, `"typescript"`, `"go"`, `"rust"`, `"c_cpp"`, `"php"`, `"java"`. Empty list is invalid.
- **`scanners.max_files_per_scan`:** Positive integer. Caps total files scanned to prevent OOM on unexcluded vendor trees. Default: `50_000`.
- **`scanners.file_size_limit_mb`:** Positive integer. Files exceeding this size are skipped with a warning. Default: `5`.
- **`scanners.exclude_paths`:** List of non-empty strings representing relative directory paths or glob patterns.

### 3.3 `auditor`
- **`auditor.provider`:** String. Must be one of `none`, `openrouter`, `openai`, `anthropic`, `gemini`, `gemma`, `google_genai`, `groq`, `mistral`, `cohere`, `ollama`. Case-insensitive. Default: `"none"`.
- **`auditor.model`:** Optional string or null.
- **`auditor.timeout_seconds`:** Positive float. Subprocess/network timeout per LLM request. Default: `30.0`.
- **`auditor.context_budget_tokens`:** Positive integer. Maximum prompt tokens allocated per agent finding explainer. Default: `4000`.
- **`auditor.max_output_tokens`:** Positive integer. Max completion tokens generated. Default: `2048`.
- **`auditor.max_retries`:** Non-negative integer. Max attempts when JSON response parsing fails. Default: `1`.

### 3.4 `agents`
- **`agents.max_concurrent_agents`:** Positive integer (`1`–`16`). Controls the worker pool size in the Swarm executor. Default: `4`.
- **`agents.timeout_seconds`:** Positive float. Per-agent evaluation budget before timeout fallback. Default: `30.0`.
- **`agents.foundation.enabled` / `agents.domain.enabled`:** Lists of canonical agent IDs (`F-01`..`F-20`, `D-01`..`D-24`). All declared IDs must exist in the active `agent_map`. Unknown IDs raise an immediate `ValueError`.

---

## 4. Environment Variable Overrides

All critical settings can be controlled via environment variables without editing YAML files:

| Environment Variable | Target Configuration Key | Purpose & Description |
| :--- | :--- | :--- |
| `SDAT_CONFIG` | CLI `--config` | Path to explicit configuration YAML file. |
| `SDAT_AI_PROVIDER` | `auditor.provider` | Overrides the active AI provider (e.g. `ollama`, `openrouter`). |
| `SDAT_AI_MODEL` | `auditor.model` | Overrides the LLM model identifier. |
| `SDAT_AI_API_KEY` | Credential | Unified API key across hosted providers. |
| `OPENAI_API_KEY` | Credential | OpenAI-specific API key. |
| `ANTHROPIC_API_KEY` | Credential | Anthropic-specific API key. |
| `GEMINI_API_KEY` | Credential | Google Gemini API key. |
| `OPENROUTER_API_KEY` | Credential | OpenRouter API key. |
| `GROQ_API_KEY` | Credential | Groq API key. |
| `OLLAMA_HOST` | Network endpoint | Base URL for local Ollama daemon (default: `http://localhost:11434`). |
| `SDAT_OFFLINE` | System override | If set to `1` or `true`, forces `auditor.provider: none` regardless of other configs. |
| `NO_COLOR` | UI styling | When present, disables ANSI terminal colors and Rich markup. |
| `FORCE_COLOR` | UI styling | Forces ANSI color emission in non-interactive pipes. |

---

## 5. Dataclass Contract (`sdat/config.py:SDATConfig`)

The parsed configuration is loaded into an immutable frozen dataclass:

```python
@dataclass(frozen=True)
class SDATConfig:
    source_path: Path
    scanners: tuple[str, ...] = ("python", "typescript", "go", "rust", "c_cpp", "php", "java")
    max_files_per_scan: int = 50_000
    file_size_limit_mb: int = 5
    exclude_paths: tuple[str, ...] = ()
    timeout_seconds: float = 30.0
    agent_timeout_seconds: float = 30.0
    max_workers: int = 4
    context_budget_tokens: int = 4_000
    max_output_tokens: int = 2_048
    ai_provider: str = "none"
    ai_model: str | None = None
    max_ai_retries: int = 1
    project_type: str = "auto"
    foundation_agents: tuple[str, ...] = ("F-01",)
    domain_agents: tuple[str, ...] = ("D-01", "D-21")
    research_enabled: bool = False
    agent_map: dict[str, Any] = field(default_factory=dict)
```

### Conversion to AIConfig
When AI enrichment is active, `SDATConfig.to_ai_config()` resolves environmental credentials and token limits into an `AIConfig` instance (`sdat/ai/config.py`), ensuring that zero secret keys are ever serialized into `SDATConfig` or configuration files.
