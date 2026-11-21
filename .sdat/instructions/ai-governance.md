# SDAT AI Layer Governance & Provider Abstraction

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Purpose** | Govern the design, integration, abstraction, and execution of AI capabilities within the SDAT architecture. |
| **Primary Responsibility** | Enforce mandatory core offline independence, provider-agnostic gateway abstraction, fail-open semantics, and strict prompt grounding. |
| **Intended Consumers** | AI engineers, core developers, and agents working on LLM adapters, chatbot tools, or narrative report generation. |
| **Scope** | `sdat/ai/`, prompt templates, chatbot interfaces, and narrative report enrichment. |
| **Source References** | `AI_INSTRUCTIONS.md` Rule 34, `AGENTS.md` §11, `docs/architecture/ai-provider-gateway.md`. |
| **Relationships** | Enforced by [`.sdat/guardrails/ai-optionality.md`](../guardrails/ai-optionality.md) and [`.sdat/guardrails/secret-hygiene.md`](../guardrails/secret-hygiene.md); interacts with [`.sdat/skills/ai-enrichment.md`](../skills/ai-enrichment.md). |

---

## 1. Mandatory AI Optionality (The Zero-AI Baseline)

SDAT enforces an uncompromising architectural principle: **The core audit tool must never require an AI model to function.**

```
┌─────────────────────────────────────────────────────────────┐
│ SDAT WITHOUT AI = FULLY FUNCTIONAL DETERMINISTIC AUDITOR    │
│ Scanners + AST Facts + Rule Engine + Swarm + Archify Reports │
├─────────────────────────────────────────────────────────────┤
│ SDAT WITH AI    = DETERMINISTIC AUDIT + ENRICHED EXPLAINERS │
│ Core Audit + Plain-Language Summaries + Grounded Chatbot     │
└─────────────────────────────────────────────────────────────┘
```

1. **Deterministic Core:** Static AST scanners, Common Evidence Model (CEM), KnowledgePack rules, two-tier swarm evaluation, merger conflict resolution, and Archify Markdown reports operate 100% offline with zero network calls and zero LLM dependencies.
2. **Optional Enhancement:** AI provides plain-language explanations, executive summaries, conversational assistance, and multimodal diagram insights.
3. **Fail-Open Semantics:** If an AI provider fails, times out, throws a rate-limit exception, or is unconfigured (`auditor.provider: none`), SDAT logs a warning and proceeds with deterministic reporting. It must **never** abort an audit due to an AI failure.

---

## 2. AI Gateway Architecture (`sdat/ai/gateway.py`)

All AI operations in SDAT must route through the **AI Gateway abstraction**. Direct coupling between core audit logic and specific vendor SDKs (e.g. `google.generativeai`, `openai`, `anthropic`) is strictly prohibited.

```mermaid
flowchart TD
    subgraph AUDIT["SDAT Core Engine"]
        MERGER["Swarm Merger Decisions"]
    end

    subgraph GATEWAY["AI Gateway Abstraction (sdat/ai/gateway.py)"]
        ROUTER["Provider Router & Capability Registry"]
        GROUND["Grounding & Schema Validator"]
        CACHE["Offline Prompt Cache"]
    end

    subgraph PROVIDERS["Pluggable Provider Classes"]
        direction TB
        P_LOCAL["1. Local / Open-Source Models<br/>(Ollama, llama.cpp, Local OpenAI-compatible)<br/>Models: Qwen Coder, DeepSeek, Gemma, Phi"]
        P_HOSTED["2. Hosted / Free-Access Providers<br/>(Groq, NVIDIA NIM Free Tier, Community APIs)"]
        P_BYOK["3. Bring-Your-Own-Key (BYOK) Paid APIs<br/>(Google Gemini, OpenAI, Anthropic, Kimi)"]
    end

    MERGER --> ROUTER
    ROUTER --> GROUND
    GROUND --> P_LOCAL & P_HOSTED & P_BYOK
    P_LOCAL & P_HOSTED & P_BYOK -.-> CACHE
```

