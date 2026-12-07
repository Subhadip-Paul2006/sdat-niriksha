# Multi-Format Report Rendering Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for the SDAT deterministic report rendering engine, defining Jinja2 template architectures, report grouping algorithms, Markdown and HTML generation, and machine-readable telemetry serialization. |
| **Scope** | `sdat/renderer/renderer.py`, `sdat/renderer/templates/`, `sdat/telemetry/tracker.py`, and report output artifacts. |
| **Intended Consumers** | Report generator developers, template designers, platform engineers, and CI/CD reporting maintainers. |
| **Source References** | `sdat/renderer/renderer.py` (lines 81–138), `sdat/renderer/templates/`, `templates/audit-report-template.md`. |
| **Relationships** | Follows [`concept-evaluation.md`](concept-evaluation.md) and [`ai-enrichment.md`](ai-enrichment.md); audited by [`../hooks/post-report-hook.md`](../hooks/post-report-hook.md). |

---

## 1. Executive Summary & Rendering Philosophy

The Report Rendering engine represents the terminal stage (Stage 6) of the SDAT audit lifecycle. It translates merged agent decisions, structural evidence citations, and optional AI remediation cards into human-readable Markdown reports and machine-readable telemetry JSON.

### Deterministic Rendering Invariant:
> **Zero Uncontrolled Variability.**
> Given identical AST facts and merged decisions, the rendering engine produces byte-identical output across runs. All sorting (concepts, categories, files, line numbers) is strictly deterministic.

```mermaid
flowchart TD
    AUDIT_RESULT["AuditResult (Decisions, Telemetry, Metadata)"] --> RENDERER["ReportRenderer (sdat/renderer/renderer.py)"]
    TEMPLATES["Jinja2 Templates (sdat/renderer/templates/*.j2)"] --> RENDERER
    RENDERER --> F1["01-inventory.md (Implemented Patterns & Agent Statuses)"]
    RENDERER --> F2["02-gaps.md (Missing Architectural Concepts & Telemetry Needs)"]
    RENDERER --> F3["03-misconfigurations.md (Smells, Antipatterns & Diagnostics)"]
    RENDERER --> F4["04-remediation.md (Grounded Remediation Cards & AI Summaries)"]
    RENDERER --> F5["telemetry.json (Timings, Fact Counts, Agent Metrics)"]
    RENDERER --> F6["report.html (Self-Contained Dashboard)"]
```

---

## 2. Canonical Report Artifact Suite

The renderer outputs 4 standardized markdown reports and 1 machine-readable JSON telemetry file matching `.sdat/templates/audit-report-template.md`:

### 1. `01-inventory.md` (Architectural Inventory)
- **Purpose:** Catalogs all implemented concepts verified in the repository.
- **Key Sections:**
  - Audit metadata (target root, commit hash, timestamp, run ID).
  - Swarm Agent Execution & Implementation Status table (`EXECUTED`, `UNSUPPORTED`, `PENDING_IMPLEMENTATION`).
  - Implemented concepts grouped by domain category (Caching, Fault Tolerance, Auth, etc.).
  - Verifiable evidence citations (file paths, line numbers, code snippets).

### 2. `02-gaps.md` (Missing Architectural Concepts)
- **Purpose:** Documents missing system-design patterns that are expected for the target workload.
- **Key Sections:**
  - Missing concepts grouped by severity (`CRITICAL`, `HIGH`, `MEDIUM`).
  - Gap descriptions and rationale.
  - Concepts Requiring External Runtime Telemetry (dynamic patterns that cannot be fully verified via static AST alone).

### 3. `03-misconfigurations.md` (Architecture Smells & Antipatterns)
- **Purpose:** Catalogs partially implemented concepts exhibiting architectural hazards.
- **Key Sections:**
  - Detailed diagnostic explanation of why the implementation is hazardous (e.g. cache write without TTL, retry loop without jitter).
  - Verbatim code snippets pinpointing the misconfigured line.
  - Concrete remediation recommendations.

### 4. `04-remediation.md` (Remediation Plans & Diagrams)
- **Purpose:** Actionable engineering guide for resolving critical and high-priority issues.
- **Key Sections:**
  - Execution mode banner (`Live Inference`, `Offline Cached`, `Deterministic Fallback`, `Deterministic Mode`).
  - Executive architectural summary.
  - Prioritized `RemediationItem` cards with step-by-step implementation instructions and validation commands.

### 5. `telemetry.json` (Machine-Readable Pipeline Telemetry)
- **Purpose:** Machine consumption by CI/CD quality gates, dashboards, and automated PR comment bots.
- **Schema:**
  ```json
  {
    "run_id": "audit_1731984000",
    "timestamp": "2026-11-19T02:30:00Z",
    "target_root": "/abs/path/to/project",
    "total_files_scanned": 142,
    "total_facts_extracted": 1845,
    "scanner_durations_ms": {"python": 245.2, "typescript": 180.1},
    "swarm_metrics": {
      "agents_dispatched": 25,
      "agents_executed": 25,
      "agents_failed": 0,
      "total_duration_ms": 1240.5
    },
    "decision_summary": {
      "total": 38,
      "implemented": 22,
      "missing": 11,
      "misconfigured": 5,
      "unknown": 0
    }
  }
  ```

---

## 3. Jinja2 Template Engine Configuration

The renderer configures Jinja2 in `sdat/renderer/renderer.py` with strict safety rules:

1. **`StrictUndefined` Enforcement:**
   Any access to an undefined variable in a template raises an immediate `jinja2.UndefinedError`, preventing silent rendering of partial or corrupt documents.
2. **Autoescape Disabled for Markdown:**
   Markdown rendering avoids HTML entity escaping (`<`, `>`, `&`), ensuring clean raw Markdown and Mermaid code fences.
3. **Deterministic Sorting Filters:**
   Custom filters guarantee alphabetical and severity-based sorting across all rendered tables.
4. **Snippet Max Lines Bound:**
   Snippets are constrained to `SDATConfig.snippet_max_lines` (default: 8 lines) to maintain concise report readability.
