# Archify Diagramming & Topology Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for SDAT Archify integration, defining architectural diagramming generation, component topology visualization, before-and-after failure domain mapping, and post-processing boundaries. |
| **Scope** | `sdat/ai/enrichment.py`, `archify.config.json`, `.archifyignore`, and Archify integration pipelines. |
| **Intended Consumers** | Architectural visualization engineers, documentation authors, UI/UX developers. |
| **Source References** | `sdat/ai/enrichment.py` (lines 400–470), `AI_INSTRUCTIONS.md` (Rule 32), `PRD.md` (§6). |
| **Relationships** | Coordinates with [`ai-enrichment.md`](ai-enrichment.md) and [`report-rendering.md`](report-rendering.md); enforces [`../guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md). |

---

## 1. Executive Summary & Integration Architecture

SDAT integrates the Archify visual engine (`https://github.com/tt-a1i/archify`) to generate visual architectural diagrams, component topologies, and failure domain boundaries. While raw AST facts and tabular markdown reports communicate granular code lines, architectural diagrams enable engineering leaders to visualize system structure at a glance.

### Non-Negotiable Boundary Invariant (Rule 32):
> **Archify acts strictly as a post-processing visualization layer.**
> Archify receives ONLY parsed, structured SDAT reports, decision objects, and normalized topology IR. Archify **never** reads target repository files, crawls source code trees, or parses raw ASTs directly.

```mermaid
flowchart LR
    AUDIT["SDAT Audit Core Engine"] --> IR["Structured Topology IR & Decisions"]
    IR --> ARCHIFY["Archify Post-Processing Engine"]
    ARCHIFY --> DIAGRAMS["Mermaid & Self-Contained HTML Visualizations"]

    subgraph "Strict Boundary"
        TARGET_CODE["Target Repo Source Files"] -.-> |PROHIBITED DIRECT ACCESS| ARCHIFY
    end
```

---

## 2. Architectural Transformation Flows (Before vs. After)

A core capability of Archify integration is illustrating concrete architectural transformations for critical misconfigurations. For each high-priority remediation card, Archify generates matching Before and After state diagrams:

### Example: Unprotected External HTTP Calls (Circuit Breaker Remediation)

#### Before: Fragile Direct Coupling
```mermaid
flowchart LR
    Client["API Route Handler"] -->|"Direct HTTP (requests.post)\nNo timeout, No retry, No breaker"| Upstream["Third-Party Payment Gateway"]
    note["Risk: If Upstream hangs, Client thread pool is exhausted"]
```

#### After: Resilient Circuit-Wrapped Coupling
```mermaid
flowchart LR
    Client["API Route Handler"] --> Breaker["Circuit Breaker (pybreaker)\nfailure_threshold=5, recovery_timeout=30s"]
    Breaker -->|"Protected HTTP\ntimeout=5.0s, retry=3"| Upstream["Third-Party Payment Gateway"]
    Breaker -.->|"On Breaker OPEN\nor Timeout"| Fallback["Graceful Fallback Handler\n(Enqueues transaction to DLQ)"]
```

---

## 3. Configuration & Runtime Discipline

### Configuration Files
- `archify.config.json`: Declares diagram style parameters, palette themes (dark/light), maximum node depth, and layout engines (Dagre, ELK).
- `.archifyignore`: Declares exclusions for non-architectural utility nodes and private helpers.

### Standalone Offline Rendering Discipline
- All rendered HTML diagrams must be **100% self-contained**:
  - No external CDN script dependencies (`<script src="https://cdn...">` is prohibited).
  - All CSS, SVG definitions, and JavaScript renderers must be bundled inline to guarantee air-gapped compliance and offline viewing.

---

## 4. Degradation & Safe Fallback Policies

If Archify is not installed in the local environment, or if diagram generation fails:
1. **Zero Disruption to Audit:** The core audit completes normally without crashing.
2. **ASCII Flow Fallback:** The enrichment engine automatically generates clean ASCII flow diagrams in markdown code fences:
   ```
   [ Client ] ---> ( Circuit Breaker ) ---> [ Upstream API ]
                          |
                     (On Failure)
                          v
                  [ Fallback Queue ]
   ```
3. **Telemetry Notification:** The lack of visual diagram tooling is recorded as an informational status in `telemetry.json`.
