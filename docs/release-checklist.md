# Pre-Release & Publication Checklist

Use this checklist to verify that all release gates pass before tagging or publishing a release of **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. Pre-Flight Verification Gate

- [ ] **Distribution Name Confirmed:** Maintainer explicitly confirms candidate name `sdat-niriksha`.
- [ ] **Version Consistency:** `pyproject.toml` version matches `CHANGELOG.md` entry.
- [ ] **Working Tree Clean:** Git working tree has no uncommitted changes or untracked scratch files.
- [ ] **Test Suite Passes:** `pytest tests/` runs 100% clean with zero failures.
- [ ] **Linter Passes:** `ruff check sdat/ tests/` outputs `All checks passed!`.
- [ ] **Zero Hardcoded Secrets:** Verify that no `.env`, API keys, or private tokens exist in tracked files.
- [ ] **Documentation Links Verified:** All internal relative links in `docs/` and `README.md` resolve to existing files.

---

## 2. Artifact Build & Inspection Gate

- [ ] **Clean Build Executed:** Run `python -m build --outdir dist_temp/` to a unique output directory.
- [ ] **Metadata Validated:** Run `twine check --strict dist_temp/*`.
- [ ] **Wheel Contents Verified:** Verify wheel contains:
  - `sdat/` source code
  - `sdat/resources/config/*.yaml`
  - `sdat/resources/rules/signals/*.yaml`
  - `sdat/resources/concepts/INDEX.yaml`
  - `sdat/renderer/templates/*.j2`
- [ ] **Sdist Contents Verified:** Sdist contains `pyproject.toml`, `README.md`, `LICENSE`, `config/`, and `tests/`.

---

## 3. Clean Environment Smoke Test Gate

- [ ] **Isolated Virtualenv Created:** Create a temporary venv outside the repository directory.
- [ ] **Wheel Installed:** Run `pip install dist_temp/sdat_niriksha-*.whl`.
- [ ] **Entrypoints Verified:**
  - `sdat --version` prints the correct version string.
  - `niriksha --version` prints the correct version string.
  - `sdat --help` executes cleanly.
- [ ] **Offline Audit Verified:** Run `sdat audit <fixture_dir> --output-dir <temp_out>` and verify reports are generated without errors.

---

## 4. GitHub & PyPI Trusted Publishing Gate

- [ ] **PyPI Trusted Publisher Configured:** `sdat-niriksha` mapped to `Subhadip-Paul2006/SD-tool` with workflow `release.yml`.
- [ ] **GitHub Environment Configured:** `pypi` environment created in GitHub with required reviewers.
- [ ] **Git Tag Created & Pushed:**
  ```bash
  git tag -a v1.0.1 -m "Release v1.0.1 (Responsive Terminal UI & Cross-Environment Fixes)"
  git push origin v1.0.1
  ```
- [ ] **GitHub Actions Monitored:** Verify `.github/workflows/release.yml` completes build, passes TestPyPI, and awaits approval for production PyPI.

---

## 5. Post-Release Verification Gate

- [ ] **PyPI Project Page Live:** Visit `https://pypi.org/project/sdat-niriksha/` and verify description and links render cleanly.
- [ ] **Public Installation Verified:**
  ```bash
  pip install --upgrade sdat-niriksha
  sdat audit /path/to/sample/project
  ```
- [ ] **GitHub Release Published:** Create GitHub Release from tag `v1.0.1` with release notes from `CHANGELOG.md`.
