# AST Worker Subagent Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Specification for the AST extraction and parsing subagent responsible for structural code analysis. |
| **Primary Responsibility** | Traverse repository source files and generate language-specific AST structures in read-only mode. |
| **Intended Consumers** | Scanner engineers, AST developers, and language parser integrators. |
| **Scope** | `sdat/scanner/`, `sdat/ast/`, multi-language tree parsers. |
| **Source References** | `TRD.md` (§3), `sdat/scanner/scanner.py`, `AGENTS.md` (§1). |
| **Relationships** | Feeds [`signal-extractor-agent.md`](signal-extractor-agent.md); governed by [`delegation-policy.md`](delegation-policy.md). |

---

## 1. Overview & Operational Contract

The **AST Worker Agent** performs deterministic, **read-only** static analysis across target codebases. It operates directly on source files, extracting abstract syntax trees without compiling, executing, or modifying host code.

### Supported Language Parsers
- **Python:** Standard library `ast` module (supporting Python 3.10 through 3.13 syntax).
- **TypeScript / JavaScript:** Static syntax and import/export extraction.
- **Go / Java / Rust / PHP:** AST and symbol identification fixtures.

### Safety and Isolation Invariants
- Operates strictly in **read-only** mode on host filesystems.
- Enforces strict memory and parse time limits per file (default: 5.0 seconds).
- Silently ignores unparseable binary files or non-source assets without halting the worker.
