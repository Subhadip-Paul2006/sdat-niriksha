# Remediation & Solution Phase Proposal-Only Guardrail

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish strict governance, proposal-only semantics, human consent invariants, and phased placement rules for future automated code remediation. |
| **Single Responsibility** | Enforce that code remediation never mutates host repositories automatically, operating strictly in proposal mode with explicit human approval. |
| **Intended Consumers** | Remediation agent designers, autonomous coding agents, LLM tool integrators, and security auditors. |
| **Scope** | Solution Phase workflows, automated refactoring generators, patch emission, and remediation card templates. |
| **Source References** | `AGENTS.md` (§11.6), `AI_INSTRUCTIONS.md` (Rule 22), `SECURITY.md` (Boundary T-1), `PHASES.md` (Phase 12). |
| **Related Documents** | [`.sdat/guardrails/safety-boundaries.md`](safety-boundaries.md), [`.sdat/templates/remediation-card-template.md`](../templates/remediation-card-template.md), [`.sdat/subagents/remediation-generator-agent.md`](../subagents/remediation-generator-agent.md). |

---

## 1. Solution Phase Placement & Ordering (`AGENTS.md` §11.6)

In SDAT's phased architecture, the interactive, guided remediation "Solution Phase" is strictly reserved as the **final implementation milestone (Phase 12)**:

```
┌────────────────────────────────────────────────────────────────────────┐
│ PHASES 0–11: AUDIT, ANALYSIS, SCORING, GATEWAY & DETERMINISTIC REPORTS │
│ (100% Solidified, Verified, and Frozen)                                │
├────────────────────────────────────────────────────────────────────────┤
│ PHASE 12: SOLUTION PHASE (Interactive, Guided Remediation)             │
│ (Strictly Proposal-Only — Activated only after full core maturity)     │
└────────────────────────────────────────────────────────────────────────┘
```

1. **Prerequisite Stability:** No remediation tooling or automated refactoring agent may be integrated into the core audit loop until scanners, KnowledgePacks, swarm merger, and reporting are completely stable and passing all test suites.
2. **Decoupled Architecture:** The remediation generator must exist as a standalone post-audit module that ingests structured findings from `decisions.json`. It must never run inline during static AST scanning.

---

## 2. Proposal-Only Invariant

When remediation tools or AI agents generate solutions for detected architectural smells or misconfigurations:

1. **Proposal-Only Emission:** All remediation suggestions MUST be emitted strictly as proposals:
   - Unified diff blocks (`diff --git a/... b/...`)
   - Markdown remediation cards (`.sdat/templates/remediation-card-template.md`)
   - Step-by-step human implementation runbooks
   - Parameter adjustment guidance
2. **Never Directly Mutate Host Code:** The remediation engine MUST NEVER directly rewrite, edit, replace, or overwrite files within `target_root`.
3. **No Automatic Commits:** SDAT must never commit or stage suggested remediation patches to git repositories.

---

## 3. Mandatory Human-in-the-Loop Interactive Consent

Any future interactive CLI remediation flow (e.g., `sdat fix --interactive`) must adhere to strict human consent invariants:

```
┌────────────────────────────────────────────────────────┐
│               REMEDIATION INTERACTION FLOW             │
│                                                        │
│ 1. Display finding & diagnostic evidence               │
│ 2. Display proposed unified diff preview               │
│ 3. Explicit Human Prompt: [Apply patch? (y/N)]         │
│ 4. If 'y' -> Apply to single file with backup (.bak)   │
│ 5. If 'N' or Enter -> Skip cleanly                     │
└────────────────────────────────────────────────────────┘
```

1. **Explicit Per-Change Consent:** Users must explicitly confirm each proposed code change individually. Batch auto-apply modes (`--yes` or `--force`) that bypass interactive review of code modifications are prohibited.
2. **Non-Destructive Backups:** If a user confirms a patch, the tool must create an atomic backup copy of the target file (`.bak` or `.orig`) before writing.
3. **Reversibility:** Every proposed remediation action must be cleanly reversible via a single command or patch reversal.

---

## 4. Remediation Card Standard

All remediation guidance emitted by SDAT must follow the structured template format:

- **Target Concept:** Canonical concept ID (e.g. `core.caching`).
- **Defect Classification:** Missing safeguard vs misconfiguration.
- **Affected File & Line:** Exact location cited from deterministic AST facts.
- **Why It Matters:** Architectural impact (e.g. cache stampede risk, unmitigated cascading failure).
- **Recommended Solution:** Idiomatic code replacement using proven libraries with production-ready defaults (e.g., explicit TTL, exponential backoff with jitter).
- **Verification Command:** The exact command (e.g. unit test or linter command) the developer can run to verify the remediation.
