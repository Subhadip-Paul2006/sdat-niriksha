# Audit Report Template

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative structural specification and rendering template contracts for the complete suite of SDAT audit reports and telemetry outputs. |
| **Scope** | `sdat/renderer/renderer.py`, `sdat/renderer/templates/*.j2`, `01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`, and `telemetry.json`. |
| **Intended Consumers** | Report consumers, CI/CD reporting pipelines, documentation engines, and Jinja2 template maintainers. |
| **Source References** | `sdat/renderer/renderer.py`, `sdat/renderer/templates/`, `sdat/telemetry/tracker.py`, `.sdat/templates/README.md`. |
| **Relationships** | Rendered during Phase 6 of [`.sdat/workflows/audit-workflow.md`](../workflows/audit-workflow.md); documented in [`.sdat/skills/report-rendering.md`](../skills/report-rendering.md). |

---

## 1. Audit Report Suite Architecture

SDAT produces a coordinated suite of 4 human-readable Markdown reports and 1 machine-readable JSON telemetry file in the target output directory (`<output_dir>/`):

```
<output_dir>/
├── 01-inventory.md          # Complete evaluated concept catalog & swarm status
├── 02-gaps.md               # Missing concepts, absent safeguards & recommendations
├── 03-misconfigurations.md  # Architectural smells, defective patterns & evidence
├── 04-remediation.md       # Prioritized remediation action plans & code fixes
└── telemetry.json           # Machine-readable performance & execution metrics
```

---

## 2. Template Specifications

### 2.1 Inventory Report (`01-inventory.md`)
- **Generator:** `sdat/renderer/renderer.py::render_inventory()`
- **Jinja2 Template:** `sdat/renderer/templates/inventory.md.j2`
- **Purpose:** Comprehensive catalog of all evaluated system design concepts, implementation verdicts, and swarm agent performance.

#### Structural Layout
```markdown
# System Design Audit — Inventory

> **AI Architectural Summary** (<model> - <execution_mode>):
> <executive_summary text>

## Swarm Agent Execution & Implementation Status
- **Total Configured Agents:** <total_count>
- **Execution Breakdown:** <executed_count> Executed, <unsupported_count> Unsupported, <pending_count> Pending Implementation

| Agent ID | Name | Tier / Category | Status | Status Details |
|:---|:---|:---|:---:|:---|
| F-01 | caching_agent | Foundation | EXECUTED | Evaluated 1 owned concept(s) |
| D-01 | api_design_agent | Domain | EXECUTED | Evaluated 2 owned concept(s) |

## Implemented Concepts

| Concept ID | Concept Name | Category | Confidence | Agent | Evidence Citations |
|:---|:---|:---|:---:|:---:|:---|
| foundation.caching | Caching | foundation | 95% | F-01 | `app/cache.py:12` (`redis.Redis(...)`) |

## Misconfigured Concepts Summary
[Summary table of misconfigured concepts with link to 03-misconfigurations.md]

## Missing Concepts Summary
[Summary table of missing concepts with link to 02-gaps.md]

## Telemetry Summary
[Appended markdown summary table from AuditTelemetry: duration, files scanned, facts extracted]
```

---

### 2.2 Gaps Report (`02-gaps.md`)
- **Generator:** `sdat/renderer/renderer.py::render_gaps()`
- **Jinja2 Template:** `sdat/renderer/templates/gaps.md.j2`
- **Purpose:** Targeted report detailing absent architecture concepts and actionable guidance to implement them.

#### Structural Layout
```markdown
# System Design Audit — Gaps Report

**Target:** `<target_root>`
**Missing Concepts Count:** `<missing_count>`

## Critical Priority Gaps

### <concept_name>
- **Concept ID:** `<concept_id>`
- **Category:** `<category>`
- **Priority:** CRITICAL
- **Gaps Identified:**
  - <gap item 1>
  - <gap item 2>
- **Actionable Recommendation:**
  <recommendation text with safe architectural defaults>

## High Priority Gaps
[Same structure for concepts with priority: high]

## Medium & Low Priority Gaps
[Same structure for concepts with priority: medium, low, info]

## Concepts Requiring External Runtime Telemetry
[Concepts marked REQUIRES_EXTERNAL_EVIDENCE with guidance on APM/metrics needed]
```

---

### 2.3 Misconfigurations Report (`03-misconfigurations.md`)
- **Generator:** `sdat/renderer/renderer.py::render_misconfigurations()`
- **Jinja2 Template:** `sdat/renderer/templates/misconfigurations.md.j2`
- **Purpose:** Deep-dive analysis of implemented components exhibiting architectural anti-patterns, missing TTLs, fixed retries, or lack of bounds.

#### Structural Layout
```markdown
# System Design Audit — Misconfigurations Report

**Target:** `<target_root>`
**Misconfigured Concepts Count:** `<misconfigured_count>`

## <concept_name>

- **Concept ID:** `<concept_id>`
- **Priority:** `<priority>`
- **Evaluating Agent:** `<agent_id>`
- **Confidence:** `<confidence_percent>%`
- **Misconfiguration Analysis:**
  <detailed explanation of what is defective in the configuration>
- **Concrete Source Evidence:**
  | File Path | Line | Observed Code Snippet | Note |
  |:---|:---:|:---|:---|
  | `<file_path>` | `<line>` | `<snippet>` | `<note>` |
- **Identified Gaps:**
  - <gap item>
- **Remediation Recommendation:**
  <actionable recommendation explaining how to resolve the misconfiguration>
```

---

### 2.4 AI Remediation Report (`04-remediation.md`)
- **Generator:** `sdat/ai/enrichment.py::render_remediation_markdown()`
- **Purpose:** Engineering-level remediation guidance with before/after architecture diagrams, concrete code patches, and validation commands.

#### Structural Layout
```markdown
# System Design Audit — Remediation Action Plans

**AI Provider:** `<provider_name>`
**Model:** `<model_identifier>`
**Execution Mode:** `Live Inference` | `Offline Cached` | `Deterministic Fallback` | `Deterministic Mode (AI Disabled)`
**Total Remediation Cards:** `<cards_count>`

## Executive Architectural Summary
<plain-language executive summary of key systemic risks and remediation priorities>

## Prioritized Remediation Cards
[Rendered instances of remediation-card-template.md ordered by priority]
```

---

### 2.5 Machine-Readable Telemetry Record (`telemetry.json`)
- **Generator:** `sdat/telemetry/tracker.py::AuditTelemetry.to_dict()`
- **Purpose:** CI/CD gating, regression tracking, and performance monitoring.

#### JSON Schema Layout
```json
{
  "run_id": "audit_1731984000",
  "start_time": "2026-11-19T02:00:00Z",
  "end_time": "2026-11-19T02:00:15Z",
  "duration_seconds": 15.24,
  "scanner_timings": {
    "python": { "duration_ms": 320.5, "files_scanned": 142, "facts_extracted": 890 },
    "typescript": { "duration_ms": 110.2, "files_scanned": 45, "facts_extracted": 230 }
  },
  "evidence_counts": {
    "raw": 1120,
    "correlated": 940,
    "bundles": 24
  },
  "cache_metrics": {
    "hit_count": 85,
    "miss_count": 102,
    "hit_ratio": 0.454
  },
  "agent_statuses": {
    "total_configured": 58,
    "executed_count": 24,
    "unsupported_count": 0,
    "pending_implementation_count": 34,
    "failed_count": 0
  },
  "decision_counts": {
    "total": 24,
    "implemented": 14,
    "missing": 7,
    "misconfigured": 3,
    "unknown": 0
  },
  "failed_agents": []
}
```
