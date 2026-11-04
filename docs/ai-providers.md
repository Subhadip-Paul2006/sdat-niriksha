# AI Providers & Gateway Reference

This guide details the multi-provider **AI Gateway** layer in **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. Core Principles & Philosophy

SDAT implements a strict separation between deterministic code analysis and AI reasoning:

1. **SDAT Core Independence:**
   - The core audit engine (AST scanners, Common Evidence Model, 124 canonical concepts, rules engine, and report renderer) is **100% offline and deterministic**.
   - SDAT requires **no AI model** to run. By default (`auditor.provider: none`), zero external network requests are made.
2. **AI as an Enhancement Layer:**
   - AI models assist **only** in generating natural language executive summaries, architectural explanations, and copy-pasteable remediation cards.
   - AI **never** modifies, invents, suppresses, or overrides factual AST evidence or detection statuses produced by deterministic scanners.
3. **Fail-Open Resilience:**
   - If an AI provider times out, hits a rate limit, or returns a malformed response, SDAT catches the error, records the event in `telemetry.json`, and falls back to deterministic template-generated remediation cards. The audit **never fails** due to an AI error.
4. **Zero Evidence Leakage:**
   - Target source code is **never uploaded** in bulk. Only isolated, redacted evidence snippets (max 8 lines per finding) and structured concept metadata within a strict token budget (`context_budget_tokens: 4000`) are passed to the gateway.
   - Secret files (`.env`, `.pem`, `id_rsa`, `.key`) are filtered before scanning and are **never** visible to any provider.

---

## 2. Supported AI Providers & Configuration

All AI credentials resolve exclusively through environment variables. No secrets are stored in configuration files or version control.

### Summary Matrix

| Provider ID | Provider Class | Default Model | Authentication Env Var | Network Target | Offline Safe? |
|:------------|:---------------|:--------------|:-----------------------|:---------------|:-------------:|
| `none` (Default) | `NoneProvider` | None | None | None | **Yes** (100% Offline) |
| `ollama` | `OllamaProvider` | `qwen2.5-coder` | None | `http://localhost:11434` | **Yes** (Local Network) |
| `openrouter` | `OpenRouterProvider` | `qwen/qwen3-coder:free` | `OPENROUTER_API_KEY` | `https://openrouter.ai/api/v1` | No (Cloud API) |
| `gemini` / `google_genai` | `GoogleGenAIProvider` | `gemini-2.5-flash` | `GEMINI_API_KEY` | Google AI API | No (Cloud API) |
| `openai` | `OpenAICompatibleProvider`| `gpt-4o-mini` | `OPENAI_API_KEY` | `https://api.openai.com/v1` | No (Cloud API) |
| `anthropic` | `AnthropicProvider` | `claude-3-5-sonnet-latest`| `ANTHROPIC_API_KEY` | `https://api.anthropic.com/v1` | No (Cloud API) |
| `groq` | `OpenAICompatibleProvider`| `llama-3.1-8b-instant` | `GROQ_API_KEY` | `https://api.groq.com/openai/v1` | No (Cloud API) |
| `mistral` | `OpenAICompatibleProvider`| `mistral-small-latest` | `MISTRAL_API_KEY` | `https://api.mistral.ai/v1` | No (Cloud API) |

---

## 3. Local Model Setup (Ollama / Fully Offline)

For enterprise environments with air-gapped security policies or strict data residency requirements:

1. **Install and run Ollama:**
   ```bash
   ollama pull qwen2.5-coder
   ollama serve
   ```
2. **Configure SDAT:**
   In `sdat.config.yaml`:
   ```yaml
   auditor:
     provider: ollama
     model: qwen2.5-coder
   ```
   Or via environment variables:
   ```bash
   export SDAT_AI_PROVIDER=ollama
   export SDAT_AI_MODEL=qwen2.5-coder
   sdat audit /path/to/project
   ```

---

## 4. Cloud API Provider Setup

### OpenRouter (Recommended for Free Tier Qwen 3 Coder)
```bash
export SDAT_AI_PROVIDER=openrouter
export OPENROUTER_API_KEY="YOUR_API_KEY"
export SDAT_AI_MODEL="qwen/qwen3-coder:free"
sdat audit .
```

### Google Gemini / Gemma 4
```bash
export SDAT_AI_PROVIDER=gemini
export GEMINI_API_KEY="YOUR_API_KEY"
export SDAT_AI_MODEL="gemini-2.5-flash"
sdat audit .
```

### Anthropic Claude
```bash
export SDAT_AI_PROVIDER=anthropic
export ANTHROPIC_API_KEY="YOUR_API_KEY"
export SDAT_AI_MODEL="claude-3-5-sonnet-latest"
sdat audit .
```

---

## 5. Local vs External Provider Flow

The Mermaid flowchart below illustrates the request routing, privacy boundaries, token bounding, and fail-open recovery implemented by `sdat.ai.gateway.AIGateway`.

```mermaid
flowchart TD
    FINDINGS([Deterministic Audit Findings\nDecisions + EvidenceFacts]) --> GATEWAY[sdat.ai.gateway.AIGateway]
    
    GATEWAY --> PROV_CHK{Selected Provider?}
    
    PROV_CHK -- "none" --> NULL_PROV["NoneProvider\nZero Network Calls\nReturns Default Template Cards"]
    
    PROV_CHK -- "ollama" --> LOCAL_FLOW["OllamaProvider\nTarget: http://localhost:11434"]
    
    PROV_CHK -- "Remote Cloud API\n(OpenRouter, Google, OpenAI, Anthropic)" --> BOUND_PAYLOAD["Boundary Defense Engine\n1. Enforce Token Budget (4,000 max)\n2. Strip Paths & Secret References\n3. Truncate Snippets (8 lines max)"]
    
    BOUND_PAYLOAD --> CLOUD_NET{"External HTTPS\nRequest"}
    
    subgraph S_LOCAL["Local Offline Boundary (Air-Gapped)"]
        LOCAL_FLOW --> OLLAMA_EXEC[Local GPU / CPU Inference\nqwen2.5-coder / deepseek]
        OLLAMA_EXEC --> LOCAL_RESP[JSON Structured Response]
    end
    
    subgraph S_CLOUD["Cloud Provider Boundary"]
        CLOUD_NET --> CLOUD_EXEC[Provider API Inference\nGemini / Claude / GPT / Qwen]
        CLOUD_EXEC --> CLOUD_RESP[HTTPS API Response]
    end
    
    LOCAL_RESP & CLOUD_RESP --> VALIDATE{Validate & Parse\nJSON Schema}
    
    VALIDATE -- "Valid Remediation Object" --> ENRICHED[Enriched Markdown & Remediation Cards]
    
    VALIDATE -- "Timeout / Error / Malformed" --> FAIL_OPEN["Fail-Open Recovery\nLog Warning to telemetry.json\nDiscard Bad Output"]
    
    FAIL_OPEN --> NULL_PROV
    NULL_PROV --> RENDERER[Deterministic Report Renderer]
    ENRICHED --> RENDERER

    classDef pass fill:#16a34a,stroke:#15803d,color:#ffffff;
    classDef warn fill:#ca8a04,stroke:#a16207,color:#ffffff;
    classDef safe fill:#2563eb,stroke:#1d4ed8,color:#ffffff;

    class ENRICHED,OLLAMA_EXEC pass;
    class FAIL_OPEN,VALIDATE warn;
    class NULL_PROV,BOUND_PAYLOAD safe;
```
