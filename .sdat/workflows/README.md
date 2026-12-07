# SDAT Audit Workflows — `.sdat/workflows/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define canonical end-to-end workflow specifications for the most common SDAT usage patterns: single-project audits, CI/CD integration, batch multi-project audits, and AI-augmented audits. These are documentation-only specifications that do not modify any runtime behavior. |
| **Primary Responsibility** | Provide reproducible, step-by-step workflow blueprints grounded in actual SDAT pipeline phases, with explicit pre-conditions, post-conditions, and failure handling for each step. |
| **Intended Consumers** | CI/CD pipeline engineers, security engineers, platform teams, developers. |
| **Scope** | `sdat/cli.py`, `sdat/orchestrator.py::run_audit_pipeline()`, `scripts/e2e_runner.py`. |
| **Source References** | `sdat/orchestrator.py` (lines 165–619), `sdat/cli.py` (lines 1–724), `scripts/e2e_runner.py`. |

> [!IMPORTANT]
> These are **read-only workflow specifications**. They document recommended usage patterns. No content here activates or modifies any runtime behavior.

---

## Workflow W-01: Standard Single-Project Audit

The canonical workflow for auditing a single codebase.

### Pre-conditions

- SDAT installed (`pip install sdat` or development install)
- Target project directory accessible
- Python 3.11+ in PATH

### Steps

```
Step 1: Validate target
  sdat audit <target_path> --no-ai  # Dry-run without AI to verify setup
  Expected: AuditCompleteEvent emitted with total_decisions > 0

Step 2: Full audit with AI enrichment
  sdat audit <target_path> \
    --output-dir docs/audit \
    --max-workers 8 \
    --model qwen/qwen3-coder:free

Step 3: Review outputs
  docs/audit/01-inventory.md   — Scan for CRITICAL/HIGH priority decisions
  docs/audit/02-gaps.md        — Prioritize missing concepts
  docs/audit/03-misconfigurations.md — Review misconfigured items
  docs/audit/04-remediation.md — Apply AI remediation guidance
  docs/audit/telemetry.json    — Verify scanner coverage and agent statuses
```

### Post-conditions

- All 4 report files exist in `output_dir`
- `telemetry.json` schema-valid with `executed_count` ≥ 1
- `AuditResult.warnings` reviewed; no CRITICAL findings suppressed

### Failure Handling

| Failure | Recovery |
|:---|:---|
| `PermissionError: Target path too broad` | Use specific project subdirectory, not filesystem root |
| Scanner extracts 0 facts | Verify target has recognized file extensions (.py, .ts, .go, etc.) |
| All agents PENDING_IMPLEMENTATION | Verify `sdat/resources/config/agents/` directory accessible |
| AI enrichment fails | Add `--no-ai` flag; deterministic audit still completes |

---

## Workflow W-02: CI/CD Integration

Integrating SDAT into automated CI pipelines for continuous system-design monitoring.

### GitHub Actions Example

```yaml
# .github/workflows/sdat-audit.yml
name: SDAT System Design Audit

on:
  pull_request:
    branches: [main, develop]
  schedule:
    - cron: '0 2 * * 1'  # Weekly Monday 2am UTC

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.13'

      - name: Install SDAT
        run: pip install sdat

      - name: Run SDAT Audit
        env:
          OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}
        run: |
          sdat audit . \
            --output-dir docs/audit \
            --max-workers 4 \
            --isolate-runs

      - name: Upload Audit Reports
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: sdat-audit-reports
          path: docs/audit/
```

### Pre-conditions

- `OPENROUTER_API_KEY` secret configured in repository settings
- Project has recognized source files

### Telemetry Gate (Optional)

Parse `telemetry.json` to enforce quality gates:

```python
# scripts/check_audit_gate.py
import json, sys

with open("docs/audit/telemetry.json") as f:
    t = json.load(f)

# Example gate: require at least 5 agents executed
if t["agent_statuses"]["executed_count"] < 5:
    print("GATE FAIL: Fewer than 5 agents executed")
    sys.exit(1)

print(f"Gate passed: {t['agent_statuses']['executed_count']} agents executed")
sys.exit(0)
```

---

## Workflow W-03: Batch Multi-Project Audit

Auditing multiple projects in a monorepo or project portfolio.

### Pre-conditions

- Each project is a distinct directory under a common root
- SDAT installed in a shared Python environment

### Steps

