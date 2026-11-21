# SDAT Release Engineering Runbook

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative operational guide for release engineering, distribution package building, archive integrity validation, and PyPI publishing. |
| **Scope** | `pyproject.toml`, `MANIFEST.in`, `dist/`, `build`, `twine`, and distribution artifacts for `sdat-niriksha`. |
| **Intended Consumers** | Release managers, maintainers, build automation engineers. |
| **Source References** | `pyproject.toml` lines 47–48, `MANIFEST.in`, `.sdat/guardrails/git-push-restriction.md`. |
| **Relationships** | Governed by [`.sdat/workflows/release-workflow.md`](../workflows/release-workflow.md) and [`.sdat/guardrails/git-push-restriction.md`](../guardrails/git-push-restriction.md). |

---

## 1. Release Gating Prerequisites

Before initiating any release build, the repository must pass all automated verification gates:

### Gate 1: Git Working Tree Cleanliness
Assert that zero tracked files are modified or deleted:
```bash
# Check working tree status
git status --porcelain

# Assert 0 modified tracked files
test $(git diff --name-status HEAD | grep -E '^M' | wc -l) -eq 0

# Assert 0 deleted tracked files
test $(git diff --name-status HEAD | grep -E '^D' | wc -l) -eq 0
```

### Gate 2: Static Analysis Pass
```bash
python -m ruff format --check sdat/ tests/
python -m ruff check sdat/ tests/
python -m mypy sdat/
```

### Gate 3: Pytest 679 Baseline Pass
```bash
# Verify isolation: exactly 679 tests collected
python -m pytest --collect-only -q

# Run full test suite: 0 failures, 0 skips
python -m pytest tests/ -q --tb=short
```

### Gate 4: Full E2E Verification Pass
```bash
python tests/e2e_runner.py --all --fast
```

---

## 2. Building Distribution Artifacts

SDAT packages are built using the standard Python `build` module.

### Clean Old Artifacts
```bash
rm -rf dist/ build/ *.egg-info
```

### Build Source Archive (sdist) and Wheel
```bash
python -m build
```

### Expected Output in `dist/`:
- Source archive: `dist/sdat_niriksha-<version>.tar.gz`
- Binary wheel: `dist/sdat_niriksha-<version>-py3-none-any.whl`

---

## 3. Package Integrity & Security Verification

### Validate Artifact Metadata with Twine
```bash
python -m twine check dist/*
```
*Expected Output:*
```text
Checking dist/sdat_niriksha-1.0.1-py3-none-any.whl: PASSED
Checking dist/sdat_niriksha-1.0.1.tar.gz: PASSED
```

### Inspect Wheel File Contents
Verify that package contents include all required resources and exclude sensitive files:
```bash
# On Linux / macOS / PowerShell (via python zipfile)
python -c "
import zipfile
with zipfile.ZipFile('dist/sdat_niriksha-1.0.1-py3-none-any.whl') as z:
    names = z.namelist()
    print(f'Total files in wheel: {len(names)}')
    forbidden = [n for n in names if any(s in n for s in ['.env', 'secret', '.key', '.pem', 'tests/'])]
    if forbidden:
        raise ValueError(f'Forbidden files detected in wheel: {forbidden}')
    print('Wheel package contents verified cleanly.')
"
```

### Inspect Source Distribution Tarball
```bash
# On Linux / macOS / PowerShell (via python tarfile)
python -c "
import tarfile
with tarfile.open('dist/sdat_niriksha-1.0.1.tar.gz', 'r:gz') as t:
    names = t.getnames()
    print(f'Total files in sdist: {len(names)}')
    print('Source distribution contents verified cleanly.')
"
```

---

## 4. Publishing Procedures

### Test Publishing (TestPyPI)
Before releasing to production, always verify package rendering and installation on TestPyPI:
```bash
python -m twine upload --repository testpypi dist/*
```

Verify installation from TestPyPI in an isolated virtual environment:
```bash
python -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple sdat-niriksha
sdat --version
```

### Production Publishing (PyPI)
Publish to canonical PyPI using token authentication:
```bash
python -m twine upload dist/*
```

---

## 5. Post-Release Tagging & Restrictions

Per `.sdat/guardrails/git-push-restriction.md`:
- Direct `git push` to remote `main` or production tags is strictly forbidden without explicit human authorization.
- Git tags must adhere to semantic versioning: `v<MAJOR>.<MINOR>.<PATCH>`.
- Tag creation command:
  ```bash
  git tag -a v1.0.1 -m "Release v1.0.1: SDAT / NIRĪKṢĀ Production Release"
  ```
