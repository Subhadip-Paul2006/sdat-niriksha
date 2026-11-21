# SDAT Coding Standards & Technical Guidelines

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Purpose** | Establish authoritative Python programming, typing, formatting, and design conventions for the SDAT repository. |
| **Primary Responsibility** | Ensure consistency, static type safety, cross-platform stability, and clean code hygiene across all modules. |
| **Intended Consumers** | Core developers, AI coding assistants, and open-source contributors. |
| **Scope** | `sdat/`, `tests/`, and associated automation scripts. |
| **Source References** | `CONTRIBUTING.md`, `docs/development.md`, `pyproject.toml`. |
| **Relationships** | Referenced by [`.sdat/commands/lint-and-typecheck-commands.md`](../commands/lint-and-typecheck-commands.md); aligns with [`.sdat/instructions/development-principles.md`](development-principles.md). |

---

## 1. Environment & Language Baseline

- **Python Runtime:** SDAT supports Python **3.10**, **3.11**, **3.12**, and **3.13**.
- **Cross-Platform Compatibility:** Code must execute identically on Linux, macOS, and Windows. Never assume POSIX-only directory separators or system commands.
- **Dependency Management:** Dependencies are defined strictly in `pyproject.toml`. Core audit features must depend only on lightweight, reliable libraries; avoid introducing heavy external dependencies into the core path.

---

## 2. Type Annotations & Data Modeling

SDAT mandates modern static typing to prevent runtime errors and provide machine-verifiable interfaces:

### 2.1 Typing Invariants
- Include `from __future__ import annotations` at the top of all Python source files.
- Use native union syntax (`T | None`, `str | Path`, `int | float`) instead of legacy `typing.Union` and `typing.Optional`.
- Use native collection generics (`list[str]`, `dict[str, Any]`, `tuple[int, int]`, `set[Path]`) rather than `typing.List` or `typing.Dict`.
- Strive for 100% type annotation coverage on all public functions, methods, parameters, and return values.

### 2.2 Dataclasses & Immutability
- Represent structural domain entities as frozen dataclasses to guarantee immutability across the multi-agent swarm:
  ```python
  from dataclasses import dataclass, field
  from pathlib import Path

  @dataclass(frozen=True)
  class EvidenceFact:
      kind: str
      subject: str
      file_path: Path
      line_range: tuple[int, int] | None
      snippet: str
      extraction_confidence: float = 1.0
  ```
- Use `tuple` instead of `list` for immutable collection fields in dataclasses.
- Use `field(default_factory=tuple)` or `field(default_factory=dict)` for default collection values.

---

## 3. Path Handling & Filesystem Isolation

Cross-platform path bugs are a critical risk in static analysis tools:

- **Use `pathlib.Path` Exclusively:** Never use raw string concatenations or `os.path.join` for filesystem paths.
- **Normalize and Resolve:** Always resolve paths to prevent symlink traversal attacks:
  ```python
  target_root = Path(target_dir).resolve()
  ```
- **Containment Checks:** Verify that target files strictly reside within the registered workspace boundary:
  ```python
  resolved_file = file_path.resolve()
  if not resolved_file.is_relative_to(target_root):
      raise PermissionError(f"Path escapes workspace boundary: {resolved_file}")
  ```
- **Serialization:** When serializing paths to JSON or YAML, convert them deterministically using `.as_posix()` or `str()`.

---

## 4. Error Handling & Resilience

### 4.1 Explicit Custom Exceptions
Derive domain-specific exceptions from a common base class:
- `SDATError`: Root exception for all SDAT operational errors.
- `ScanError`: Raised when static AST extraction encounters an unrecoverable parser error.
- `ConfigError`: Raised when configuration files are missing, malformed, or fail schema validation.
- `MergerError`: Raised when decision conflict resolution fails invariant checks.

### 4.2 Prohibited Error Anti-Patterns
- **No Bare Excepts:** Never write `except:` without specifying an exception class.
- **No Silent Suppression:** Never catch an exception and silently `pass` without logging or emitting diagnostic evidence:
  ```python
  # PROHIBITED
  try:
      parse_ast(file)
  except Exception:
      pass

  # MANDATORY
  try:
      parse_ast(file)
  except SyntaxError as err:
      logger.warning("Failed to parse %s: %s", file, err)
  ```
- **Fail-Open for Optional Layers:** When optional layers (e.g. AI Gateway, external research queries) fail, catch the network/timeout error, log a warning, and fall back to the deterministic baseline.

---

## 5. Code Formatting & Linting Standards

SDAT enforces automated code formatting and linting via **Ruff**:

### 5.1 Import Ordering
Imports must follow standard PEP 8 grouping, sorted lexicographically:
1. Future imports (`from __future__ import annotations`).
2. Standard library imports (`import os`, `import sys`, `from pathlib import Path`).
3. Third-party library imports (`import yaml`, `import pytest`).
4. First-party application imports (`from sdat.models import EvidenceFact`).

### 5.2 Line Length & Whitespace
- Maximum line length is **100 characters** (per `pyproject.toml` Ruff configuration).
- Use 4 spaces per indentation level. Never use tab characters.
- Ensure all files terminate with a single trailing newline.

### 5.3 Quality Gates
Before any pull request, code must pass:
```bash
# 1. Static linter
ruff check sdat/ tests/

# 2. Formatter check
ruff format --check sdat/ tests/

# 3. Static type analysis
mypy sdat
```

---

## 6. Documentation & Comments

- Write docstrings for all public modules, classes, and functions following Google style.
- Docstrings should clearly specify the purpose, parameters, return value, and exceptions raised.
- Avoid redundant comments that merely restate what clean code already expresses. Reserve inline comments for explaining non-obvious algorithms, mathematical proofs, or workarounds for upstream platform bugs.
