# SDAT / NIRĪKṢĀ Phase 0 — Comprehensive Test Infrastructure Index (TEST_INFRA.md)

| Metadata | Details |
|---|---|
| **Document Version** | 1.0.0 |
| **System Codename** | SDAT / NIRĪKṢĀ Phase 0 |
| **Purpose** | Authoritative Test Infrastructure Specification, 4-Tier Methodology & Runner Index |
| **Primary Responsibility** | End-to-End Test Verification, Regression Invariants & Baseline Preservation |
| **Intended Consumers** | Core Developers, QA Engineers, Swarm Orchestrators, CI/CD Automation |
| **Scope** | Standalone E2E Test Suite (`tests/e2e/`), Runner CLI (`tests/e2e_runner.py`), Baseline Pytest Suite |
| **Source References** | `ORIGINAL_REQUEST.md`, `PROJECT.md`, `AGENTS.md`, `pyproject.toml`, `sdat/swarm/registry.py` |
| **Relationships** | Verifies `.sdat/` 11-directory architecture, `SDAT_AI.md`, and 58 canonical swarm agents |

---

## 1. Test Philosophy & Guiding Axioms

SDAT (System Design Audit Tool) / NIRĪKṢĀ operates as an autonomous, deterministic architectural auditor. Its testing infrastructure is constructed upon five non-negotiable principles:

1. **Guiding Axiom: "Names are clues. Behavior is evidence."**  
   Files, classes, comments, or functions claiming architectural patterns (e.g. `cache_service.py` or `def retry_payment()`) are treated as weak hints. Tests and scanners must verify concrete behavioral evidence (AST facts, configurations, call graphs, backoff strategies).

2. **Deterministic Core Independence**  
   The core audit engine (parsers, scanners, knowledge packs, rule evaluators, swarm merger, and deterministic Markdown reports) must execute 100% offline without requiring any AI provider, API key, or network connection.

3. **AI as an Optional Plain-Language Enhancement**  
   The AI Layer is strictly an optional explanatory and remediation proposal tier. The test suite guarantees that when AI is disabled (`--no-ai`) or unavailable, the core audit completes deterministically with zero errors.

4. **Read-Only Target Safety & Zero Code Modification**  
   SDAT inspects target projects in read-only mode. The test infrastructure verifies that no tracked repository files are deleted, modified, truncated, or reformatted, and that git working tree integrity is strictly preserved.

5. **Zero False-PASS Guarantee**  
   No facade tests, stub assertions, or tautological checks are permitted. Every test asserts concrete structural properties, schema validations, cryptographic hashes, or runtime behaviors.

---

## 2. 4-Tier Testing Methodology

The SDAT Phase 0 test architecture is partitioned into four distinct tiers:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                    SDAT Phase 0 — 4-Tier Test Suite                          │
└──────────────────────────────────────┬───────────────────────────────────────┘
                                       │
      ┌─────────────────┬──────────────┴───┬─────────────────┐
      ▼                 ▼                  ▼                 ▼
 ┌──────────┐     ┌──────────┐       ┌──────────┐      ┌──────────┐
 │  Tier 1  │     │  Tier 2  │       │  Tier 3  │      │  Tier 4  │
 │ Feature  │     │ Boundary │       │   Link   │      │ Real-World│
 │ Coverage │     │& Negative│       │Integrity │      │Acceptance│
 │(65 tests)│     │(60 tests)│       │(15 tests)│      │ (7 tests)│
 └──────────┘     └──────────┘       └──────────┘      └──────────┘
