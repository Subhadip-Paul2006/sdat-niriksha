# Developer Guide & Submodule Workflow

This guide explains how to set up SDAT for development, add new rules or AST extractors, integrate SDAT as a Git submodule in external projects, and run regression test suites.

---

## 1. Development Environment Setup

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.13
- Git 2.30+
- Virtual environment tool (`venv`)

### Initial Setup

```bash
# 1. Clone repository
git clone https://github.com/Subhadip-Paul2006/sdat-niriksha.git sdat
cd sdat

# 2. Create and activate virtual environment
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1

# Linux / macOS:
source .venv/bin/activate

# 3. Install in editable mode with development dependencies
python -m pip install -e ".[dev]"
```

### Running Tests & Linters

```bash
# Run complete test suite (579 tests)
pytest tests/ -v

# Run targeted subsystem tests
pytest tests/test_evidence_source_separation.py
pytest tests/test_packaging_resources.py

# Run ruff linter
ruff check sdat/ tests/
```

---

## 2. Integrating SDAT as a Git Submodule

SDAT is specifically architected to be embedded as a Git submodule in larger application repositories (e.g. monorepos, multi-service backends).

### Adding SDAT to an Existing Project

```bash
# From your parent project root:
git submodule add https://github.com/Subhadip-Paul2006/sdat-niriksha.git tools/sdat
git submodule update --init --recursive
```

### Execution from Submodule

When running from a submodule checkout, SDAT uses its smart resource resolver (`sdat.resources.resolver`):
- It reads its internal configuration and rules from `tools/sdat/config/sdat.config.yaml`.
- It audits the parent project by passing `.` or the parent root path.
- It writes reports to `docs/audit/` in the parent repository.

```bash
# Run parent project audit via submodule
python tools/sdat/sdat/cli.py audit . --output-dir docs/architecture-audit
```

---

## 3. Submodule & Source-Checkout Workflow

The Mermaid diagram below shows the directory boundaries, configuration resolution, and output handling when invoking SDAT as a submodule from an external host project.

```mermaid
flowchart TD
    subgraph S_PARENT["Host / Parent Project Repository"]
        HOST_SRC["Host Source Code\n(app/, src/, backend/)"]
        HOST_DOCS["Host Reports Directory\n(docs/audit/)"]
        HOST_CFG["Host Optional Config\n(sdat.config.yaml)"]
        
        subgraph S_SUB["tools/sdat/ (Submodule Checkout)"]
            SDAT_CLI["sdat.cli Entrypoint"]
            SDAT_CORE["SDAT Engine & Scanners"]
            SDAT_RULES["Bundled Canonical Rules\n(config/rules/signals/)"]
        end
    end

    INVOKE([Developer / CI Invocation:\npython tools/sdat/sdat/cli.py audit .]) --> SDAT_CLI
    
    SDAT_CLI --> RESOLVE_CFG{Resolve Configuration}
    RESOLVE_CFG -- "Host Config Present" --> HOST_CFG
    RESOLVE_CFG -- "Default Submodule Config" --> SDAT_RULES
    
    HOST_CFG & SDAT_RULES --> SDAT_CORE
    
    SDAT_CORE --> SCAN_TARGET["Scan Host Directory Tree\n(Read-Only Target Boundary)"]
    SCAN_TARGET --> HOST_SRC
    
    HOST_SRC --> EXTRACT_FACTS["Extract EvidenceFacts\n(Common Evidence Model)"]
    EXTRACT_FACTS --> EVAL_RULES["Evaluate Canonical Concepts\n(Zero False-PASS Engine)"]
    
    EVAL_RULES --> RENDER_REPORTS["Render Reports"]
    RENDER_REPORTS --> HOST_DOCS

    classDef host fill:#2563eb,stroke:#1d4ed8,color:#ffffff;
    classDef sub fill:#7c3aed,stroke:#6d28d9,color:#ffffff;
    classDef action fill:#16a34a,stroke:#15803d,color:#ffffff;

    class HOST_SRC,HOST_DOCS,HOST_CFG host;
    class SDAT_CLI,SDAT_CORE,SDAT_RULES sub;
    class INVOKE,SCAN_TARGET,EXTRACT_FACTS,EVAL_RULES,RENDER_REPORTS action;
```

---

## 4. Contributing Rules & AST Scanners

### Adding a Multi-Language Scanner Rule
1. Open the relevant scanner in `sdat/scanners/` (e.g. `sdat/scanners/python.py`, `typescript.py`, `go.py`).
2. Add the regular expression or AST pattern mapping to a canonical concept ID:
   ```python
   ("core.caching", SignalKind.PRESENCE, re.compile(r"\bimport\s+redis\b"), "python", EvidenceKind.IMPORT)
   ```
3. Synchronize with package resources:
   ```bash
   python sdat/resources/sync.py
   ```
4. Add a unit test in `tests/` verifying the extraction against fixture code.
