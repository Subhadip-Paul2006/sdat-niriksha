# SDAT Testing & Verification Runbook

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.1.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative testing runbook documenting execution of the unit test suite, baseline pytest collection isolation, and the standalone 4-tier E2E test runner. |
| **Scope** | `tests/`, `tests/e2e/`, `tests/e2e_runner.py`, `scripts/e2e_runner.py`, `pyproject.toml`, and CI test workflows. |
| **Intended Consumers** | Core developers, QA engineers, CI/CD automated runners, compliance auditors. |
| **Source References** | `TEST_INFRA.md`, `tests/e2e/framework.py`, `pyproject.toml` lines 79–85. |
| **Relationships** | Referenced by [`.sdat/workflows/regression-testing-workflow.md`](../workflows/regression-testing-workflow.md); aligns with [`.sdat/instructions/development-principles.md`](../instructions/development-principles.md). |

---

## 1. Pytest Baseline & Isolation Invariants

The SDAT test architecture enforces a strict physical separation between standard unit/integration tests and the standalone Phase 0 E2E verification suite.

### Authoritative Baseline Manifest Invariant
- **Authoritative Inventory:** The version-controlled baseline manifest at `tests/e2e/baseline/baseline_manifest.json` is the authoritative test and file inventory for SDAT v1.2.
- **Zero Collision Guarantee:** In `pyproject.toml`, pytest is configured strictly to collect files matching `python_files = ["test_*.py"]`:
  ```toml
  [tool.pytest.ini_options]
  testpaths = ["tests"]
  pythonpath = ["."]
  python_files = ["test_*.py"]
  python_classes = ["Test*"]
  python_functions = ["test_*"]
  ```
- **Isolation Design:** All E2E test modules in `tests/e2e/` omit the `test_` prefix:
  - `tests/e2e/framework.py`
  - `tests/e2e/tier1_coverage.py`
  - `tests/e2e/tier2_boundary.py`
  - `tests/e2e/tier3_link_integrity.py`
  - `tests/e2e/tier4_acceptance.py`
  - `tests/e2e_runner.py` / `scripts/e2e_runner.py`
- Because none of these files begin with `test_`, standard `pytest` never discovers them, ensuring E2E tests remain isolated from unit/integration test collection while `tests/e2e/baseline/baseline_manifest.json` tracks the baseline test inventory.

---

## 2. Standard Test Execution Commands

### Fast Collection Check (Verifies Baseline Isolation)
```bash
python -m pytest --collect-only -q
```
*Expected Behavior:*
Collected test files must match `tests/**/test_*.py` with zero `tests/e2e/` collisions and meet or exceed the baseline test count recorded in `tests/e2e/baseline/baseline_manifest.json`.

### Full Unit & Integration Test Suite
```bash
python -m pytest tests/ -q --tb=short
```
*Expected Result:*
All collected tests pass (`0 failed, 0 skipped`, governed by `SDAT_E2E_FULL_PYTEST_TIMEOUT_SECONDS`, default `2400`s).

### Targeted Subsystem Unit Tests
To run specific subsystems rapidly during development:

```bash
# AST Scanners Suite (Tree-sitter, language extractors)
python -m pytest tests/test_scanners.py -v

# Common Evidence Model & Aggregator Suite
python -m pytest tests/test_evidence.py -v

# Swarm Orchestrator & Merger Suite
python -m pytest tests/test_swarm.py tests/test_merger.py -v

# AI Gateway & Offline Fallback Suite
python -m pytest tests/test_ai_gateway.py tests/test_ai_enrichment.py -v

# CLI Subcommands & Onboarding Wizard Suite
python -m pytest tests/test_cli.py tests/test_wizard.py -v

# Performance Traversal & Concurrency Benchmark
python -m pytest tests/performance/test_phase_c_concurrency_and_traversal.py -v
```

---

## 3. Standalone 4-Tier E2E Verification Runner

The Phase 0 operating system verification suite runs independently via `tests/e2e_runner.py` (or `scripts/e2e_runner.py`).

### Runner Command Line Syntax
```bash
python tests/e2e_runner.py [--tier {1,2,3,4,all}] [--verbose] [--fast] [--strict] [--milestone {2,3,4,5,6}]
```

### Tier Breakdown & Minimum Thresholds
- **Tier 1 (Feature Coverage):** 65 tests (threshold: $\ge 60$). Asserts existence and core syntax of all operating system assets.
- **Tier 2 (Boundary & Negative Robustness):** 60 tests (threshold: $\ge 60$). Asserts size bounds ($\ge 500$ bytes for `.md`, $\ge 100$ bytes for templates), lowercase hyphenated naming, metadata tables, and negative inputs.
- **Tier 3 (Cross-Feature Link Integrity):** 15 tests (threshold: $\ge 15$). Verifies pairwise cross-references and validates internal heading anchor slugs.
- **Tier 4 (Real-World Acceptance):** 7 tests (threshold: $\ge 5$). Verifies cryptographic SHA-256 manifests, clean git working tree, 58 canonical agents, and `report.md` Sections A through J.
- **Total Registered:** 147 tests across all 4 tiers (minimum acceptance threshold: $\ge 140$).

### Recommended E2E Commands

```bash
# 1. Fast Full E2E Verification (Recommended during active development)
# Runs all 4 tiers while skipping the 8-minute redundant full pytest execution:
python tests/e2e_runner.py --all --fast

# 2. Detailed Verbose Tier 1 Run
python tests/e2e_runner.py --tier 1 --verbose

# 3. Detailed Verbose Tier 2 Run
python tests/e2e_runner.py --tier 2 --verbose

# 4. Detailed Verbose Tier 3 Run
python tests/e2e_runner.py --tier 3 --verbose

# 5. Fast Tier 4 Acceptance Run
python tests/e2e_runner.py --tier 4 --fast --verbose

# 6. Strict Full Pre-Release Gate (Runs all tests including full 8-minute pytest pass)
python tests/e2e_runner.py --all --strict --verbose
```

---

## 4. CI/CD Quality Gating Rules

Before merging any pull request or cutting a release:
1. `python -m pytest --collect-only -q` MUST collect all baseline test files recorded in `tests/e2e/baseline/baseline_manifest.json` with zero `tests/e2e/` collisions.
2. `python -m pytest tests/ -q` MUST achieve 100% pass rate (0 failures, 0 errors, 0 skips).
3. `python tests/e2e_runner.py --all --fast` MUST pass 100% across all tiers without skips.
