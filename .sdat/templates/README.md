# SDAT Structured Report & Audit Templates — `.sdat/templates/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define canonical structural templates for SDAT audit reports, agent decision outputs, telemetry summaries, and evidence documentation. Each template specifies required sections, field contracts, and rendering constraints. |
| **Primary Responsibility** | Provide authoritative schemas and format specifications that the renderer (`sdat/renderer/renderer.py`) and AI enrichment layer must conform to. These are documentation-only specifications; they do not alter rendering runtime. |
| **Intended Consumers** | Report consumers, CI/CD integrators, documentation generators, AI enrichment layer. |
| **Scope** | `sdat/renderer/renderer.py`, `sdat/renderer/templates/*.j2`, `sdat/ai/enrichment.py`, `sdat/telemetry/tracker.py`. |
| **Source References** | `sdat/renderer/templates/inventory.md.j2`, `sdat/renderer/templates/gaps.md.j2`, `sdat/renderer/templates/misconfigurations.md.j2`, `sdat/renderer/templates/report.html.j2`. |

---

## 1. Template Catalog

SDAT generates four primary reports per audit run. Each is defined below.

---

## Template T-01: Inventory Report (`01-inventory.md`)

**Purpose:** Complete catalog of all evaluated system design concepts, their implementation status, evidence, and architectural summary.

**Generator:** `sdat/renderer/renderer.py::render_inventory()`
**Template File:** `sdat/renderer/templates/inventory.md.j2`
**Output Path:** `<output_dir>/01-inventory.md`

### Required Sections

```markdown
# System Design Audit — Inventory

> [Optional: AI Architectural Summary banner if ai_enrichment.executive_summary present]
> **AI Architectural Summary** (<model> - <execution_mode>): <summary text>

## Swarm Agent Execution & Implementation Status

[Table rendered by AgentRegistrySummary.render_markdown_section()]
- Total configured agents count
- Executed / Unsupported / Pending Implementation breakdown
- Per-agent table: Agent ID | Name | Category | Status | Status Details

## Inventory — All Decisions

[Table for IMPLEMENTED decisions]
| Concept ID | Concept Name | Status | Confidence | Agent | Priority |

[Table for MISCONFIGURED decisions]
| Concept ID | Concept Name | Status | Confidence | Agent | Priority |

[Table for MISSING decisions]
| Concept ID | Concept Name | Status | Priority | Recommendation (brief) |

[Section: Telemetry Summary (appended from telemetry.render_markdown_summary())]
```

### Field Constraints

| Field | Type | Constraints |
|:---|:---|:---|
| `concept_id` | string | dot-notation, e.g. `foundation.caching` |
| `status` | enum | `implemented`, `missing`, `misconfigured`, `unknown` |
| `confidence` | float | 0.0–1.0, displayed as percentage |
| `priority` | enum | `critical`, `high`, `medium`, `low`, `info` |
| `agent` | string | Agent ID, e.g. `F-01` |

---

## Template T-02: Gaps Report (`02-gaps.md`)

**Purpose:** Focused report on all MISSING concepts — what is absent, why it matters, and what to add.

**Generator:** `sdat/renderer/renderer.py::render_gaps()`
**Template File:** `sdat/renderer/templates/gaps.md.j2`
**Output Path:** `<output_dir>/02-gaps.md`

### Required Sections

```markdown
# System Design Audit — Gaps Report

**Target:** <target_root>
**Missing Concepts:** <count>

## Critical Gaps

[For each MISSING decision with priority=critical]
### <concept_name>
- **Concept ID:** <concept_id>
- **Priority:** CRITICAL
- **Gaps:**
  - <gap item 1>
  - <gap item 2>
- **Recommendation:** <actionable text>

## High Priority Gaps
[Same structure for priority=high]

## Medium / Low Priority Gaps
[Same structure for priority=medium/low]
```

### Field Constraints

| Field | Constraint |
|:---|:---|
| `gaps` | Non-empty list; minimum 1 item per MISSING decision |
| `recommendation` | Non-null for all MISSING decisions; must be actionable |
| Priority ordering | critical → high → medium → low → info |

---

## Template T-03: Misconfigurations Report (`03-misconfigurations.md`)

**Purpose:** Targeted report on MISCONFIGURED concepts — what exists but is incorrectly configured.

**Generator:** `sdat/renderer/renderer.py::render_misconfigurations()`
**Template File:** `sdat/renderer/templates/misconfigurations.md.j2`
**Output Path:** `<output_dir>/03-misconfigurations.md`

### Required Sections

```markdown
# System Design Audit — Misconfigurations Report

**Target:** <target_root>
**Misconfigured Concepts:** <count>

## <concept_name>

- **Concept ID:** <concept_id>
- **Priority:** <priority>
- **Misconfiguration:** <free-text description of what is wrong>
- **Evidence:**
  | File | Line | Snippet | Note |
  | --- | --- | --- | --- |
  | <file_path> | <line> | `<snippet>` | <note> |
- **Gaps:**
  - <gap item>
- **Recommendation:** <actionable remediation text>
```

### Field Constraints

| Field | Constraint |
|:---|:---|
| `misconfiguration` | Non-null; must describe what is wrong (not just what is present) |
| `evidence` | ≥1 entry with valid `file`, `line`, `snippet` |
| `snippet` | ≤200 characters; verbatim code extract; no fabricated content |

