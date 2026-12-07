# SDAT Packaging and Release Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Comprehensive operational release engineering guide specifying release qualification gates, semantic versioning procedures, artifact building, distribution integrity verification, and PyPI publishing protocols. |
| **Scope** | `pyproject.toml`, `sdat/__init__.py`, `MANIFEST.in`, `dist/`, and GitHub release pipeline. |
| **Intended Consumers** | Release managers, maintainers, package distribution engineers, security officers. |
| **Source References** | `pyproject.toml`, `MANIFEST.in`, `.sdat/guardrails/git-push-restriction.md`, `.sdat/commands/release-commands.md`. |
| **Relationships** | Coordinates with [`regression-testing-workflow.md`](regression-testing-workflow.md), [`../commands/release-commands.md`](../commands/release-commands.md), and [`../guardrails/secret-hygiene.md`](../guardrails/secret-hygiene.md). |

---

## 1. Executive Summary & Release Philosophy

SDAT (NIRĪKṢĀ) release engineering adheres to rigorous zero-defect and zero-leakage standards. A release packages the core Python package (`sdat-niriksha`), bundled static assets (Jinja2 report templates, concept definitions, default YAML configurations), and command-line entry points (`sdat` and `niriksha`).

Every release candidate must pass through four sequential release qualification gates before publishing to PyPI:

```mermaid
flowchart TD
    G1["Gate 1: Pre-Release Quality & Regression Verification"] --> G2["Gate 2: Clean Working Tree & Git State Validation"]
    G2 --> G3["Gate 3: Version Bump & Manifest Audit"]
    G3 --> G4["Gate 4: Package Build & Twine Distribution Check"]
    G4 --> PUBLISH["Publish to PyPI / TestPyPI"]
```

---

## 2. The 4 Sequential Release Qualification Gates

### Gate 1: Pre-Release Quality & Regression Verification

Prior to any release activity, all automated test suites and static analysis tools must pass with zero errors:

```bash
# 1. Verify code formatting and linting
python -m ruff check sdat/ tests/
python -m ruff format --check sdat/ tests/

# 2. Verify static typechecking
python -m mypy sdat/

# 3. Verify Pytest collection baseline (exactly 679 tests)
python -m pytest --collect-only -q

# 4. Execute complete Pytest test suite (679 passed, 0 failed)
python -m pytest tests/ -q

# 5. Execute 4-Tier Standalone E2E Runner (100% passing across all tiers)
python scripts/e2e_runner.py --verbose
```

All 679 unit/integration tests and all 147 E2E tests must pass. Any failure immediately disqualifies the release candidate.

### Gate 2: Clean Working Tree & Git State Validation

A release build must originate from an authorized, unmodified git state:

1. **Verify Branch:** Must be on authorized release or feature branch (`git branch --show-current`).
2. **Verify Zero Tracked Modifications:**
   ```bash
   git diff --name-status HEAD
   # Output must be completely empty
   ```
3. **Verify Staging Area Clean:**
   ```bash
   git diff --cached
   # Output must be completely empty
   ```
4. **Tag Verification:** Ensure no conflicting git tags exist (`git tag -l`).

### Gate 3: Semantic Versioning & Manifest Audit

1. **Synchronize Version Identifiers:**
   Update the semantic version string in both canonical locations:
   - `pyproject.toml` (e.g. `version = "1.0.2"`)
   - `sdat/__init__.py` (e.g. `__version__ = "1.0.2"`)

2. **Audit Packaging Inclusions (`MANIFEST.in`):**
   Verify that `MANIFEST.in` correctly includes all necessary non-code runtime assets while excluding sensitive files:
   ```
   include README.md
   include LICENSE
   include pyproject.toml
   recursive-include sdat/renderer/templates *.j2
   recursive-include sdat/resources/concepts *.yaml *.md
   recursive-include sdat/resources/config *.yaml
   global-exclude *.py[cod] __pycache__ *.so *.dylib .env* *.pem *.key
   ```

3. **Verify Secret Exclusion:**
   Assert that no credentials, API keys, or private certificates exist in `dist/` candidate trees.

### Gate 4: Package Build & Twine Distribution Check

Build distribution archives and verify their metadata integrity:

```bash
# 1. Clean previous build artifacts
python -c "import shutil, os; [shutil.rmtree(d, ignore_errors=True) for d in ['dist', 'build', 'sdat_niriksha.egg-info']]"

# 2. Build source distribution (sdist) and binary wheel
python -m build

# 3. Verify generated artifacts
ls -la dist/
# Should contain:
#   sdat_niriksha-<version>-py3-none-any.whl
#   sdat_niriksha-<version>.tar.gz

# 4. Verify distribution metadata and long description rendering via Twine
python -m twine check dist/*
# Expected output:
# Checking dist/sdat_niriksha-...: PASSED
```

---

## 3. Distribution & Publishing Protocol

### Staging Verification on TestPyPI

Before publishing to production PyPI, upload the release candidate to TestPyPI to test distribution packaging and installation:

```bash
# Upload to TestPyPI
python -m twine upload --repository testpypi dist/*

# Test installation in an isolated virtual environment
python -m venv /tmp/test-sdat-env
source /tmp/test-sdat-env/bin/activate
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ sdat-niriksha

# Test CLI execution
sdat version
sdat providers
```

### Production Publishing to PyPI

Once TestPyPI validation succeeds, deploy to production PyPI using release token credentials:

```bash
# Upload to PyPI
python -m twine upload dist/*
```

### Post-Release Verification

1. Install package from production PyPI: `pip install --upgrade sdat-niriksha`
2. Confirm version output: `sdat --version` matches the published version.
3. Execute dry-run audit: `sdat audit . --no-ai` to verify template and concept asset loading.

---

## 4. Release Checklist & Rollback Strategy

| Step | Action | Responsible Role | Verification Method |
|:---:|:---|:---:|:---|
| 1 | Quality Gate Verification | QA Engineer | 679 pytest + 147 E2E tests passing |
| 2 | Semantic Version Bump | Release Lead | `pyproject.toml` and `sdat/__init__.py` match |
| 3 | Secret Isolation Check | Security Officer | `twine check dist/*` + tarball inspection |
| 4 | Wheel & Sdist Build | Build Engineer | `python -m build` completes with code 0 |
| 5 | TestPyPI Staging Smoke Test | Release Lead | Isolated installation and `sdat version` check |
| 6 | Production Upload | Release Lead | `twine upload dist/*` successful |

### Rollback Strategy
If a critical defect is identified post-release:
1. Do NOT delete the released version from PyPI (PyPI prohibits file replacement).
2. Immediately yank the defective release on PyPI: `pip` will avoid installing yanked versions unless explicitly pinned.
3. Prepare a patch release (`vX.Y.Z+1`) resolving the issue, run all 4 qualification gates, and publish immediately.
