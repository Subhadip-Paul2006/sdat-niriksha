# Installation Guide — SDAT / NIRĪKṢĀ

This guide details how to install and verify **SDAT (System Design Audit Tool / NIRĪKṢĀ)** across Windows, macOS, and Linux.

---

## 1. Supported Environments

- **Python Versions:** `3.10`, `3.11`, `3.12`, `3.13` (64-bit recommended)
- **Operating Systems:** Windows 10/11, macOS (Apple Silicon / Intel), Linux (Ubuntu, Debian, Fedora, Arch, RHEL)
- **Supported Shells:** PowerShell, Bash, Zsh

---

## 2. Installation Method A: From Git Source Checkout (Verified Pre-Release)

This is the authoritative, verified installation method for developer checkouts and local evaluations.

```bash
# 1. Clone repository
git clone https://github.com/Subhadip-Paul2006/sdat-niriksha.git
cd SD-tool

# 2. Create isolated virtual environment
python -m venv .venv

# Activate on Linux/macOS:
source .venv/bin/activate

# Activate on Windows PowerShell:
.venv\Scripts\Activate.ps1

# Activate on Windows Command Prompt:
.venv\Scripts\activate.bat

# 3. Upgrade pip and build tooling
python -m pip install --upgrade pip setuptools wheel

# 4. Install SDAT in editable mode
python -m pip install -e .

# Or install with developer testing dependencies:
python -m pip install -e ".[dev]"
```

---

## 3. Installation Method B: Git Submodule Deployment

SDAT is designed to ride along inside target enterprise microservices or monorepos as an embedded audit submodule without polluting the parent repository's dependencies:

```bash
# In your host application repository root:
git submodule add https://github.com/Subhadip-Paul2006/sdat-niriksha.git tools/sdat
git submodule update --init --recursive

# Install into your CI or local dev virtual environment:
python -m pip install -e tools/sdat

# Run audit pointing to your host project root:
sdat audit . --output-dir docs/architecture/audit
```

---

## 4. Installation Method C: From PyPI (Post-Publication Candidate)

> **Notice:** The public distribution name `sdat` on PyPI is occupied by an unrelated biomedical package. SDAT is staged for publication under the verified available package identity **`sdat-niriksha`**.

Once the public release gate is finalized on PyPI:

```powershell
# First-time installation:
python -m pip install sdat-niriksha

# Exact version installation:
python -m pip install sdat-niriksha==1.2

# Upgrade an existing installation:
python -m pip install --upgrade sdat-niriksha
```

> **Important:** An ordinary `python -m pip install sdat-niriksha` does not guarantee an upgrade of an already installed distribution. Existing users should explicitly run `python -m pip install --upgrade sdat-niriksha`. SDAT does not run silent background updaters or modify user environments without explicit user action.

*Note on Package Names:*
- **Distribution Name (`pip install`):** `sdat-niriksha`
- **Python Import Module:** `import sdat`
- **Installed CLI Commands:** `sdat` and `niriksha` (both point to `sdat.cli:main`)

---

## 5. Verification Commands

After installation, verify that the console script entry points are active and display version information:

```bash
# Verify sdat entry point
sdat --version
# Output: SDAT 1.2

# Verify niriksha entry point (identical behavior)
niriksha --version
# Output: SDAT 1.2

# View command-line help
sdat --help
```

To run a fast offline smoke test verifying scanner and rule bundling:
```bash
sdat audit tests/fixtures/fastapi_project --no-ai
```

---

## 6. Optional AI Provider Dependencies

SDAT's core audit engine has **zero mandatory AI dependencies**. If you choose to enable the optional AI Gateway layer:
- **Local Models (Ollama):** Requires local [Ollama](https://ollama.ai) daemon running (e.g. `ollama run qwen2.5-coder:7b`). Zero pip dependencies required (native HTTP).
- **OpenRouter / OpenAI-Compatible:** Requires `OPENROUTER_API_KEY` or `OPENAI_API_KEY` environment variable. Zero extra pip dependencies required.
- **Anthropic:** Requires `ANTHROPIC_API_KEY` (native HTTP client included).
- **Google GenAI:** Requires `GEMINI_API_KEY` or `GOOGLE_API_KEY`.

---

## 7. Common Installation Issues & Solutions

### Issue: `sdat: command not found` / Script not on PATH
- **Cause:** Virtual environment is not activated, or `~/.local/bin` / `Scripts` is not on your system `PATH`.
- **Solution:** Activate your virtual environment (`source .venv/bin/activate` or `.venv\Scripts\Activate.ps1`), or run via Python directly:
  ```bash
  python -m sdat.cli audit .
  ```

### Issue: PowerShell Execution Policy Error
- **Cause:** Windows restricts script execution by default.
- **Solution:** Allow local scripts for the current process:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
  .venv\Scripts\Activate.ps1
  ```

### Issue: Missing YAML or Jinja2 Templates
- **Cause:** Editable install was corrupted or packaged resources were desynchronized.
- **Solution:** Reinstall cleanly:
  ```bash
  python -m pip install --force-reinstall -e .
  ```