```python
# scripts/batch_audit.py (documentation example — do not activate)
from pathlib import Path
from sdat.orchestrator import run_audit_pipeline

projects = [
    Path("services/api-gateway"),
    Path("services/auth-service"),
    Path("services/payments"),
    Path("frontend/app"),
]

for project in projects:
    result = run_audit_pipeline(
        target_root=project,
        output_dir=f"docs/audit/{project.name}",
        max_workers=4,
        enable_ai=False,  # Deterministic-only for batch speed
        isolate_runs=True,
    )
    print(f"{project.name}: {result.total_decisions} decisions, "
          f"{result.missing_count} missing, {result.misconfigured_count} misconfig")
```

### Output Structure

```
docs/audit/
├── api-gateway/
│   ├── 01-inventory.md
│   ├── 02-gaps.md
│   └── telemetry.json
├── auth-service/
│   └── ...
└── payments/
    └── ...
```

---

## Workflow W-04: AI-Augmented Deep Audit

Full audit with AI reasoning, research context, and remediation guidance.

### Pre-conditions

- AI provider configured (`sdat setup` completed)
- API key set in environment or config
- Network access to AI provider endpoint

### Steps

```
Step 1: Configure provider
  sdat setup
  # Follow interactive prompts; select OpenRouter + qwen3-coder:free

Step 2: Verify provider readiness
  sdat providers
  # Confirm: ✓ Ready for selected provider

Step 3: Run full AI-augmented audit
  sdat audit <target_path> \
    --output-dir docs/audit \
    --model qwen/qwen3-coder:free \
    --max-workers 8

Step 4: Review AI remediation
  docs/audit/04-remediation.md   — AI-generated code fixes and guidance
  docs/audit/01-inventory.md     — AI executive summary banner at top
```

### AI Enrichment Failure Recovery

SDAT's AI enrichment is fail-open (`sdat/orchestrator.py` lines 437–501). If the AI call fails:
1. `AuditResult.warnings` receives `"AI enrichment warning: <error>"`
2. `04-remediation.md` is not generated
3. The deterministic audit result is fully intact
4. `telemetry.json` records `success: false` for AI enrichment

---

## Workflow W-05: Custom Event Observer Integration

Integrating a custom event observer for real-time audit monitoring (e.g., sending progress to Slack or a monitoring dashboard).

### Pattern

```python
# example_observer.py (documentation-only; do not activate)
from sdat.orchestrator import run_audit_pipeline
from sdat.events import (
    AgentCompleteEvent, AuditCompleteEvent,
    ScannerCompleteEvent, AIEnrichmentCompleteEvent
)

def my_observer(event):
    if isinstance(event, ScannerCompleteEvent):
        print(f"Scanner {event.language}: {event.facts_extracted} facts extracted")
    elif isinstance(event, AgentCompleteEvent):
        print(f"Agent {event.agent_id}: {event.decisions_count} decisions in {event.duration_ms:.0f}ms")
    elif isinstance(event, AuditCompleteEvent):
        print(f"Audit complete: {event.total_decisions} decisions in {event.duration_seconds:.1f}s")
        # Send to monitoring dashboard here

result = run_audit_pipeline(
    target_root="/path/to/project",
    output_dir="docs/audit",
    event_callback=my_observer,
)
```

### Observer Contract

- **Non-mutating:** Observer callbacks MUST NOT modify `project_context`, `evidence_facts`, or any pipeline state.
- **Non-blocking:** Callbacks must return quickly; heavy work should be async or offloaded.
- **Fail-safe:** Exceptions in callbacks are silently suppressed by the orchestrator (`try/except` guards in `sdat/orchestrator.py` lines 210–238).

---

## Workflow W-06: E2E Test Workflow

Running the SDAT end-to-end test suite (documented in `TEST_INFRA.md`).

### Pre-conditions

- Python 3.11+ with pytest installed
- Working directory: `D:\sdat`

### Steps

```
Step 1: Run standard pytest suite
  pytest D:\sdat -x -q

Step 2: Run E2E tests
  python scripts/e2e_runner.py

Step 3: Run tier boundary tests
  pytest tests/e2e/tier2_boundary.py -v

Step 4: Run link integrity tests
  pytest tests/e2e/tier3_link_integrity.py -v
```

### Expected Outcomes

- All 679+ unit tests pass (baseline from M1 verification)
- E2E tests confirm pipeline produces valid `AuditResult` with `total_decisions > 0`
- Tier boundary tests confirm domain agents are correctly scoped to workload types
- Link integrity tests confirm all inter-document references in `.sdat/` resolve

---

## Related Documentation

- [`../commands/README.md`](../commands/README.md) — CLI command reference.
- [`../skills/`](../skills/) — Specialist skill specifications.
- `sdat/orchestrator.py` — Pipeline runtime source.
- `TEST_INFRA.md` — E2E test infrastructure specification.
