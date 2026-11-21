# SDAT End-to-End Audit Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Comprehensive operational and architectural specification of the 6-stage end-to-end SDAT audit lifecycle, detailing data contracts, event transitions, component handoffs, and error recovery policies. |
| **Scope** | `sdat/orchestrator.py::run_audit_pipeline()`, `sdat/cli.py`, `sdat/events.py`, and all pipeline subsystems. |
| **Intended Consumers** | Pipeline integrators, security auditors, platform engineers, and core engine developers. |
| **Source References** | `sdat/orchestrator.py` (lines 165–619), `sdat/events.py`, `sdat/models.py`, `sdat/cli.py`. |
| **Relationships** | Connects [`README.md`](README.md), [`../commands/cli-reference.md`](../commands/cli-reference.md), [`../hooks/pre-scan-hook.md`](../hooks/pre-scan-hook.md), and [`../skills/ast-scanning.md`](../skills/ast-scanning.md). |

---

## 1. Executive Summary & Lifecycle Architecture

The SDAT (NIRĪKṢĀ) audit pipeline operates as a deterministic, multi-stage static analysis and architectural evaluation engine. An audit transforms raw repository source files into objective, immutable Common Evidence Model (CEM) facts, evaluates them against foundational and domain-specific system design rules across a concurrent swarm of specialist agents, and renders verifiable markdown reports and structured machine telemetry.

The end-to-end audit lifecycle executes across six rigorously partitioned stages:

```mermaid
flowchart TD
    S1["Stage 1: Target Discovery & Boundary Validation"] --> S2["Stage 2: Multi-Language AST Scanning"]
    S2 --> S3["Stage 3: Evidence Aggregation & Absence Synthesis"]
    S3 --> S4["Stage 4: Two-Tier Swarm Dispatch & Decision Merging"]
    S4 --> S5["Stage 5: AI Narrative & Remediation Enrichment (Optional)"]
    S5 --> S6["Stage 6: Report Generation & Telemetry Finalization"]
```

Every stage emits strongly-typed immutable events defined in `sdat/events.py`, operates under explicit timeout and memory boundaries, and adheres to strict fail-open guarantees ensuring that pipeline failures in optional layers (such as AI models) never abort the deterministic audit core.

---

## 2. Stage-by-Stage Operational Specification

### Stage 1: Target Discovery & Boundary Validation

