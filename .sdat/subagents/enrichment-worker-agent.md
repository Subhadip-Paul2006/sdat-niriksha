# Enrichment Worker Subagent Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Specification for the AI enrichment subagent generating natural language architectural explanations. |
| **Primary Responsibility** | Interface with the AI Gateway to construct bounded executive summaries and concept explanations from deterministic findings. |
| **Intended Consumers** | AI layer engineers, reporting authors, and LLM integration developers. |
| **Scope** | `sdat/ai/`, `sdat/ai/gateway.py`, `sdat/ai/enrichment.py`. |
| **Source References** | `PRD.md` (§7), `sdat/ai/gateway.py`, `AI_INSTRUCTIONS.md`. |
| **Relationships** | Governed by [`../guardrails/ai-optionality.md`](../guardrails/ai-optionality.md) and [`delegation-policy.md`](delegation-policy.md). |

---

## 1. Overview & Operational Principles

The **Enrichment Worker Agent** provides optional, plain-language architectural synthesis for SDAT audit reports. It adheres to strict safety and behavioral invariants:
- **Strict Read-Only Enforcement:** Does not alter target code or mutate deterministic audit verdicts.
- **Fail-Open Determinism:** If the configured AI provider is unavailable, offline, or returns an error, the agent gracefully degrades without failing the pipeline.
- **Grounded Prompts:** Prompts are built solely from verified `EvidenceFact`s and deterministic findings; no ungrounded speculation is permitted.
