# Core Determinism & Mandatory AI Optionality Guardrail

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Guarantee that the core SDAT audit engine is 100% functional offline without AI, and enforce strict fail-open architecture for all AI enhancements. |
| **Single Responsibility** | Enforce zero mandatory AI runtime dependencies, provider-agnostic abstraction, and graceful degradation when AI is unavailable or failing. |
| **Intended Consumers** | Core developers, AI engineers, system architects, and packaging automation pipelines. |
| **Scope** | `sdat/ai/`, `sdat/cli.py`, `sdat/config.py`, swarm execution, scoring, and report renderers. |
| **Source References** | `AI_INSTRUCTIONS.md` (Rules 24, 25, 34), `AGENTS.md` (§11.1, §11.2, §11.3), `docs/architecture/ai-provider-gateway.md`. |
| **Related Documents** | [`.sdat/instructions/ai-governance.md`](../instructions/ai-governance.md), [`.sdat/instructions/configuration-spec.md`](../instructions/configuration-spec.md), [`.sdat/skills/ai-enrichment.md`](../skills/ai-enrichment.md). |

---

## 1. The Zero-AI Baseline Invariant (`AGENTS.md` §11.1)

SDAT enforces an uncompromising architectural principle: **The core audit tool must never require an AI model to function.**

```
┌─────────────────────────────────────────────────────────────────┐
│ SDAT WITHOUT AI = FULLY FUNCTIONAL DETERMINISTIC AUDITOR       │
│ AST Scanners + CEM Facts + Canonical Rules + Swarm + Reports    │
├─────────────────────────────────────────────────────────────────┤
│ SDAT WITH AI    = DETERMINISTIC AUDIT + ENRICHED EXPLAINERS    │
│ Core Audit + Plain-Language Summaries + Grounded Q&A Assistant  │
└─────────────────────────────────────────────────────────────────┘
```

1. **Complete Deterministic Core:**  
   Static AST scanners across 7 languages, the Canonical Evidence Model (CEM), KnowledgePack canonical rules, the two-tier swarm evaluator, merger conflict resolution, the Universal Scoring Engine, and Markdown audit reports operate 100% offline with zero external network calls, zero API keys, and zero LLM dependencies.
2. **Default Offline Configuration:**  
   The default configuration shipped in wheel packages and source checkout sets `auditor.provider: none`. Running `sdat audit .` works immediately out of the box with zero setup.
3. **No Hidden AI Fallbacks:**  
   Core audit logic must never silently call an external AI API to compensate for missing scanner rules or incomplete knowledge packs.

---

## 2. Fail-Open Architecture for AI Integrations (`AI_INSTRUCTIONS.md` Rule 34)

When AI enrichment is enabled (`auditor.provider != "none"`), all AI interactions must adhere to **strict fail-open semantics**:

```mermaid
flowchart TD
    A["Swarm Merger Decisions"] --> B{"AI Provider Configured?"}
    B -->|No (provider: none)| C["Deterministic Report Generator"]
    B -->|Yes| D["AI Gateway Call (sdat/ai/gateway.py)"]
    D -->|Success| E["Enriched Narrative Report"]
    D -->|Error / Timeout / 429 / Auth Fail| F["Log Warning & Fall Open"]
    F --> C
```

1. **Non-Blocking Execution:** An AI failure must **never** abort an audit run, cause the CLI to crash, or prevent report generation.
2. **Resilience to Transient Errors:** If an LLM call times out (`timeout_seconds`), exceeds token budgets, hits rate limits (HTTP 429), or receives malformed JSON, SDAT logs a warning, records the failure in audit telemetry, and automatically falls back to deterministic rule explanations.
3. **Exit Code Independence:** Audit exit codes (0 for pass, 1 for critical findings) reflect deterministic architectural findings—never LLM connection or quota statuses.

---

## 3. AI Is Not the Authority (`AI_INSTRUCTIONS.md` Rule 25)

In SDAT, deterministic code evidence is authoritative:

1. **No Overriding Deterministic Findings:** AI models assist in generating plain-language narratives, executive summaries, and remediation code cards. An AI model MUST NEVER silently modify, invent, suppress, or override factual evidence, detection status, or severity scores produced by deterministic scanners and verified rules.
2. **Grounding in CEM Facts:** LLM prompts must be strictly populated with verified `EvidenceFact`s. The model is asked to explain and summarize existing facts, never to hallucinate new facts.
3. **Audit Immutability:** The canonical `decisions.json` artifact emitted by `merger.py` is frozen before any optional AI enrichment layer touches the data.

---

## 4. Local-First & Provider-Agnostic Abstraction (`AGENTS.md` §11.2)

SDAT prevents vendor lock-in through the unified `AIGateway` (`sdat/ai/gateway.py`):

1. **Local-First Support:** SDAT natively supports local, offline models via Ollama (e.g. `qwen2.5-coder`, `deepseek-coder`, `llama3.2`, `gemma`) for air-gapped enterprise environments.
2. **Interchangeable Providers:** Cloud providers (Gemini, OpenRouter, Anthropic, OpenAI, Groq, Mistral, Cohere) are plug-and-play interchangeable. No core component may bind directly to a specific vendor SDK.
3. **Zero Token Quota Spillover:** When token budgets are exhausted or quotas hit, execution halts AI enrichment immediately and falls open to deterministic output—never drawing unapproved secondary credits.