```

### Tier 1: Feature Coverage (Threshold: $\ge 60$, Planned: 65 tests)
- **Module**: `tests/e2e/tier1_coverage.py`
- **Objective**: Comprehensive feature-level verification across all 13 architectural components:
  1. Root Navigation (`SDAT_AI.md`) — 5 tests
  2. Core Instructions (`.sdat/instructions/`) — 5 tests
  3. System Guardrails (`.sdat/guardrails/`) — 5 tests
  4. Architectural Context (`.sdat/context/`) — 5 tests
  5. Swarm Architecture (`.sdat/swarm/`) — 5 tests
  6. Lifecycle Hooks (`.sdat/hooks/`) — 5 tests
  7. Agent Catalog & 58 Canonical Agents (`.sdat/agents/`) — 5 tests
  8. Subagents Architecture (`.sdat/subagents/`) — 5 tests
  9. Templates & Schemas (`.sdat/templates/`) — 5 tests
  10. Operational Commands (`.sdat/commands/`) — 5 tests
  11. Standardized Workflows (`.sdat/workflows/`) — 5 tests
  12. Modular Skills (`.sdat/skills/`) — 5 tests
  13. Final Implementation Report (`.sdat/report.md`) — 5 tests

### Tier 2: Boundary, Corner Cases & Negative Robustness (Threshold: $\ge 60$, Planned: 60 tests)
- **Module**: `tests/e2e/tier2_boundary.py`
- **Objective**: Systemic stress-testing of git state invariants, file conventions, empty/whitespace detection, and malformed input handling:
  - **Category 1**: Git Repository State & Branch Boundary Invariants (10 tests)
  - **Category 2**: Empty, Whitespace & Minimum Content Boundaries (12 tests)
  - **Category 3**: Metadata Headers & Required Section Headings Integrity (12 tests)
  - **Category 4**: Negative Tests & Corrupted Path Robustness (16 tests)
  - **Category 5**: Path Normalization, Case Sensitivity & File Conventions (10 tests)

### Tier 3: Cross-Feature Link Integrity & Pairwise Combinations (Threshold: $\ge 15$, Planned: 15 tests)
- **Module**: `tests/e2e/tier3_link_integrity.py`
- **Objective**: End-to-end integration and navigation graph validation:
  - **Category 1**: Markdown Link & Anchor Integrity Validator (8 tests)  
    GFM slugification conformance, duplicate heading disambiguation (`-1`, `-2`), HTML anchor tag extraction, fenced code block exclusion, and active relative path resolution.
  - **Category 2**: Pairwise Combinatorial Subsystem Interfaces (7 tests)  
    `Navigation x Instructions`, `Instructions x Guardrails`, `Swarm x Hooks`, `Agents x Registry`, `Commands x Workflows`, `Workflows x Skills`, `Templates x Schemas`.

### Tier 4: Real-World Acceptance Scenarios (Threshold: $\ge 5$, Planned: 7 tests)
- **Module**: `tests/e2e/tier4_acceptance.py`
- **Objective**: Final acceptance certification against external cryptographic ground truths:
  1. `test_baseline_inventory_sha256`: Bit-for-bit SHA-256 match for all 579 git-tracked files.
  2. `test_baseline_doc_hashes_sha256`: Bit-for-bit SHA-256 match for all 930 doc and config files.
  3. `test_git_zero_modifications_and_deletions`: `git diff --name-status origin/main` shows 0 M, 0 D.
  4. `test_pytest_collection_isolation`: Pytest discovers exactly 679 tests with 0 collisions.
  5. `test_canonical_58_agent_registry_traceability`: 58 canonical agents in `sdat/swarm/registry.py`.
  6. `test_full_pytest_execution_zero_regressions`: Runs full pytest suite (679 passed, 0 failed, 0 skipped).
  7. `test_implementation_report_sections_a_to_j`: Implementation report covers Sections A through J without placeholders.

---

## 3. Pytest Isolation Architecture & Zero-Regression Invariant

SDAT enforces strict isolation between existing unit/integration tests and the E2E test suite:

### 3.1 The Pytest Collection Invariant
In `pyproject.toml` (lines 79–85):
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
```

### 3.2 Filename Convention Isolation
1. Standard `pytest` collects only files matching `test_*.py`.
2. All E2E test suite files are placed under `tests/e2e/` with filenames:
   - `tests/e2e/tier1_coverage.py`
   - `tests/e2e/tier2_boundary.py`
   - `tests/e2e/tier3_link_integrity.py`
   - `tests/e2e/tier4_acceptance.py`
   - `tests/e2e/framework.py`
   - `tests/e2e_runner.py`
3. Because **none of these filenames begin with `test_`**, standard `pytest` (`python -m pytest --collect-only -q`) ignores them completely.
4. **Verification Result**: Standard pytest collects exactly **679 tests** with zero collisions or interference.

---

## 4. Test Architecture & File Layout

```
D:\sdat\
├── TEST_INFRA.md                   # This authoritative test infrastructure index
├── SDAT_AI.md                      # AI OS master navigation entrypoint (185 lines)
├── .sdat/                          # 11 modular AI OS directories
│   ├── instructions/               # 7 engineering instruction guides
│   ├── guardrails/                 # 6 safety boundaries and gate directives
│   ├── context/                    # 6 architectural context and CEM models
│   ├── swarm/                      # 4 swarm protocol specifications
│   ├── hooks/                      # 6 lifecycle hook specifications
│   ├── agents/                     # 58 canonical agents catalog + README
│   ├── subagents/                  # 5 subagent delegation specifications
│   ├── templates/                  # 7 contract schemas and templates
│   ├── commands/                   # 5 CLI and operational runbooks
│   ├── workflows/                  # 6 multi-stage workflow runbooks
│   ├── skills/                     # 6 modular skill capability specifications
│   └── report.md                   # Final Implementation Report (Sections A–J)
├── tests/
│   ├── agents/, ai/, auditor/...   # Original 679 unit/integration tests (UNTOUCHED)
│   ├── e2e_runner.py               # Main Standalone CLI Test Runner entrypoint
│   └── e2e/                        # Standalone E2E Test Suite package
│       ├── __init__.py             # Package documentation and isolation rules
│       ├── framework.py            # Test engine, registry, reporter, and parsers
│       ├── tier1_coverage.py       # Tier 1 Feature Coverage (65 tests)
│       ├── tier2_boundary.py       # Tier 2 Boundary & Negative Tests (60 tests)
│       ├── tier3_link_integrity.py # Tier 3 Cross-Feature & Link Integrity (15 tests)
│       └── tier4_acceptance.py     # Tier 4 Real-World Acceptance Scenarios (7 tests)
└── scripts/
    └── e2e_runner.py               # Forwarding CLI wrapper to tests/e2e_runner.py
```

