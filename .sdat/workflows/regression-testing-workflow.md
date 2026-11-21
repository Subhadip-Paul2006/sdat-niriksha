# SDAT Architectural Regression Testing Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Comprehensive operational guide and quality assurance procedure for executing regression prevention protocols, verifying pytest 679 test collection isolation, and executing the 4-tier E2E test runner. |
| **Scope** | `tests/`, `tests/e2e/`, `tests/e2e_runner.py`, `scripts/e2e_runner.py`, `TEST_INFRA.md`. |
| **Intended Consumers** | Core maintainers, QA engineers, CI/CD pipeline administrators, release managers. |
| **Source References** | `TEST_INFRA.md`, `tests/e2e/framework.py`, `pyproject.toml`, `tests/e2e_runner.py`. |
| **Relationships** | Coordinates with [`release-workflow.md`](release-workflow.md), [`../commands/testing-commands.md`](../commands/testing-commands.md), and [`../guardrails/git-push-restriction.md`](../guardrails/git-push-restriction.md). |

---

## 1. Executive Summary & Verification Architecture

Architectural regression prevention in SDAT ensures that enhancements to scanners, agents, and documentation never degrade the accuracy, isolation, or performance of the core static analysis engine. SDAT enforces a dual-test hierarchy:

1. **Deterministic Pytest Unit & Subsystem Suite:** Exactly **679 tests** collected in `tests/` asserting scanner AST parsing, aggregator correlation, agent prompt validity, merger resolution, and renderer formatting.
2. **Standalone 4-Tier E2E Verification Runner:** **147 tests** executed via `tests/e2e_runner.py` or `scripts/e2e_runner.py` enforcing contract schemas, negative boundary conditions, link integrity, and acceptance criteria.

```mermaid
flowchart TD
    GATE1["Gate 1: Git Working Tree Cleanliness (0 modified tracked files)"] --> GATE2["Gate 2: SHA-256 Manifest Parity (579 inventory / 930 doc hashes)"]
    GATE2 --> GATE3["Gate 3: Pytest Collection Isolation (Exactly 679 tests)"]
    GATE3 --> GATE4["Gate 4: 4-Tier E2E Runner Execution (Tiers 1 to 4)"]
    GATE4 --> GATE5["Gate 5: Full Pytest Execution (679 passed, 0 failed, 0 skipped)"]
```

---

## 2. The 5 Regression Prevention Gates

### Gate 1: Git Working Tree Cleanliness

Before running tests, verify that the working tree contains zero modifications to existing tracked files:

```bash
# Verify active branch
git branch --show-current  # Must output: feature/sdat-ai-operating-system

# Verify 0 modified tracked files and 0 deleted tracked files
git diff --name-status HEAD
# Expected output: completely empty (0 lines)
```

Any modification to tracked files without explicit authorization violates release policy and fails Tier 2 git boundary tests.

### Gate 2: SHA-256 Manifest Verification

The repository enforces cryptographic baseline parity against two manifest files:
- `baseline_inventory.json`: Records SHA-256 hashes of all 579 tracked codebase files.
- `baseline_doc_hashes.json`: Records SHA-256 hashes of all 930 documentation and configuration files.

Run the manifest verification tests:
```bash
python tests/e2e_runner.py --tier 4 --fast --verbose
```

### Gate 3: Pytest Collection Isolation Invariant

The fundamental testing invariant of SDAT is that standard `pytest` collection must yield **exactly 679 tests**:
- In `pyproject.toml`, pytest is configured with `python_files = ["test_*.py"]`.
- All Phase 0 E2E verification files reside under `tests/e2e/` and use non-`test_` prefixes (`tier1_coverage.py`, `tier2_boundary.py`, `tier3_link_integrity.py`, `tier4_acceptance.py`, `framework.py`).
- This deliberate naming convention prevents pytest from accidentally discovering E2E tests, ensuring the unit test count remains strictly at 679.

