# SDAT AI Enhancement Layer Operational Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Comprehensive operational and developer workflow governing the AI Gateway, model configuration, bounded prompt context assembly, grounded remediation generation, and deterministic fail-open fallback policies. |
| **Scope** | `sdat/ai/gateway.py`, `sdat/ai/enrichment.py`, `sdat/cli.py::providers`, and AI configuration parameters. |
| **Intended Consumers** | AI engineers, pipeline administrators, security officers, devops teams. |
| **Source References** | `sdat/ai/gateway.py` (lines 1–250), `sdat/ai/enrichment.py` (lines 1–580), `guardrails/ai-optionality.md`, `guardrails/anti-hallucination.md`. |
| **Relationships** | Coordinates with [`audit-workflow.md`](audit-workflow.md), [`../guardrails/ai-optionality.md`](../guardrails/ai-optionality.md), and [`../skills/ai-enrichment.md`](../skills/ai-enrichment.md). |

---

## 1. Executive Summary & Non-Negotiable Invariants

The AI Enhancement Layer in SDAT (NIRĪKṢĀ) provides plain-language executive summaries and actionable remediation cards. It operates strictly as an **optional, read-only narrative layer** built on top of deterministic static analysis.

### Core Architectural Invariants:
1. **Core Independence:** SDAT is 100% operational without an AI provider or API key configured (`--no-ai`).
2. **Deterministic Evidence Authoritativeness:** AI models can explain and synthesize findings, but they **must never** invent, alter, suppress, or override factual `EvidenceFact`s, detection statuses (`implemented`, `missing`, `misconfigured`), or confidence scores produced by deterministic AST scanners and verified rules.
3. **Pluggable Provider Abstraction:** All model interactions route through `sdat/ai/gateway.py::AIGateway`. SDAT supports local open models (Ollama, local vLLM), hosted gateways (OpenRouter), and proprietary providers (Google Gemini, Anthropic Claude, OpenAI) interchangeably.
4. **Fail-Open Fallback Guarantee:** Network partitions, rate limits, malformed model JSON, or timeouts never cause the audit to abort. The pipeline catches errors, logs non-fatal warnings into `AuditResult.warnings`, and falls back to deterministic markdown output.

```mermaid
flowchart TD
    DECISIONS["Deterministic Merged Decisions (Stage 4)"] --> GATEWAY{"AI Gateway Configured & Available?"}
    GATEWAY -- No / --no-ai --> DET_MODE["Execution Mode: Deterministic Mode (AI Disabled)<br/>Render standard reports without remediation cards"]
    GATEWAY -- Yes --> PROMPT["Context Assembly: Top CRITICAL/HIGH findings + CEM Facts"]
    PROMPT --> INFER["Invoke Provider via AIGateway (timeout: 30s)"]
    INFER -- Success --> PARSE{"Valid JSON Schema Response?"}
    PARSE -- Yes --> LIVE_MODE["Execution Mode: Live Inference<br/>Render 04-remediation.md with RemediationItem cards"]
    PARSE -- No / Error --> FALLBACK["Execution Mode: Deterministic Fallback<br/>Log warning; render deterministic reports cleanly"]
    INFER -- Network / Timeout Error --> FALLBACK
```

---

## 2. Supported AI Providers & Operational Setup

### Provider Matrix

| Provider | Gateway Class | Target Models | Configuration Keys / Env Vars |
|:---|:---|:---|:---|
| **Deterministic (None)** | `NoneProvider` | None (Offline mode) | `SDATConfig.ai_provider: "none"` or `--no-ai` |
| **OpenRouter** | `OpenRouterProvider` | `qwen/qwen3-coder:free`, DeepSeek-Coder | `OPENROUTER_API_KEY`, `SDAT_AI_MODEL` |
| **Ollama (Local)** | `OllamaProvider` | `qwen2.5-coder`, `llama3.1`, `codellama` | `OLLAMA_HOST` (default: `http://localhost:11434`) |
| **Google Gemini** | `GoogleGenAIProvider` | `gemini-1.5-pro`, `gemini-1.5-flash` | `GEMINI_API_KEY` |
| **Anthropic** | `AnthropicProvider` | `claude-3-5-sonnet`, `claude-3-opus` | `ANTHROPIC_API_KEY` |
| **OpenAI Compatible** | `OpenAICompatibleProvider` | `gpt-4o`, Groq, Mistral, Local vLLM | `OPENAI_API_KEY`, `OPENAI_BASE_URL` |

### Provider Diagnostics & Validation Command

Validate provider connectivity, credentials, and model availability using the CLI:

```bash
sdat providers
```