### 2.1 Supported Provider Classes
1. **Local / Open-Source Models:** Run locally without outbound telemetry (e.g. Ollama, llama.cpp). Supports models including Qwen Coder, DeepSeek, Devstral, Gemma, Phi, and GLM. Local models are the preferred primary AI backend.
2. **Hosted / Free-Access Endpoints:** Cloud-hosted developer-tier APIs offering community access (e.g. Groq, NVIDIA NIM).
3. **Bring-Your-Own-Key (BYOK) APIs:** Cloud provider endpoints using user-supplied API keys (e.g. Google Gemini, OpenAI, Anthropic).

### 2.2 Model Family vs. Runtime Decoupling
Model families (e.g. Gemma, Qwen Coder) are strictly distinct from runtimes (e.g. Ollama, vLLM, OpenAI-compatible local servers). Code must not assume a model family implies a specific proprietary cloud API.

---

## 3. Dynamic Capability Gating

Different AI models possess varying operational capabilities. The AI Gateway inspects and exposes model capabilities dynamically:

| Capability Flag | Description | Required By | Graceful Fallback if Unsupported |
| :--- | :--- | :--- | :--- |
| `text_generation` | Basic textual completions | Narrative report summaries | Fall back to static Jinja2 template text |
| `structured_output` | JSON schema enforcement | Structured remediation cards | Fall back to regex/heuristic JSON parsing |
| `tool_calling` | Function invocation by model | Conversational assistant tools | Disable tool-calling; use direct query context |
| `vision` | Multimodal image understanding | Architecture diagram parsing | Inform user vision is unsupported; skip diagram analysis |
| `streaming` | Token-by-token stream output | Interactive CLI chatbot | Buffer response and print complete output |
| `long_context` | Context windows > 32k tokens | Massive multi-file audit reviews | Chunk findings into smaller context batches |

Features requiring specific capabilities MUST dynamically disable themselves when unsupported, providing clear user feedback while keeping core auditing intact.

---

## 4. Grounding & Report Enhancement Invariants

1. **Archify Foundation:** Archify remains the authoritative report-generation and visualization foundation. AI enhances Archify reports; it does NOT replace Archify or become the factual source of truth.
2. **Factual Immutability:** AI may produce executive summaries, "why this matters" sidebars, and simplified analogies, but MUST NEVER alter factual findings, detection states (`implemented`, `missing`, `misconfigured`), file paths, or line numbers.
3. **Clear Attribution:** AI-generated commentary in Markdown reports must be clearly labeled and visually distinguished from deterministic evidence (e.g. using `> [!NOTE] AI Architectural Insight:` callouts).

---

## 5. Conversational Assistant (Chatbot) Discipline

When operating an SDAT interactive assistant:
1. **SDAT-Aware Questions** (e.g. *"Why is concept F-04 flagged as misconfigured?"*):
   - Responses MUST be strictly grounded in parsed audit findings and `EvidenceFact` records.
   - Hallucinating non-existent misconfigurations or code issues is an immediate critical failure.
2. **General Conceptual Questions** (e.g. *"What is a circuit breaker and how does half-open state work?"*):
   - Answered using canonical system design definitions grounded in the SDAT Knowledge Base (`concepts/`).

---

## 6. Focused AI Tools (Separation of Concerns)

Avoid monolithic AI agents. Factor AI capabilities into discrete, single-responsibility components:
- `ReportEnhancer`: Synthesizes high-level executive summaries from verified decisions.
- `FindingExplainer`: Translates technical smells into clear developer explanations.
- `ReportSimplifier`: Provides non-technical summaries for management stakeholders.
- `ArchitectureExplainer`: Explains component relationships based on Archify graph outputs.
- `RiskSummaryGenerator`: Calculates business risk context from severity scores.
- `SDATChatAssistant`: Grounded conversational interface for exploring audit findings.

---

## 7. Prompt Neutrality & Credential Hygiene

- **Prompt Portability:** System prompts must remain neutral and avoid vendor-specific idiosyncrasies, ensuring equal performance across local, open-source, and proprietary models.
- **Credential Protection:** Never hardcode API keys or write them to logs, fixtures, or reports. All credentials must resolve via environment variables (e.g. `GEMINI_API_KEY`, `OPENAI_API_KEY`) or local secrets managers.
