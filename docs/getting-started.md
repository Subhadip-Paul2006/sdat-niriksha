# Getting Started with SDAT / NIRĪKṢĀ

This guide walks you through installing **SDAT (System Design Audit Tool / NIRĪKṢĀ)**, auditing a sample repository, and interpreting the architectural findings.

---

## 1. Quick Installation

SDAT requires **Python 3.10+**.

### Standard Installation (PyPI)
```bash
pip install sdat-niriksha
```

### Developer Installation (from Source)
```bash
git clone https://github.com/Subhadip-Paul2006/sdat-niriksha.git sdat
cd sdat
python -m venv .venv

# On Linux / macOS:
source .venv/bin/activate
# On Windows PowerShell:
.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

Verify your installation:
```bash
sdat version
# Output: SDAT version 1.0.1 (तन्त्रविन्यास-निरीक्षा)
```

Both `sdat` and `niriksha` CLI binaries are installed and equivalent.

---

## 2. Running Your First Audit

To audit a software project in 100% offline deterministic mode:

```bash
sdat audit /path/to/my-project
```

### Useful Options:
- **Specify an output directory:**
  ```bash
  sdat audit /path/to/my-project --output-dir reports/arch
  ```
- **Specify explicit workload classification:**
  ```bash
  sdat audit /path/to/my-project --project-type backend
  ```
- **Disable AI reasoning explicitly (default):**
  ```bash
  sdat audit /path/to/my-project --no-ai
  ```
- **Run in headless CI/CD mode (fail fast without interactive prompts):**
  ```bash
  sdat audit . --non-interactive --no-ai --output-dir reports/audit
  ```

---

## 3. Reviewing the Results

When an audit completes, SDAT writes standardized markdown reports and an interactive dashboard to your output directory:

| Artifact | Purpose | What to Look For |
|:---|:---|:---|
| **`01-inventory.md`** | Architectural Inventory | Verified system design patterns positively identified in code. |
| **`02-gaps.md`** | Missing Patterns | Critical and high-priority gaps (e.g. missing circuit breaker or rate limiter). |
| **`03-misconfigurations.md`** | Anti-Patterns | Fragile patterns with file and line numbers (e.g. Redis `.set()` without TTL). |
| **`04-remediation.md`** | Fix Cards | Step-by-step code snippets and remediation instructions. |
| **`index.html`** | Web Dashboard | Standalone interactive dashboard with instant search and status filtering. |
| **`telemetry.json`** | Machine Telemetry | Execution timings, scanner counts, and cache statistics for CI gates. |

---

## 4. Next Steps

- Consult the **[CLI Reference](cli-reference.md)** for all command flags and arguments.
- Explore the **[Configuration Guide](configuration.md)** to customize scanner rules and exclusions.
- Review the **[Examples Directory](../examples/README.md)** for walkthroughs on FastAPI, TypeScript, and Go.
- Check the **[Frequently Asked Questions](faq.md)** for common questions and troubleshooting.
