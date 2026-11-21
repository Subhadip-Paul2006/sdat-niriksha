# Anti-Hallucination & Empirical Grounding Guardrail

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish uncompromising anti-hallucination standards, empirical grounding rules, and factual verification constraints for all SDAT evaluations. |
| **Single Responsibility** | Prevent invented findings, speculative architectural claims, hallucinated source code citations, and phantom implementation decisions. |
| **Intended Consumers** | Autonomous coding agents, specialist swarm auditors, AI gateway adapters, and benchmark evaluation bots. |
| **Scope** | Agent decision generation, Common Evidence Model (CEM), AI report enrichment, and prompt engineering. |
| **Source References** | `AI_INSTRUCTIONS.md` (Rule 1, Rule 25, Rule 33), `AGENTS.md` (§5.2, §5.3, §5.6, §5.8), `TRD.md` (§1). |
| **Related Documents** | [`.sdat/context/evidence-model.md`](../context/evidence-model.md), [`.sdat/guardrails/safety-boundaries.md`](safety-boundaries.md), [`.sdat/instructions/scanner-integrity.md`](../instructions/scanner-integrity.md). |

---

## 1. The Anti-Hallucination Mandate (RULE 1)

In SDAT, hallucination is treated as a fatal defect. Autonomous agents and LLM enrichment adapters MUST NEVER invent:

- Non-existent source files, directory paths, or line numbers.
- Non-existent APIs, functions, class methods, or parameters.
- Non-existent third-party library imports or package dependencies.
- Non-existent configuration keys, environment variables, or schema fields.
- Non-existent architectural status (claiming a planned or missing pattern is implemented).
- Non-existent test results, pass rates, or benchmark metrics.

**The Golden Invariant:** If verifiable, objective evidence cannot be extracted from the target repository's AST, the concept must be marked as `missing`, `unknown`, or `requires_external_evidence`—NEVER falsely claimed as `implemented`.

---

## 2. Structural Evidence Citation Requirement (`AGENTS.md` §5.2)

Every agent decision claiming `implemented` or `misconfigured` status MUST cite at least one concrete structural evidence item:

```json
{
  "concept_id": "core.circuit-breaker",
  "status": "implemented",
  "confidence": 0.95,
  "evidence": [
    {
      "file": "services/payment/client.py",
      "line": 42,
      "snippet": "@breaker",
      "note": "pybreaker.CircuitBreaker decorator protecting external charge API call"
    }
  ]
}
```

### Citation Invariants
1. **File Existence:** The cited `file` path must physically exist within `target_root`. Referencing hallucinated files is an immediate contract violation.
2. **Line Number Accuracy:** The cited `line` must point to the actual line of code where the pattern occurs.
3. **Verbatim Snippet:** The `snippet` must be an exact, verbatim excerpt from the source file, bounded to at most 200 characters. Reconstructed, imagined, or beautified pseudo-code snippets are strictly prohibited.
4. **No Claim Without Fact:** If structural evidence cannot be cited, the agent MUST NOT emit `implemented` or `misconfigured`. It must emit `missing` (if safeguards are absent) or `unknown` (if facts are ambiguous).

---

## 3. "Names Are Clues; Behavior Is Evidence" (`AGENTS.md` §1)

A symbol name, filename, comment, or decorative import does not constitute architectural proof:

- **Negative Example 1:** A file named `cache_manager.py` that contains no cache store client, no cache decorator, and no TTL configuration is NOT evidence of caching.
- **Negative Example 2:** A function named `handle_retry()` that executes a plain HTTP call without loop, backoff, or exception handling is NOT evidence of retries.
- **Negative Example 3:** Comments stating `// TODO: add rate limiting here` are proof of ABSENCE, never implementation.

Identifiers and comments serve only as weak corroborating hints (`identifier_hints`). Architectural truth requires verified AST control flow, qualified function calls, instantiation, and parameter inspection.

---

## 4. Confidence Separation: Extraction vs Architectural Certainty

To prevent conflation between syntax parsing and system-design evaluation, SDAT enforces a strict two-level confidence model:

```
┌─────────────────────────────────────────────────────────────────┐
│ Extraction Confidence (0.0 – 1.0)                               │
│ Scanner certainty that the AST snippet matches syntactic rules. │
│ E.g., import redis = 1.0; regex fallback = 0.60.                │
├─────────────────────────────────────────────────────────────────┤
│ Architectural Confidence (0.0 – 1.0)                            │
│ Specialist agent certainty that the code satisfies the concept. │
│ E.g., redis.set with ex=3600 = 0.95; redis.set without TTL = 0.40│
└─────────────────────────────────────────────────────────────────┘
```

- **High Confidence (>0.8):** Requires explicit structural AST evidence (call graph, configuration values, control flow branches).
- **Medium Confidence (0.5–0.8):** Indicated when evidence is indirect (e.g. wrapper abstraction without visible parameter schema).
- **Low Confidence (<0.5):** Weak hint only; agent must explain the ambiguity in `gaps`.

---

## 5. Research Findings Context Boundary (`AGENTS.md` §5.6)

When SDAT's Research Agent gathers peer repositories or academic literature:

- Peer patterns and literature provide external architectural context, expected baselines, and severity justifications.
- **Peer practices are NEVER proof of target implementation.** The fact that a reference project uses Redis clustering does not prove that the target project implements distributed caching.
- Implementation truth comes strictly and exclusively from scanner `EvidenceFact`s extracted directly from the target codebase.

---

## 6. Zero False-PASS Guarantee & Runtime Grounding

Static analysis cannot observe runtime phenomena:
- P99 latency distribution under load
- Database connection pool exhaustion
- Cache hit/miss rates
- Hot-partition skew in distributed clusters

When an architectural concept fundamentally requires live operational metrics, SDAT MUST NOT guess or emit a false `implemented`. It must emit `status: requires_external_evidence` with `required_evidence_sources: ["runtime_telemetry"]`. Fabricating a pass for a runtime-dependent concept is a direct violation of this guardrail.