- **Component:** `sdat.fs::safe_find_files()`, `sdat.orchestrator::_resolve_target()`
- **Lifecycle Hook:** `HOOK-01:PRE-SCAN` (`.sdat/hooks/pre-scan-hook.md`)
- **Emitted Events:** `TargetValidatedEvent`, `DiscoveryProgressEvent`
- **Responsibilities:**
  1. Canonical path resolution: Resolve target path, verify filesystem existence, and reject filesystem roots (`/` or `C:\`).
  2. Boundary enforcement: Verify target does not cross symlink boundaries outside the repository perimeter.
  3. Pruning & exclusion: Prune vendor, build, and virtual environment directories (`node_modules`, `.venv`, `vendor`, `.git`, `dist`, `target`).
  4. Secret isolation: Identify and exclude secret-bearing files (`.env*`, `id_rsa`, `*.pem`, `*.key`, `secrets.yaml`).
  5. Language file mapping: Filter candidate files against registered language extensions (`.py`, `.ts`, `.js`, `.go`, `.rs`, `.cpp`, `.c`, `.h`, `.php`, `.java`).

### Stage 2: Multi-Language AST Scanning

- **Component:** `sdat.scanners.registry::ScannerRegistry`, language scanners (`sdat/scanners/`)
- **Lifecycle Hook:** `HOOK-02:POST-SCAN` (`.sdat/hooks/post-scan-hook.md`)
- **Emitted Events:** `ScannerStartEvent`, `ScannerCompleteEvent`
- **Responsibilities:**
  1. Scanner instantiation: Activate enabled scanners based on detected file extensions and `SDATConfig.scanners`.
  2. Parse source files: Traverse ASTs using Tree-sitter and native AST parsers across up to 7 programming languages.
  3. Extract observations: Identify imports, function/method calls, class definitions, decorators, and configurations.
  4. CEM transformation: Transform raw syntactic nodes into typed, concept-agnostic `EvidenceFact` objects.
  5. Fact bounding: Enforce snippet character limit ($\le 200$ characters) and calculate `extraction_confidence` (0.0 to 1.0).

### Stage 3: Evidence Aggregation & Absence Synthesis

- **Component:** `sdat.evidence.aggregator::EvidenceAggregator`, `sdat.classifier::classify_project()`
- **Lifecycle Hook:** `HOOK-02:POST-SCAN` boundary
- **Emitted Events:** `EvidenceAggregationEvent`
- **Responsibilities:**
  1. Symbol cross-referencing: Correlate symbol imports to instantiations and call sites across project files.
  2. Architectural absence synthesis: Detect critical absences (e.g. external HTTP calls lacking timeout parameters or retry wrappers, cache write calls lacking TTL) and synthesize synthetic `ABSENT_PATTERN` facts.
  3. Workload classification: Analyze framework markers and AST patterns to classify project workloads (`backend-web`, `blockchain-web3`, `ml-pipeline`, etc.).
  4. Evidence bundling: Index facts by subject and package them into concept-specific bundles for swarm evaluation.

### Stage 4: Two-Tier Swarm Dispatch & Decision Merging

- **Component:** `sdat.swarm.orchestrator::SwarmOrchestrator`, `sdat.swarm.merger::merge_decisions()`
- **Lifecycle Hooks:** `HOOK-03:PRE-SWARM` (`.sdat/hooks/pre-swarm-hook.md`) and `HOOK-04:POST-SWARM` (`.sdat/hooks/post-swarm-hook.md`)
- **Emitted Events:** `SwarmDispatchEvent`, `AgentCompleteEvent`, `AgentFailureEvent`
- **Responsibilities:**
  1. Dispatch plan resolution: Resolve eligible agents from the 58 canonical agents (21 Foundation always-on, 37 Domain classification-driven).
  2. Concurrent evaluation: Execute agents concurrently using a bounded daemon thread pool (`max_workers=4`, `agent_timeout_seconds=30.0`).
  3. Concept smell evaluation: Specialist agents evaluate owned concepts against positive/negative smells and emit structured `Decision` records.
  4. Decision reconciliation: Merger reconciles multi-agent verdicts, preferring the owning agent per KB, resolving conflicts by confidence, and flagging unhandled concepts to fallback agent `F-99`.

### Stage 5: AI Narrative & Remediation Enrichment (Optional)

- **Component:** `sdat.ai.gateway::AIGateway`, `sdat.ai.enrichment::enrich_decisions()`
- **Emitted Events:** `AIEnrichmentStartEvent`, `AIEnrichmentCompleteEvent`
- **Responsibilities:**
  1. Provider readiness check: Check configured provider (Gemini, OpenRouter, Ollama, Anthropic, OpenAI) or detect offline mode.
  2. Grounded payload compilation: Bounded context assembly combining top CRITICAL/HIGH findings and factual AST evidence snippets.
  3. Remediation card generation: Synthesize structured `RemediationItem` cards detailing root cause, architectural impact, step-by-step remediation, and before/after topology diagrams.
  4. Fail-open preservation: Catch network or token errors, log non-fatal warnings in `AuditResult.warnings`, and fall back to deterministic findings without altering any factual evidence.

### Stage 6: Report Generation & Telemetry Finalization

- **Component:** `sdat.renderer.renderer::ReportRenderer`, `sdat.telemetry.tracker::AuditTelemetry`
- **Lifecycle Hook:** `HOOK-05:POST-REPORT` (`.sdat/hooks/post-report-hook.md`)
- **Emitted Events:** `ReportRenderEvent`, `AuditCompleteEvent`
- **Responsibilities:**
  1. Template rendering: Execute Jinja2 templates to generate standard markdown reports:
     - `01-inventory.md`: Implemented architectural patterns and agent status matrix.
     - `02-gaps.md`: Prioritized architectural gaps and external telemetry requirements.
     - `03-misconfigurations.md`: Identified architecture smells, antipatterns, and misconfigurations.
     - `04-remediation.md`: Actionable AI remediation cards and architectural transformation flows.
  2. Machine telemetry output: Serialize `telemetry.json` recording run timestamps, scanner timings, memory deltas, agent statuses, and decision counts.
  3. Final return code: Return exit code 0 on successful audit completion.

---

## 3. Invocation Methods

### Command-Line Interface (CLI)

```bash
# Standard end-to-end audit with default output directory
sdat audit .

# Audit with isolated run directory and specific AI model
sdat audit /path/to/target \
  --output-dir docs/audit \
  --isolate-runs \
  --model qwen/qwen3-coder:free \
  --max-workers 4

# Fully deterministic offline audit (AI completely disabled)
sdat audit . --no-ai --output-dir docs/audit
```

### Python Programmatic API

```python
from pathlib import Path
from sdat.config import SDATConfig
from sdat.orchestrator import run_audit_pipeline

# Configure audit parameters
config = SDATConfig(
    source_path=Path("./my-project"),
    output_dir=Path("./docs/audit"),
    max_workers=4,
    timeout_seconds=30.0,
    ai_provider="none",  # Deterministic offline execution
)

# Execute 6-stage pipeline
result = run_audit_pipeline(config)

print(f"Audit completed: {result.total_decisions} decisions generated")
print(f"Implemented: {len(result.implemented_concepts)}")
print(f"Gaps: {len(result.missing_concepts)}")
print(f"Misconfigurations: {len(result.misconfigured_concepts)}")
```

---

## 4. Pipeline Error Recovery & Resilience Matrix

| Failure Condition | Pipeline Stage | Operational Impact | Mitigation & Recovery |
|:---|:---:|:---|:---|
| Target directory does not exist | Stage 1 | Fatal pre-condition | Abort immediately with exit code 1; emit error diagnostics. |
| Filesystem root specified | Stage 1 | Security boundary violation | Abort immediately; refuse scanning drive roots (`/` or `C:\`). |
| Unrecognized file extensions | Stage 2 | Zero AST facts extracted | Complete scan cleanly; swarm evaluates project with fallback heuristics. |
| Syntax error in target file | Stage 2 | Individual file parse failure | Skip defective file with warning; remaining files parse normally. |
| Swarm agent execution timeout | Stage 4 | Agent exceeds 30.0s budget | Terminate agent thread; assign status `FAILED` in telemetry; fallback to `F-99`. |
| AI API token rate limit or timeout | Stage 5 | AI enrichment failure | Fail-open gracefully; output deterministic reports without remediation cards. |
| Output directory read-only | Stage 6 | Report write failure | Emit warning to stderr; dump structured summary to stdout. |

---

## 5. Verification & Quality Gates

1. **Stage 1 Verification:** `TargetValidatedEvent` confirms clean path bounds and secret file exclusion.
2. **Stage 2 Verification:** `ScannerCompleteEvent` reports non-zero `facts_extracted` for target languages.
3. **Stage 4 Verification:** `AgentCompleteEvent` matches registered descriptors in `AgentRegistry`.
4. **Stage 6 Verification:** All 4 report files (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`) and `telemetry.json` exist in output directory.
5. **Deterministic Invariant:** An offline audit without AI produces byte-identical decision records across runs given identical source inputs and cache settings.
