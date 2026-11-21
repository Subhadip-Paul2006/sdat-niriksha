# Signal Extractor Subagent Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Specification for the signal extraction subagent transforming raw AST nodes into canonical EvidenceFacts. |
| **Primary Responsibility** | Map language-specific AST structures, imports, calls, and configurations to the Common Evidence Model (CEM). |
| **Intended Consumers** | Rule engineers, KnowledgePack authors, and evidence extraction pipeline developers. |
| **Scope** | `sdat/models.py`, `sdat/scanner/`, `sdat/knowledge/`. |
| **Source References** | `TRD.md` (§3.2), `sdat/models.py::EvidenceFact`, `AGENTS.md` (§2). |
| **Relationships** | Consumes [`ast-worker-agent.md`](ast-worker-agent.md); referenced by [`delegation-policy.md`](delegation-policy.md). |

---

## 1. Overview & Extraction Responsibilities

The **Signal Extractor Agent** bridges raw syntax trees and conceptual system design evaluation. Operating in strict **read-only** mode, it extracts structured architectural facts:
- Call paths (e.g. `redis.set(key, val, ex=ttl)`)
- Class and component instantiations
- Decorators and middleware registrations
- Configuration key-value declarations

### Evidence Quality Invariants
- **"Names are clues. Behavior is evidence."** Identifiers alone are weak hints; actual call arguments and invocations provide architectural truth.
- Extraction confidence must be calibrated between 0.0 and 1.0 based on syntactic precision.
- Strictly **read-only** operation across all target repository files.
