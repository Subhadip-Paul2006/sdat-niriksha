# Remediation Generator Subagent Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Specification for the remediation generation subagent drafting actionable recommendations for identified architectural gaps. |
| **Primary Responsibility** | Generate structured remediation cards and guidance matching identified concept smells and missing patterns. |
| **Intended Consumers** | Remediation authors, rule developers, and developer tooling teams. |
| **Scope** | `sdat/reporting/`, `sdat/models.py`, `04-remediation.md`. |
| **Source References** | `PRD.md` (§7.4), `TRD.md` (§6), `AGENTS.md` (§3, §5). |
| **Relationships** | Governed by [`../guardrails/solution-phase-guardrail.md`](../guardrails/solution-phase-guardrail.md) and [`delegation-policy.md`](delegation-policy.md). |

---

## 1. Overview & Remediation Guidelines

The **Remediation Generator Agent** constructs high-value, actionable technical guidance for every identified `missing` or `misconfigured` concept:
- **Read-Only Target Safety:** The agent generates proposals only; it NEVER modifies host repository source files directly.
- **Specific Code Examples:** Provides concrete, idiomatic library recommendations (e.g. `tenacity` for retries, `redis-py` with explicit TTL).
- **Anti-Pattern Citations:** Clearly documents why the current pattern is problematic (e.g. retry storms, stale cache).
- **Human Approval Gate:** All suggested remediations require explicit human engineering review before implementation.