---

## Template T-04: AI Remediation Report (`04-remediation.md`)

**Purpose:** AI-generated remediation guidance — code examples, architectural recommendations, executive summary.

**Generator:** `sdat/ai/enrichment.py::render_remediation_markdown()`
**Output Path:** `<output_dir>/04-remediation.md`

### Required Sections

```markdown
# AI Remediation Report

**Provider:** <provider>
**Model:** <model>
**Execution Mode:** Live Inference | Offline Cached | Deterministic Fallback | Deterministic Mode (AI Disabled)
**Remediations Generated:** <count>

## Executive Summary

<executive_summary text>

## Remediation Cards

### <concept_name>
**Priority:** <priority>
**Status:** <status>

**Guidance:**
<ai_generated_guidance text>

**Code Example (if provided):**
```<language>
<code_snippet>
```

**References:** <reference links or null>
```

### Field Constraints

| Field | Constraint |
|:---|:---|
| `execution_mode` | Must be one of four enumerated modes from `sdat/orchestrator.py` lines 526–533 |
| Guidance content | Must be grounded in SDAT deterministic findings; must not contradict `EvidenceFact` data |
| AI must not | Alter status values, confidence scores, or evidence citations from deterministic scanners |

---

## Template T-05: Telemetry Record (`telemetry.json`)

**Purpose:** Machine-readable audit run metrics for CI/CD integration, monitoring, and trend analysis.

**Generator:** `sdat/telemetry/tracker.py::AuditTelemetry.to_dict()`
**Output Path:** `<output_dir>/telemetry.json`

### Required Schema

```json
{
  "run_id": "audit_<unix_timestamp>",
  "start_time": "<ISO8601 UTC timestamp>",
  "end_time": "<ISO8601 UTC timestamp>",
  "duration_seconds": 0.0,
  "scanner_timings": {
    "<language>": { "duration_ms": 0.0, "files_scanned": 0, "facts_extracted": 0 }
  },
  "evidence_counts": {
    "raw": 0,
    "correlated": 0,
    "bundles": 0
  },
  "cache_metrics": {
    "hit_count": 0,
    "miss_count": 0,
    "hit_ratio": 0.0
  },
  "agent_statuses": {
    "total_configured": 0,
    "executed_count": 0,
    "unsupported_count": 0,
    "pending_implementation_count": 0,
    "failed_count": 0
  },
  "decision_counts": {
    "total": 0,
    "implemented": 0,
    "missing": 0,
    "misconfigured": 0,
    "unknown": 0
  },
  "failed_agents": []
}
```

---

## Template T-06: Agent Decision Output (Internal)

**Purpose:** Canonical output format every swarm agent must produce. Used by `sdat/swarm/merger.py` and `AgentRegistry.finalize_execution()`.

**Defined in:** `AGENTS.md §3`

### Required Schema

```json
{
  "agent_id": "F-01",
  "agent_name": "caching_agent",
  "run_id": "<audit run ID>",
  "target_root": "/abs/path/to/project",
  "concepts_evaluated": 1,
  "decisions": [
    {
      "concept_id": "foundation.caching",
      "concept_name": "caching",
      "status": "implemented | missing | misconfigured | unknown",
      "confidence": 0.92,
      "evidence": [
        { "file": "app/cache.py", "line": 3, "snippet": "import redis", "note": "Redis client initialized" }
      ],
      "misconfiguration": null,
      "gaps": [],
      "recommendation": null,
      "priority": "critical | high | medium | low | info"
    }
  ]
}
```

### Field Validation Rules

| Rule | Description |
|:---|:---|
| `status=implemented` | MUST have ≥1 evidence entry |
| `status=misconfigured` | MUST have ≥1 evidence entry AND non-null `misconfiguration` |
| `status=missing` | MUST have non-null `recommendation` |
| `confidence` | 0.0–1.0; >0.8 = strong structural evidence; <0.5 = weak/ambiguous |
| `snippet` | ≤200 chars; verbatim from actual file; no hallucinated content |
| File paths | Must reference files that exist in `target_root` |

---

## 2. Rendering Pipeline

```
AuditResult.decisions
        │
        ├─► render_inventory()  ──► 01-inventory.md  (T-01)
        ├─► render_gaps()       ──► 02-gaps.md        (T-02)
        ├─► render_misconfigurations() ──► 03-misconfigurations.md (T-03)
        ├─► render_remediation_markdown() ──► 04-remediation.md   (T-04)
        └─► AuditTelemetry.to_dict() ──► telemetry.json           (T-05)
```

All rendering occurs in Phase 5 of `run_audit_pipeline()` (`sdat/orchestrator.py` lines 506–585). Rendering errors are non-fatal; failed renders emit a warning to `AuditResult.warnings`.

---

## 3. Related Documentation

- [`../agents/README.md`](../agents/README.md) — Agent catalog and decision output contract.
- [`../context/scoring-model.md`](../context/scoring-model.md) — Confidence and priority scoring.
- [`../context/evidence-model.md`](../context/evidence-model.md) — EvidenceFact schema.
- `sdat/renderer/templates/` — Jinja2 template source files.
