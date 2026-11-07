# Contributing to SDAT / NIRĪKṢĀ

Thank you for your interest in contributing to **SDAT (System Design Audit Tool / NIRĪKṢĀ)**!
SDAT is an open-source, deterministic system-design auditor for real-world software architectures.

---

## 1. Code of Conduct

All contributors and maintainers are expected to uphold a welcoming, respectful, and inclusive environment. Please review our [Code of Conduct](CODE_OF_CONDUCT.md).

---

## 2. Core Architectural Principles

When writing or reviewing code for SDAT, the following invariants are strictly enforced:

1. **Deterministic Core Independence:**
   - The core audit engine (scanners, CEM facts, signal rules, swarm merger, and reporting) MUST function completely offline without external AI or network calls. AI is an optional plain-language enhancement layer.
2. **Zero False-PASS (Accuracy & Trust):**
   - Runtime-dependent concepts (such as P99 tail latency, connection pool exhaustion under load, and hot-partition imbalance) cannot be reliably proven from static code scans alone. In the absence of live runtime telemetry, SDAT must emit `REQUIRES_EXTERNAL_EVIDENCE`, never a false `IMPLEMENTED`.
3. **Names Are Clues, Behavior Is Evidence:**
   - A programming language describes how code is written, not what a system does. Evaluate architecture from structural facts (`EvidenceFact`), AST trees, and configuration keys—never from symbol or file names alone.
4. **Secret & Credential Hygiene:**
   - Never commit, log, or store API keys, tokens, or user codebase secrets. Secrets files (`.env*`, `*.key`, `*.pem`, `id_rsa`) are automatically excluded from analysis.

---

## 3. Local Development Setup

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.13
- Git

### Installation
```bash
# 1. Clone repository
git clone https://github.com/Subhadip-Paul2006/sdat-niriksha.git
cd SD-tool

# 2. Create virtual environment
python -m venv .venv

# On Linux/macOS:
source .venv/bin/activate
# On Windows PowerShell:
.venv\Scripts\Activate.ps1

# 3. Install in editable mode with development dependencies
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e ".[dev]"
```

---

## 4. Running Tests & Quality Gates

Before opening a pull request, verify all quality gates pass locally:

```bash
# 1. Run unit and integration tests
pytest

# 2. Run fast test summary
pytest -q

# 3. Run static code linter
ruff check sdat/ tests/

# 4. Optional: run type checking
mypy sdat
```

---

## 5. Adding New System-Design Rules

To add a new rule:
1. Create a YAML rule file under `config/rules/signals/<concept_id>.yaml`.
2. Define canonical `concept_id`, `requires_any` signals, `min_confidence`, and actionable `recommendation`.
3. Synchronize package resources:
   ```bash
   python sdat/resources/sync.py
   ```
4. Add unit test fixtures in `tests/` verifying detection, gap reporting, and evidence extraction.

---

## 6. Documentation Contributions

For details on contributing to documentation, diagrams, or concept markdown files, see [`docs/contributing-documentation.md`](docs/contributing-documentation.md).
