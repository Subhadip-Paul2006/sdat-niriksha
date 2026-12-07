# AI Narrative & Remediation Enrichment Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for the SDAT AI enrichment capability, defining grounded context budgeting, prompt templating, schema-constrained generation of RemediationItem cards, and fail-open multi-provider execution handling. |
| **Scope** | `sdat/ai/gateway.py`, `sdat/ai/enrichment.py`, and `templates/remediation-card-template.md`. |
| **Intended Consumers** | AI engineers, prompt authors, security reviewers, and platform architects. |
| **Source References** | `sdat/ai/gateway.py` (lines 26–72), `sdat/ai/enrichment.py` (lines 480–572), `templates/remediation-card-template.md`. |
| **Relationships** | Follows [`concept-evaluation.md`](concept-evaluation.md); coordinates with [`archify-integration.md`](archify-integration.md); feeds into [`report-rendering.md`](report-rendering.md). |

---

## 1. Executive Summary & Enrichment Capability

The AI Enrichment skill provides grounded, natural-language architectural remediation plans for software engineering teams. Static analysis findings often lack contextual nuance; raw AST facts explain *where* an issue resides, but engineers need to understand *why it matters*, *what catastrophic failure could occur*, and *how to fix it step-by-step*.

### Grounding Guarantee
AI enrichment operates with strictly bounded, grounded context drawn exclusively from factual `EvidenceFact`s and merged `Decision`s:
- The model is provided only verified code snippets and AST observations.
- Hallucinations are mitigated by strict JSON schema enforcement and temperature controls ($T \le 0.2$).
- If model inference fails, times out, or produces unparseable output, SDAT fails open and outputs deterministic findings without interruption.

```mermaid
flowchart TD
    DEC["Merged Decisions (Stage 4)"] --> FILTER["Filter Critical / High Findings"]
    FILTER --> BUDGET["Enforce Token Budget (context: 4000 tokens)"]
    BUDGET --> PROMPT["Inject System Instructions & JSON Schema"]
    PROMPT --> GATEWAY["Invoke AIGateway Provider"]
    GATEWAY --> EXEC_MODE{"Execution Mode Resolution"}
    EXEC_MODE -- Valid JSON Response --> LIVE["Live Inference -> Generate RemediationItems"]
    EXEC_MODE -- Cache Hit --> CACHED["Offline Cached -> Load Pre-computed Cards"]
    EXEC_MODE -- Provider Error / Timeout --> FALLBACK["Deterministic Fallback -> Safe Degradation"]
    EXEC_MODE -- Provider None / --no-ai --> DISABLED["Deterministic Mode (AI Disabled)"]
```

---

## 2. Bounded Context & Token Budgeting

To ensure predictable latency, avoid provider rate-limit spikes, and fit within context windows:
1. **Finding Selection:** Only findings with status `missing` or `misconfigured` and priority `critical` or `high` are selected (default: top 5).
2. **Context Budgeting:**
   - `context_budget_tokens`: 4,000 tokens max allocated for the input prompt payload.
   - `max_output_tokens`: 2,048 tokens max allocated for model completion.
3. **Snippet Truncation:** Factual code snippets included in prompt context are bounded to $\le 200$ characters.
4. **Secret Filtering:** Secret-bearing files and environment variable values are completely excluded from prompt assembly.

---

## 3. The RemediationItem Contract

The AI Enrichment engine extracts structured JSON output into `RemediationItem` dataclass instances (`sdat/ai/gateway.py`):

```python
@dataclass
class RemediationItem:
    concept_id: str                          # Canonical concept ID (e.g. "foundation.caching")
    concept_name: str                        # Human-readable concept name
    severity: str                            # "CRITICAL", "HIGH", "MEDIUM"
    status: str                              # "missing", "misconfigured"
    confidence: float                        # Architectural confidence (0.0 to 1.0)
    finding: str                             # Verbatim finding description
    evidence: List[dict]                     # Code locations [file, line, snippet]
    why_it_matters: str                      # Plain-language explanation of risk
    architectural_impact: str                # Systemic impact (cascading failure, thread starvation)
    ai_reasoning: str                        # AI reasoning quote
    recommended_solution: str                # Actionable solution pattern
    implementation_steps: List[str]          # Concrete, numbered implementation steps
    validation: str                          # Verification command or curl test
    diagram_before: Optional[str] = None     # ASCII or Mermaid before diagram
    diagram_after: Optional[str] = None      # ASCII or Mermaid after diagram
    trade_offs: Optional[str] = None         # Operational or performance trade-offs
```

---

## 4. The 4 Authoritative Execution Modes

Every enrichment run resolves to one of four transparent execution modes reported in `AuditResult` and `04-remediation.md`:

1. **`Live Inference`:**
   - Active provider connection (OpenRouter, Gemini, Ollama, Anthropic, OpenAI).
   - Generated new remediation cards adhering strictly to the JSON schema.
2. **`Offline Cached`:**
   - Offline or air-gapped run using verified pre-computed responses (e.g. `cached_qwen_enrichment.json`).
   - Ensures deterministic reproduction of AI findings across test suites.
3. **`Deterministic Fallback`:**
   - Live API call encountered a network timeout, rate limit (HTTP 429), or malformed JSON response.
   - Fallback engine caught exception, logged a non-fatal warning in `AuditResult.warnings`, and gracefully rendered deterministic reports without crashing.
4. **`Deterministic Mode (AI Disabled)`:**
   - Invoked with `--no-ai` flag or `SDATConfig.ai_provider = "none"`.
   - AI layer is completely bypassed; zero external network calls; 100% offline static analysis.
