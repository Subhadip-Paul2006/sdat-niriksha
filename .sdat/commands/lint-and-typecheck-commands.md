# SDAT Linting and Typechecking Runbook

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative operational guide for code formatting, linting, and static typechecking across the SDAT repository. |
| **Scope** | `sdat/`, `tests/`, `pyproject.toml`, CI/CD pipelines, and pre-commit hooks. |
| **Intended Consumers** | Core developers, code reviewers, automated CI/CD runners. |
| **Source References** | `pyproject.toml` lines 86–99, `.sdat/instructions/coding-standards.md`. |
| **Relationships** | Enforces guidelines defined in [`.sdat/instructions/coding-standards.md`](../instructions/coding-standards.md) and [`.sdat/instructions/development-principles.md`](../instructions/development-principles.md). |

---

## 1. Tooling Architecture & Baseline

SDAT enforces code quality, formatting, and static typing through two high-performance tools:
1. **Ruff (`ruff>=0.1`):** Ultra-fast linter and code formatter replacing Flake8, Black, and isort.
2. **Mypy (`mypy>=1.5`):** Static type checker verifying strict interface contracts across Python 3.10–3.13 runtimes.

Both tools are configured centrally within `pyproject.toml`.

---

## 2. Formatting Commands (`ruff format`)

### Check Formatting (CI Mode)
Verifies that all Python files adhere to formatting rules without modifying files on disk:
```bash
python -m ruff format --check sdat/ tests/
```
Or via Makefile:
```bash
make fmt-check
```

### Apply Formatting (Local Development)
Automatically reformats Python source files in place:
```bash
python -m ruff format sdat/ tests/
```
Or via Makefile:
```bash
make format
```

### Ruff Formatting Configuration (`pyproject.toml`)
- **Line Length:** 100 characters (`line-length = 100`).
- **Target Runtime:** Python 3.10 (`target-version = "py310"`).
- **Quote Style:** Double quotes (`"`).
- **Indent:** 4 spaces (never tabs).

---

## 3. Linting Commands (`ruff check`)

### Check Code Rules
Scans for style violations, unused imports, logic errors, and anti-patterns:
```bash
python -m ruff check sdat/ tests/
```
Or via Makefile:
```bash
make lint
```

### Apply Automatic Fixes
Automatically resolves safe auto-fixable violations (such as sorting imports and removing unused variables):
```bash
python -m ruff check --fix sdat/ tests/
```

### Ruff Rule Configuration (`pyproject.toml`)
```toml
[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I"]
ignore = ["E501"]
```
- **`E` (pycodestyle errors):** Indentation, whitespace, bare exceptions.
- **`F` (Pyflakes):** Unused imports, undefined variables, unreachable branches.
- **`I` (isort):** Deterministic import ordering (stdlib $\rightarrow$ third-party $\rightarrow$ local).
- **`E501` (ignored):** Hard line length limit is ignored because `ruff format` automatically reflows lines.

---

## 4. Static Typechecking (`mypy`)

### Run Typechecker
Executes full repository type analysis against core library packages:
```bash
python -m mypy sdat/
```
Or via Makefile:
```bash
make typecheck
```

### Mypy Configuration (`pyproject.toml`)
```toml
[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false
ignore_missing_imports = true
```

### Typing Invariants
- **Future Annotations:** All Python files must start with `from __future__ import annotations`.
- **Modern Union Syntax:** Use `Type | None` instead of `Optional[Type]` and `A | B` instead of `Union[A, B]`.
- **Generic Collections:** Use built-in generic collections (`list[str]`, `dict[str, Any]`, `set[Path]`) rather than deprecated `typing.List` or `typing.Dict`.
- **Frozen Dataclasses:** Structural domain entities (`EvidenceFact`, `Decision`) must be frozen dataclasses with explicit attribute types.

---

## 5. Comprehensive Quality Check (One-Liner)

To execute formatting check, lint check, typecheck, and unit test verification in a single sequence:
```bash
python -m ruff format --check sdat/ tests/ && python -m ruff check sdat/ tests/ && python -m mypy sdat/ && python -m pytest tests/ -q
```
