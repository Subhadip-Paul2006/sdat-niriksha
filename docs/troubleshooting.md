# Troubleshooting & Diagnostics

This guide helps resolve common errors, configuration mismatches, and execution issues when using **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. Common CLI & Target Errors

### ❌ `PermissionError: Target path too broad or unsafe: C:\`
- **Cause:** SDAT rejects drive roots (e.g., `C:\` on Windows, `/` on Unix) to prevent accidental infinite recursion or destructive directory scanning.
- **Solution:** Specify an explicit project subdirectory, e.g.:
  ```bash
  sdat audit D:\MyProjects\backend-api
  ```

### ❌ `FileNotFoundError: Target directory not found: /path/to/project`
- **Cause:** The provided path does not exist or has invalid path separators.
- **Solution:** Verify the path using standard shell commands (`dir` or `ls`). In PowerShell or bash, use quotes if paths contain spaces:
  ```bash
  sdat audit "D:\Projects\My App"
  ```

### ❌ `ValueError: Configured foundation agent IDs are absent from the agent map`
- **Cause:** `sdat.config.yaml` enables an agent ID (e.g., `F-99`) that does not exist in `config/swarm_agent_map.yaml`.
- **Solution:** Ensure agent IDs match valid Tier 1 (`F-01` to `F-20`) or Tier 2 (`D-01` to `D-24`) IDs defined in the agent map.

---

## 2. Scanner & Detection Issues

### ❓ No Files Scanned (Files Scanned: 0)
- **Check Exclusions:** Check if your source directories match default exclusion patterns (`node_modules`, `dist`, `build`, `.venv`, etc.) in `sdat.config.yaml`.
- **Check Enabled Scanners:** If auditing a Rust project, ensure `rust` is included in `scanners.enabled`. By default, SDAT enables `[python, typescript, go, rust, c_cpp, php, java]`.
- **Check File Extensions:** Ensure source files have standard extensions (`.py`, `.ts`, `.js`, `.go`, `.rs`, `.cpp`, `.php`, `.java`).

### ❓ Missing Expected Caching or Retries Findings
- **Reason:** SDAT evaluates **behavior**, not symbol names. Simply having a function called `def cache_data()` without an actual client instantiation (`redis.Redis()`, `lru_cache`, `ioredis`) will not register an `IMPLEMENTED` status.
- **Remedy:** Ensure the client import and call sites are present in tracked source files.

---

## 3. AI Gateway & Provider Issues

### ❓ AI Enrichment Skipped (No Remediation Cards Generated)
- **Check Provider Setting:** In default configuration, `auditor.provider` is set to `none`. This is intentional: SDAT runs in deterministic offline mode.
- **To Enable AI:**
  ```bash
  export SDAT_AI_PROVIDER=openrouter
  export OPENROUTER_API_KEY="YOUR_KEY"
  sdat audit .
  ```

### ❌ `Ollama provider request failed: HTTPConnectionPool(host='localhost', port=11434): Connection refused`
- **Cause:** Ollama service is not running locally.
- **Solution:** Start the Ollama daemon:
  ```bash
  ollama serve
  ```
  And verify that your model is downloaded (`ollama pull qwen2.5-coder`).

### ❌ `AuthenticationError / 401 Unauthorized from OpenRouter or OpenAI`
- **Cause:** Missing or invalid API key.
- **Solution:** Ensure your API key is correctly exported in your active shell:
  ```bash
  # Windows PowerShell
  $env:OPENROUTER_API_KEY="sk-or-v1-..."
  
  # Unix / macOS
  export OPENROUTER_API_KEY="sk-or-v1-..."
  ```
- **Diagnostic Command:** Test your connection with:
  ```bash
  sdat verify-providers
  ```

---

## 4. Packaging & Resource Loading

### ❌ `FileNotFoundError: Could not locate bundled package resource`
- **Cause:** Running SDAT from an incomplete wheel installation missing data assets.
- **Solution:** Verify that `pyproject.toml` package data includes `sdat.resources` and `sdat.renderer`:
  ```bash
  python -m pip install --upgrade --force-reinstall sdat-niriksha
  ```

---

## 5. Diagnostic Workflow

To generate complete diagnostic logs:

```bash
# Run with debug logging
python -m sdat.cli audit /path/to/project --verbose

# Check telemetry metrics
cat docs/audit/telemetry.json
```