Execute the collection isolation verification:
```bash
python -m pytest --collect-only -q
# Expected terminal output:
# ...
# 679 tests collected in 1.XXs
```

If the count differs from 679, investigate immediately:
- If $>679$: An E2E file or helper was named with a `test_` prefix or placed in an indexed path.
- If $<679$: An existing unit test file was moved, renamed, or deleted.

### Gate 4: Standalone 4-Tier E2E Runner Execution

Execute the standalone E2E runner across all 4 tiers:

```bash
# Run all tiers in fast mode (skips 8-minute full pytest execution)
python tests/e2e_runner.py --verbose --fast

# Or run specific tiers individually:
python tests/e2e_runner.py --tier 1 --verbose  # Feature Coverage (>=60 passing)
python tests/e2e_runner.py --tier 2 --verbose  # Boundary & Negative (>=60 passing)
python tests/e2e_runner.py --tier 3 --verbose  # Link Integrity & Pairwise (>=15 passing)
python tests/e2e_runner.py --tier 4 --verbose --fast  # Acceptance & Manifests (>=5 passing)
```

#### E2E Tier Threshold Matrix

| Tier | Focus Area | Tests Registered | Minimum Passing Threshold | Critical Assertions |
|:---:|:---|:---:|:---:|:---|
| Tier 1 | Feature Coverage | 65 | $\ge 60$ | Verifies existence and structure of all 11 `.sdat/` directories, templates, commands, workflows, and skills. |
| Tier 2 | Boundary & Negative | 60 | $\ge 60$ | Enforces 0-byte bans, $\ge 500$-byte file sizes, lowercase-hyphenated names, metadata tables (`Purpose`, `Scope`), and negative agent lookups. |
| Tier 3 | Link & Cross-Feature Integrity | 15 | $\ge 15$ | Validates internal markdown links and anchor slugs; verifies 7 pairwise subsystem interfaces. |
| Tier 4 | Real-World Acceptance | 7 | $\ge 5$ | Verifies SHA-256 manifests, git cleanliness, 58 canonical agents in registry, and report structure. |

### Gate 5: Full Pytest Execution

Run the complete deterministic test suite:

```bash
python -m pytest tests/ -q --tb=short
```

Expected output:
```
679 passed in ~492s
```

All 679 tests must pass with 0 failures, 0 errors, and 0 skipped tests.

---

## 3. Failure Triage & Remediation Procedures

| Failure Symptom | Probable Cause | Diagnostic Command | Remediation Action |
|:---|:---|:---|:---|
| Pytest collected count $\neq 679$ | File named `test_*.py` created in `tests/e2e/` or test removed | `python -m pytest --collect-only` | Rename E2E file to remove `test_` prefix, or restore missing unit test. |
| `Tier 2 - test_metadata_table_required_keys_present` fails | File missing `Purpose` or `Scope` in metadata table | `python tests/e2e_runner.py --tier 2` | Add missing keys to the `| Metadata | Details |` table. |
| `Tier 3 - test_active_markdown_links_resolution` fails | Broken relative link or non-existent `#anchor` slug | `python tests/e2e_runner.py --tier 3` | Fix relative link target or align heading anchor slug. |
| `Tier 2 - test_git_zero_modified_tracked_files` fails | Tracked file was edited | `git diff --name-status HEAD` | Revert modifications to tracked files via `git checkout -- <file>`. |

---

## 4. CI/CD Automated Quality Gate Pipeline

SDAT incorporates these checks into its automated pull request qualification pipeline:

```yaml
# Continuous Integration Regression Gate
name: Regression Verification

on: [push, pull_request]

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - name: Verify Pytest 679 Baseline
        run: |
          count=$(python -m pytest --collect-only -q | grep -oE '[0-9]+ tests collected' | awk '{print $1}')
          test "$count" = "679"
      - name: Run E2E Test Suite
        run: python scripts/e2e_runner.py --verbose --fast
```