---

## 5. Command Invocations & Runbooks

### 5.1 Standalone E2E Test Runner Commands

| Command | Target Scope | Execution Time | Use Case |
|---|---|---|---|
| `python tests/e2e_runner.py --tier 2` | Tier 2 (Boundary & Corner Cases) | ~1.5s | Verifying git invariants, empty files, negative tests |
| `python tests/e2e_runner.py --tier 4 --fast` | Tier 4 (Acceptance Fast Check) | ~3.0s | Verifying SHA-256 manifests, pytest 679 isolation |
| `python tests/e2e_runner.py --tier 1` | Tier 1 (Feature Coverage) | ~1.0s | Verifying all 13 feature areas |
| `python tests/e2e_runner.py --tier 3` | Tier 3 (Link & Cross-Feature) | ~1.5s | Verifying link integrity and pairwise combinations |
| `python tests/e2e_runner.py --all --fast` | Tiers 1–4 (All Tiers Fast Mode) | ~6.0s | Full pre-commit / PR sanity gate |
| `python tests/e2e_runner.py --all` | Full E2E Suite + Full 492s Pytest | ~500s | Final Milestone 6 acceptance certification |
| `python scripts/e2e_runner.py --tier 2` | Convenience Forwarding Script | ~1.5s | Alternative invocation from `scripts/` directory |

### 5.2 Baseline Pytest Commands (Tracked Codebase)

```powershell
# 1. Fast collection check (asserts exactly 679 tests collected)
python -m pytest --collect-only -q

# 2. Quiet test execution of existing baseline suite
python -m pytest tests/ -q --tb=short

# 3. Targeted test execution of a specific subsystem
pytest tests/swarm/test_registry.py -v
```

### 5.3 Git Working Tree Verification Commands

```powershell
# 1. Verify current branch is strictly feature/sdat-ai-operating-system
git branch --show-current

# 2. Verify zero modified or deleted tracked files against origin/main
git diff --name-status origin/main

# 3. Verify status shows only untracked additions
git status -s
```

---

## 6. Coverage Thresholds Matrix

| Tier | Name | Modules / Scope | Planned Tests | Minimum Threshold | Status |
|:---:|---|---|:---:|:---:|:---:|
| **Tier 1** | Feature Coverage | 13 Feature Areas (SDAT_AI.md through report.md) | **65** | $\ge 60$ | **MET (+5)** |
| **Tier 2** | Boundary & Corner Cases | 5 Boundary Categories (Git, Empty, Headings, Negative, Naming) | **60** | $\ge 60$ | **MET (+0)** |
| **Tier 3** | Cross-Feature Link Integrity | 8 Link Integrity Tests + 7 Pairwise Interface Tests | **15** | $\ge 15$ | **MET (+0)** |
| **Tier 4** | Real-World Acceptance | Manifests, Git Diff, Pytest Baseline, Report A–J, 58 Agents | **7** | $\ge 5$ | **MET (+2)** |
| **TOTAL** | **Full E2E Suite** | **Complete SDAT AI OS Architecture & Invariants** | **147** | **$\ge 140$** | **MET (+7)** |

---

## 7. Progressive Testability & Milestone Integration

During iterative development across Milestones M2 through M6, the E2E suite follows the **Progressive Testability Contract**:

- **Current Milestone Verification**: Tests evaluate deliverables that exist on disk for completed milestones (e.g. M2: Instructions, Guardrails, Context, SDAT_AI.md).
- **Future Milestone Handling**: Tests for pending milestones gracefully report `SKIP (Pending Milestone M{X})` in standard progressive mode, allowing CI to pass while features are being authored.
- **Strict Final Acceptance Mode**: Passing `--strict` enforces that all 147 tests across all milestones must be present and passing with zero skips.
- **Milestone Filtering**: Passing `--milestone 2` executes only the tests targeting Milestone 2.

---

*This document is the authoritative test infrastructure specification for SDAT / NIRĪKṢĀ Phase 0.*
