# Post-Report Lifecycle Hook Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Validate structural completeness of generated markdown reports, verify Archify diagram IR formatting, assert telemetry metric consistency, and guarantee deterministic offline rendering. |
| **Hook Identifier** | `HOOK-05:POST-REPORT` |
| **Interception Point** | Stage 6 Exit (Report Artifact Rendering & Telemetry Finalization) |
| **Target Events** | `ReportRenderEvent`, `AuditCompleteEvent` (`sdat/events.py`) |
| **Primary Responsibility** | Validate structural completeness of generated markdown reports, verify Archify diagram IR formatting, assert telemetry metric consistency, and guarantee deterministic offline rendering. |
| **Intended Consumers** | Report generator developers, compliance auditors, dashboard integrators, and CI/CD quality gate evaluators. |
| **Scope** | `sdat/reporting/`, `sdat/orchestrator.py` (lines 505–580), `sdat/events.py`, `sdat/telemetry/tracker.py`. |
| **Source References** | `sdat/events.py` (lines 103–116), `sdat/orchestrator.py` (lines 505–560), `TRD.md` (§5, §6), `PRD.md` (§7). |
| **Relationships** | Follows [`post-swarm-hook.md`](post-swarm-hook.md); coordinates with [`../templates/audit-report-template.md`](../templates/audit-report-template.md); referenced by [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Hook Purpose

The **Post-Report Hook (`HOOK-05`)** represents the terminal declarative verification gateway of the SDAT audit pipeline. Its single responsibility is ensuring that all rendered output artifacts—both human-readable Markdown reports and machine-readable telemetry JSON—accurately, truthfully, and completely reflect the underlying AST facts and swarm decisions without corruption, omission, or ungrounded generative hallucinations.

In automated architecture governance, executive leadership and automated CI gates rely on these reports to block releases or justify refactoring investments. The Post-Report Hook audits the integrity of the 4 standard report artifacts (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`) and validates telemetry consistency against `AuditCompleteEvent`.

```mermaid
flowchart TD
    S6_RENDER["Stage 6: Render Jinja2 Markdown & Telemetry"] --> EVT_RND["Emit ReportRenderEvent for each file<br/>(01-inventory, 02-gaps, 03-misconfig, 04-remediation)"]

    EVT_RND --> AUDIT_FILES{"Audit File Existence & Size<br/>Are all required reports on disk?"}
    AUDIT_FILES -- Yes --> AUDIT_SCHEMA["Validate Markdown Structure & Headings<br/>- Executive summary present<br/>- Agent execution table complete<br/>- Evidence citations intact"]

    AUDIT_SCHEMA --> VAL_ARCHIFY["Validate Archify Diagram IR & JSON Blocks"]

    VAL_ARCHIFY --> FINALIZE_TEL["Finalize AuditTelemetry Tracker"]
    FINALIZE_TEL --> EVT_DONE["Emit AuditCompleteEvent<br/>(total_decisions, counts, duration, reports_dir)"]

    EVT_DONE --> AUDIT_MATH{"Audit Mathematical Reconciliation<br/>total == implemented + missing + misconfigured + other?"}
    AUDIT_MATH -- Exact Match --> PIPELINE_SUCCESS(["Audit Completed Successfully (Exit 0)"])
    AUDIT_MATH -- Discrepancy --> ERR_MATH["CRITICAL: Telemetry count reconciliation mismatch"]
```

---

## 2. Intercepted Events & Payload Contracts

The Post-Report Hook intercepts two terminal lifecycle events defined in `sdat/events.py`:

### 2.1 `ReportRenderEvent`
Emitted as each individual report file is written to the output directory:
```python
@dataclass(frozen=True)
class ReportRenderEvent:
    report_name: str    # File name (e.g. '01-inventory.md', '02-gaps.md')
    file_path: str      # Absolute filesystem path to written artifact
```

### 2.2 `AuditCompleteEvent`
Emitted as the final pipeline action upon successful report rendering and telemetry finalization:
```python
@dataclass(frozen=True)
class AuditCompleteEvent:
    total_decisions: int        # Total deduplicated concepts evaluated
    implemented_count: int      # Count of concepts with status IMPLEMENTED
    missing_count: int          # Count of concepts with status MISSING
    misconfigured_count: int    # Count of concepts with status MISCONFIGURED
    duration_seconds: float     # Total wall-clock audit duration
    reports_dir: str            # Directory containing generated reports
```

---

## 3. Mandatory Invariants & Validation Checks

Any compliance audit or observer monitoring the Post-Report boundary MUST verify the following five invariant checks:

### Check 1: Structural Completeness of the 4 Core Reports
The hook asserts that each report fulfills its designated single responsibility:

1. **`01-inventory.md` (System Architecture Inventory):**
   - Must contain the top-level architectural banner (AI inference mode or deterministic fallback).
   - Must contain the comprehensive concept breakdown grouped by category.
   - Must contain the complete `AgentRegistrySummary` markdown table accounting for all 58 canonical agents (`EXECUTED`, `UNSUPPORTED`, `PENDING_IMPLEMENTATION`, `FAILED`).
   - Must embed the telemetry summary block.
2. **`02-gaps.md` (Architectural Gaps & Missing Capabilities):**
   - Must list all concepts with status `missing` or `requires_external_evidence`.
   - Must categorize findings by severity priority (`critical`, `high`, `medium`, `low`).
   - Every gap must include a concrete, actionable `recommendation`.
3. **`03-misconfigurations.md` (Architectural Smells & Misconfigurations):**
   - Must list all concepts with status `misconfigured`.
   - Every finding MUST cite verifiable structural evidence (file path, line number, verbatim snippet $\le 200$ chars).
   - Must state the concrete architectural risk (e.g., "Cache without TTL $\rightarrow$ stale data risk").
4. **`04-remediation.md` (Remediation Roadmap):**
   - Rendered when AI enrichment is available or deterministic remediation rules exist.
   - Must contain structured remediation cards with phased implementation guidance.

### Check 2: Mathematical Reconciliation Invariant
The summary counts reported in `AuditCompleteEvent` must reconcile exactly with the individual decisions written to reports:
$$\text{total\_decisions} = \text{implemented\_count} + \text{missing\_count} + \text{misconfigured\_count} + \text{other\_count}$$
Any mathematical discrepancy between the decision array and the audit event constitutes a critical pipeline error.

### Check 3: Archify JSON IR & Diagram Formatting
- **Requirement:** If architectural diagram generation is enabled, the JSON Intermediate Representation (IR) embedded in report headers or metadata blocks must adhere to the Archify schema specifications.
- **Verification Rule:** Node identifiers, edge relationships, and component boundaries must map to verifiable components discovered in Stage 1 and Stage 2.

### Check 4: Telemetry JSON Consistency (`telemetry.json`)
- **Requirement:** Alongside markdown reports, the pipeline must emit a valid JSON telemetry artifact (`telemetry.json`).
- **Schema Invariants:**
  - Must include `run_id`, `duration_seconds`, `scanners`, `agent_statuses`, and `queue_depth`.
  - Durations must be non-negative floating-point values.
  - Secret values and authentication tokens must be 100% absent (verified against `SECRET_PATTERN`).

### Check 5: Deterministic Offline Reproducibility
- **Requirement:** Running the audit with `--no-ai` against the same target codebase must produce byte-identical markdown reports (excluding timestamps and dynamic run UUIDs).
- **Rule:** The presence or absence of network connectivity or API keys must never alter core decision verdicts or severity priorities.

---

## 4. Report File Permissions & Atomic Writes

To prevent partial reads by external file watchers or concurrent dashboard services:
- Reports are rendered in memory before writing to disk.
- Output files are written UTF-8 encoded with standard user permissions (`0644`).
- If `--isolate-runs` is active, outputs reside in an isolated timestamped directory (`output_dir / run_id`), preventing race conditions across concurrent audits.

---

## 5. Diagnostic & Error Signals

| Anomaly Condition | Hook Response | Telemetry Action |
| :--- | :--- | :--- |
| Report file missing after render stage | Raise `FileNotFoundError` | Pipeline marks stage as failed |
| Telemetry JSON malformed | Re-serialize telemetry tracker | Diagnostic warning logged |
| AI remediation fails | Skip 04-remediation.md; render 01-03 deterministically | Record `AIEnrichmentCompleteEvent.success=False` |
| Evidence snippet missing in misconfiguration | Highlight citation deficiency | Flagged in `telemetry.warnings` |

---

## 6. Related Documentation

- [`README.md`](README.md) — Master hooks architecture and event index.
- [`post-swarm-hook.md`](post-swarm-hook.md) — Preceding swarm completion and merger hook.
- [`../templates/audit-report-template.md`](../templates/audit-report-template.md) — Authoritative template for SDAT audit reports.
- [`../guardrails/anti-hallucination.md`](../guardrails/anti-hallucination.md) — Grounding mandates for report generators.
