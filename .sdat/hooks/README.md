# SDAT Declarative Lifecycle Hooks Architecture

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Master architecture overview and catalog of SDAT declarative lifecycle interception points aligned with the 14 strongly typed immutable `AuditEvent` classes in `sdat/events.py`. |
| **Primary Responsibility** | Establish the declarative interception contracts, invariant audit checkpoints, and lifecycle boundary definitions for pipeline extension without dynamic runtime code loading. |
| **Intended Consumers** | Pipeline integrators, security auditors, extension architects, and core maintainers. |
| **Scope** | `sdat/events.py`, `sdat/orchestrator.py`, and all `.sdat/hooks/*.md` specifications. |
| **Source References** | `sdat/events.py` (lines 1–119), `sdat/orchestrator.py` (lines 200–580), `TRD.md` (§6), `SECURITY.md` (Trust Boundaries). |
| **Relationships** | Master index linking to [`pre-scan-hook.md`](pre-scan-hook.md), [`post-scan-hook.md`](post-scan-hook.md), [`pre-swarm-hook.md`](pre-swarm-hook.md), [`post-swarm-hook.md`](post-swarm-hook.md), and [`post-report-hook.md`](post-report-hook.md); referenced by [`../context/system-architecture.md`](../context/system-architecture.md) and [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & The Declarative Hooks Philosophy

SDAT's audit pipeline executes a deterministic, six-stage static analysis workflow. To enable enterprise integration, strict security boundary verification, and comprehensive auditability without compromising the stability or speed of the core engine, SDAT defines a **Declarative Lifecycle Hooks Architecture**.

### 1.1 Declarative Specifications vs Dynamic Runtime Activation
In SDAT Phase 0 (AI Operating System Architecture), all hook definitions under `.sdat/hooks/` are **declarative specifications and audit contracts**. They:
- **Do NOT execute dynamic plugins:** SDAT strictly prohibits arbitrary Python plugin loading, `eval()`, `exec()`, or unverified script execution from user workspaces (`SECURITY.md` Trust Boundary T-1).
- **Define Authoritative Verification Contracts:** Each hook specifies the precise preconditions, invariant assertions, data schema validations, and security postconditions that must hold at that exact lifecycle boundary.
- **Bind Directly to Immutable Audit Events:** The hook specifications map 1:1 with the 14 strongly typed `AuditEvent` frozen dataclasses emitted by `sdat/events.py`.

```mermaid
flowchart TD
    subgraph STAGES["6-Stage Audit Lifecycle (sdat/orchestrator.py)"]
        S1["Stage 1: Discovery & Path Sanitization"]
        S2["Stage 2: Multi-Language AST Scanning"]
        S3["Stage 3: Evidence Aggregation & Correlation"]
        S4["Stage 4: Two-Tier Swarm Dispatch & Merging"]
        S5["Stage 5: AI Enrichment (Optional / Fail-Open)"]
        S6["Stage 6: Report & Telemetry Rendering"]
    end

    subgraph HOOKS["Declarative Lifecycle Hook Specifications (.sdat/hooks/)"]
        H1["pre-scan-hook.md<br/>Path traversal defense & secret exclusion"]
        H2["post-scan-hook.md<br/>Fact extraction audit & parser coverage"]
        H3["pre-swarm-hook.md<br/>Workload classification & dispatch audit"]
        H4["post-swarm-hook.md<br/>Merger resolution & deduplication audit"]
        H5["post-report-hook.md<br/>Report integrity & telemetry schema audit"]
    end

    subgraph EVENTS["Typed Immutable Events (sdat/events.py)"]
        E1["TargetValidatedEvent<br/>DiscoveryProgressEvent"]
        E2["ScannerStartEvent<br/>ScannerCompleteEvent"]
        E3["EvidenceAggregationEvent"]
        E4["SwarmDispatchEvent<br/>AgentStart / Complete / FailureEvent"]
        E5["AIEnrichmentStart / CompleteEvent"]
        E6["ReportRenderEvent<br/>AuditCompleteEvent"]
    end

    S1 -.->|Emits| E1
    E1 ==>|Interception Point| H1
    S2 -.->|Emits| E2
    S3 -.->|Emits| E3
    E2 & E3 ==>|Interception Point| H2
    S4 -.->|Emits| E4
    E4 ==>|Pre-Dispatch Check| H3
    E4 ==>|Post-Merger Check| H4
    S5 -.->|Emits| E5
    S6 -.->|Emits| E6
    E6 ==>|Interception Point| H5
```

---

## 2. Event Model Foundation (`sdat/events.py`)

All hooks anchor to the 14 strongly typed, immutable event dataclasses defined in `sdat/events.py`. Every event is a `frozen=True` dataclass, ensuring that subscribers and interceptors cannot mutate pipeline state:

| # | Event Class | Emitted During | Key Payload Attributes |
| :---: | :--- | :--- | :--- |
| 1 | `TargetValidatedEvent` | Stage 1 (Discovery) | `target_root: str`, `target_name: str`, `is_submodule_detected: bool` |
| 2 | `DiscoveryProgressEvent` | Stage 1 (Discovery) | `scanners_enabled: tuple[str, ...]`, `eligible_files: int`, `excluded_files: int` |
| 3 | `ScannerStartEvent` | Stage 2 (Scanning) | `language: str`, `files_to_scan: int` |
| 4 | `ScannerCompleteEvent` | Stage 2 (Scanning) | `language: str`, `files_scanned: int`, `facts_extracted: int`, `duration_ms: float` |
| 5 | `EvidenceAggregationEvent` | Stage 3 (Aggregation) | `total_raw_facts: int`, `correlated_facts: int`, `bundles_created: int` |
| 6 | `SwarmDispatchEvent` | Stage 4 (Swarm) | `active_agents: tuple[str, ...]`, `max_workers: int` |
| 7 | `AgentStartEvent` | Stage 4 (Swarm) | `agent_id: str`, `agent_name: str` |
| 8 | `AgentCompleteEvent` | Stage 4 (Swarm) | `agent_id: str`, `agent_name: str`, `decisions_count: int`, `duration_ms: float` |
| 9 | `AgentRetryEvent` | Stage 4 (Swarm) | `agent_id: str`, `attempt: int`, `max_retries: int`, `error: str` |
| 10 | `AgentFailureEvent` | Stage 4 (Swarm) | `agent_id: str`, `error: str` |
| 11 | `AIEnrichmentStartEvent` | Stage 5 (Enrichment) | `provider: str`, `model: str`, `is_enabled: bool` |
| 12 | `AIEnrichmentCompleteEvent` | Stage 5 (Enrichment) | `provider: str`, `model: str`, `success: bool`, `remediations_count: int`, `duration_seconds: float` |
| 13 | `ReportRenderEvent` | Stage 6 (Reporting) | `report_name: str`, `file_path: str` |
| 14 | `AuditCompleteEvent` | Stage 6 (Reporting) | `total_decisions: int`, `implemented_count: int`, `missing_count: int`, `misconfigured_count: int`, `duration_seconds: float` |

---

## 3. Master Hook Inventory

The `.sdat/hooks/` directory defines five specialized lifecycle specifications:

### 3.1 [`pre-scan-hook.md`](pre-scan-hook.md) — Workspace Validation & Boundary Defense
- **Interception Boundary:** Stage 1 entry, intercepting `TargetValidatedEvent` and `DiscoveryProgressEvent`.
- **Primary Invariants:**
  - Validates that target path exists and is an accessible directory.
  - Denies operating system root directories (`/` or `C:\`).
  - Detects and neutralizes escaping symlinks and path traversal attempts.
  - Enforces mandatory exclusion of secret files (`.env`, `id_rsa`, `.pem`, `.key`) and vendor directories (`node_modules`, `vendor`, `.venv`).

### 3.2 [`post-scan-hook.md`](post-scan-hook.md) — Fact Extraction & Parser Coverage Audit
- **Interception Boundary:** Stage 2 & 3 boundary, intercepting `ScannerCompleteEvent` and `EvidenceAggregationEvent`.
- **Primary Invariants:**
  - Audits extracted fact counts across all activated language scanners.
  - Asserts that all extracted facts adhere to the strongly typed `EvidenceFact` schema.
  - Verifies snippet extraction bounds ($\le 200$ characters, verbatim code extract).
  - Validates content cache hit ratios and AST parser error rates.

### 3.3 [`pre-swarm-hook.md`](pre-swarm-hook.md) — Workload Classification & Dispatch Audit
- **Interception Boundary:** Stage 4 entry, intercepting `SwarmDispatchEvent`.
- **Primary Invariants:**
  - Validates the deterministic `ProjectProfile` workload classification.
  - Audits the planned dispatch list against registered agents in `AgentRegistry`.
  - Asserts that ineligible domain agents are marked `UNSUPPORTED` rather than silently executed.
  - Asserts that unclassified workloads (`unknown`) fall back safely to Foundation agents (`F-01`..`F-20`).

### 3.4 [`post-swarm-hook.md`](post-swarm-hook.md) — Decision Merger & Deduplication Audit
- **Interception Boundary:** Stage 4 exit, intercepting `AgentCompleteEvent` and `AgentFailureEvent`.
- **Primary Invariants:**
  - Audits the merged decision set returned by `sdat.swarm.merger.merge_decisions()`.
  - Asserts strict deduplication: exactly one authoritative `Decision` per `concept_id`.
  - Inspects conflict warning notices generated during confidence tie-breaking.
  - Asserts that any failed agent has a transparent fallback decision envelope with `UNKNOWN` status.

### 3.5 [`post-report-hook.md`](post-report-hook.md) — Report Artifact & Telemetry Integrity Audit
- **Interception Boundary:** Stage 6 exit, intercepting `ReportRenderEvent` and `AuditCompleteEvent`.
- **Primary Invariants:**
  - Validates the structural completeness and schema compliance of all 4 generated reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`).
  - Audits Archify JSON IR formatting and architecture diagram data structures.
  - Validates `telemetry.json` schema and metrics consistency against `AuditCompleteEvent`.

---

## 4. Hook Consumer & Execution Guidelines

Organizations integrating SDAT into automated security pipelines or extending SDAT's verification layer should consume these specifications as follows:

1. **Static Conformance Checking:** CI pipelines can inspect audit telemetry against these hook specifications to verify that scanners and agents operated within safe invariants.
2. **Deterministic Custom Observers:** Extension developers implementing custom callbacks (`AuditEventCallback`) can register non-mutating listeners in `run_audit_pipeline(event_callback=...)`.
3. **No Dynamic Monkey-Patching:** External scripts must never monkey-patch internal SDAT functions or inject runtime bytecode into the scan path.

---

## 5. Related Documentation

- [`pre-scan-hook.md`](pre-scan-hook.md) — Workspace validation and path boundary specification.
- [`post-scan-hook.md`](post-scan-hook.md) — Scanner extraction and evidence aggregation specification.
- [`pre-swarm-hook.md`](pre-swarm-hook.md) — Workload classification and dispatch planning specification.
- [`post-swarm-hook.md`](post-swarm-hook.md) — Decision merger and deduplication specification.
- [`post-report-hook.md`](post-report-hook.md) — Report artifact and telemetry integrity specification.
- [`../context/system-architecture.md`](../context/system-architecture.md) — End-to-end SDAT system architecture.