Expected output:
```
┌─────────────────┬──────────┬──────────────┬──────────────────────────────┐
│ Provider        │ Status   │ Model Config │ Endpoint / Credential        │
├─────────────────┼──────────┼──────────────┼──────────────────────────────┤
│ deterministic   │ ACTIVE   │ None         │ Built-in (Offline)           │
│ openrouter      │ READY    │ qwen3-coder  │ OPENROUTER_API_KEY configured │
│ ollama          │ OFFLINE  │ None         │ http://localhost:11434 (Ref) │
│ gemini          │ READY    │ gemini-flash │ GEMINI_API_KEY configured    │
│ anthropic       │ DISABLED │ None         │ Missing ANTHROPIC_API_KEY    │
│ openai          │ DISABLED │ None         │ Missing OPENAI_API_KEY       │
└─────────────────┴──────────┴──────────────┴──────────────────────────────┘
```

---

## 3. Step-by-Step AI Enhancement Workflow

### Step 1: Provider Selection & Credential Resolution

1. Specify provider via `sdat.config.yaml` (`auditor.provider`) or CLI argument (`--model <id>`).
2. Resolve credentials from environment variables (`OPENROUTER_API_KEY`, `GEMINI_API_KEY`).
3. If no key is detected, SDAT automatically executes in `Deterministic Mode (AI Disabled)`.

### Step 2: Bounded Prompt Context Assembly

To prevent token context exhaustion and stay within model rate limits:
1. Filter decisions to include only actionable architectural concerns: status `missing` or `misconfigured`, prioritizing `critical` and `high` priorities.
2. Limit context to the top $N$ findings (default: 5 findings).
3. Include verbatim `EvidenceFact` citations: file paths, line ranges, and bounded code snippets ($\le 200$ characters).
4. Strictly enforce token budget: `context_budget_tokens: 4000`, `max_output_tokens: 2048`.

### Step 3: Structured Inference via AI Gateway

Invoke the provider through `AIGateway.generate_remediations()` with a strict JSON schema enforcement instruction:
- Require output to adhere to the `RemediationItem` schema.
- Enforce structured fields: `concept_id`, `finding`, `evidence`, `why_it_matters`, `architectural_impact`, `ai_reasoning`, `recommended_solution`, `implementation_steps`, `validation`, and `trade_offs`.

### Step 4: Fallback & Execution Mode Classification

The resulting `AIEnrichmentResult` records one of four authoritative execution modes:
1. `Live Inference`: Provider returned valid JSON conforming to schema.
2. `Offline Cached`: Loaded pre-computed enrichment from cache (e.g. `cached_qwen_enrichment.json`).
3. `Deterministic Fallback`: Live call failed (timeout, rate limit, parse error); deterministic report rendered without blocking.
4. `Deterministic Mode (AI Disabled)`: Invoked with `--no-ai` or provider set to `none`.

---

## 4. Remediation Card Output Structure

When AI enrichment succeeds, the renderer formats each finding into a standardized remediation card in `04-remediation.md`:

```markdown
### 1. [CRITICAL] Caching Architecture (foundation.caching)

**Concept ID:** `foundation.caching` | **Status:** `misconfigured` | **Confidence:** 0.95

#### Finding
Redis client calls `client.set()` without explicit TTL expiration, causing memory growth and stale cached state.

#### Evidence
- `src/cache/service.py:42`: `client.set('user_session:' + uid, data)`

#### Why It Matters
Caches without TTL will retain data indefinitely, leading to memory exhaustion (OOM crashes) and stale session reads after permissions change.

#### Architectural Impact
High risk of cluster OOM and inability to invalidate user sessions upon revocation.

#### Architectural Reasoning (Qwen3-Coder)
> Static inspection revealed calls to `Redis.set()` that omit the `ex` or `px` TTL parameter. In a production cluster, unexpiring keys lead to silent memory leakage and inconsistent cache state.

#### Recommended Solution
Configure mandatory default TTL on all cache insertions, and use `setex()` or explicit `ex=<seconds>`.

#### Concrete Implementation Steps
1. Update `set` call in `src/cache/service.py` to include `ex=3600`.
2. Configure Redis `maxmemory-policy` to `volatile-lru`.
3. Add cache invalidation listener on user update events.

#### Validation Criteria
Verify with Redis CLI: `TTL user_session:<id>` must return an integer $> 0$.
```

---

## 5. Security & Secret Hygiene Boundaries

1. **No Target Code Leaks:** Only minimal, bounded AST snippets ($\le 200$ chars) are transmitted to AI providers.
2. **Zero Secret Transmission:** Files identified as secrets (`.env`, private keys) are excluded during Stage 1 and are never passed to the AI Gateway.
3. **No Credential Logging:** API keys are read directly from environment variables and masked in all log outputs and config diagnostics (`sdat config show`).
4. **Air-Gapped Compliance:** For air-gapped or high-security enterprise environments, setting `--no-ai` or using a local `Ollama` endpoint ensures zero external network egress.
