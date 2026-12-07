# Multi-Language AST Scanning Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for the SDAT multi-language Abstract Syntax Tree (AST) scanning capability, detailing parser architectures, node traversal algorithms, syntax error recovery, and language coverage across Python, TypeScript, Go, Rust, C/C++, PHP, and Java. |
| **Scope** | `sdat/scanners/`, `sdat/scanners/base.py::LanguageScanner`, `sdat/scanners/registry.py::ScannerRegistry`. |
| **Intended Consumers** | Scanner authors, compiler engineers, static analysis contributors, and language tooling maintainers. |
| **Source References** | `sdat/scanners/base.py` (lines 1–59), `sdat/scanners/registry.py` (lines 1–95), `sdat/scanners/python.py`, `sdat/scanners/typescript.py`. |
| **Relationships** | Feeds into [`evidence-extraction.md`](evidence-extraction.md); coordinated by [`../workflows/audit-workflow.md`](../workflows/audit-workflow.md); audited by [`../hooks/post-scan-hook.md`](../hooks/post-scan-hook.md). |

---

## 1. Executive Summary & Scanning Philosophy

The Abstract Syntax Tree (AST) scanning subsystem forms the initial static analysis engine of SDAT (NIRĪKṢĀ). AST scanning parses source code into structured syntax trees, traversing syntactic nodes to extract raw structural facts without executing target code or invoking external runtime environments.

### Guiding Axiom
> *"A programming language describes how code is written, never what the system does."*

Language scanners are completely decoupled from architectural interpretations. A scanner never evaluates whether a pattern is "good" or "bad"; its sole responsibility is extracting high-fidelity structural observations (imports, class definitions, function calls, decorators, configuration values) into normalized records.

```mermaid
flowchart TD
    SRC["Target Source Files (.py, .ts, .go, .rs, .c, .php, .java)"] --> PRE["File Filter & Size Bound Check (<=5MB)"]
    PRE --> PARSE{"Language Parser Engine"}
    PARSE -- Python --> PY_AST["Standard library ast module (ast.parse)"]
    PARSE -- TypeScript / JS --> TS_PARSE["Tree-sitter TypeScript Grammar"]
    PARSE -- Go --> GO_PARSE["Tree-sitter Go Grammar"]
    PARSE -- Rust --> RS_PARSE["Tree-sitter Rust Grammar"]
    PARSE -- C / C++ --> CPP_PARSE["Tree-sitter C/C++ Grammar"]
    PARSE -- PHP --> PHP_PARSE["Tree-sitter PHP Grammar"]
    PARSE -- Java --> JAVA_PARSE["Tree-sitter Java Grammar"]

    PY_AST & TS_PARSE & GO_PARSE & RS_PARSE & CPP_PARSE & PHP_PARSE & JAVA_PARSE --> TRAVERSE["Node Traversal & Syntax Pattern Extraction"]
    TRAVERSE --> EMIT["Raw Structural Observations"]
```

---

## 2. Multi-Language Scanner Architecture

The scanner subsystem defines a unified interface in `sdat/scanners/base.py::LanguageScanner`:

```python
class LanguageScanner(Protocol):
    def discover_files(self, root: Path, exclude_dirs: list[str]) -> list[Path]: ...
    def extract_evidence(self, files: list[Path]) -> list[EvidenceFact]: ...
    def scan_file_evidence(self, file_path: Path) -> list[EvidenceFact]: ...
```

All scanners register with `ScannerRegistry` (`sdat/scanners/registry.py`), which manages lifecycle instantiation, file extension routing, and concurrency.

### Supported Language Coverage

| Language | Primary Parser Engine | Extensions Scanned | Extracted AST Node Types |
|:---|:---|:---|:---|
| **Python** | Standard library `ast` | `.py`, `.pyi` | `Import`, `ImportFrom`, `Call`, `FunctionDef`, `ClassDef`, `AsyncFunctionDef`, `Decorator`, `Assign` |
| **TypeScript / JS** | Tree-sitter `tree-sitter-typescript` | `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs` | `import_statement`, `call_expression`, `class_declaration`, `decorator`, `interface_declaration` |
| **Go** | Tree-sitter `tree-sitter-go` | `.go` | `import_declaration`, `call_expression`, `type_declaration`, `struct_type`, `interface_type` |
| **Rust** | Tree-sitter `tree-sitter-rust` | `.rs` | `use_declaration`, `call_expression`, `struct_item`, `trait_item`, `macro_invocation`, `impl_item` |
| **C / C++** | Tree-sitter `tree-sitter-cpp` | `.c`, `.cpp`, `.cc`, `.h`, `.hpp` | `preproc_include`, `call_expression`, `class_specifier`, `function_definition` |
| **PHP** | Tree-sitter `tree-sitter-php` | `.php` | `namespace_use_declaration`, `function_call_expression`, `class_declaration`, `attribute` |
| **Java** | Tree-sitter `tree-sitter-java` | `.java` | `import_declaration`, `method_invocation`, `class_declaration`, `annotation` |

---

## 3. Node Traversal & Syntactic Extraction Mechanics

### Python AST Traversal Example
In Python, SDAT utilizes a specialized `ast.NodeVisitor` (`PythonScanner`):
- **Import Resolution:** Detects both absolute (`import redis`) and relative/aliased forms (`from tenacity import retry as rty`).
- **Call Introspection:** Analyzes `Call` nodes to inspect:
  - Target callable identifier (`client.set`, `requests.post`, `jwt.decode`).
  - Positional arguments and keyword arguments (e.g. checking if `timeout` or `ex` keywords are present).
  - Scope nesting (module level, class body, enclosing function name).
- **Decorator Detection:** Traverses `decorator_list` on functions and classes (e.g. `@retry`, `@circuit_breaker`, `@app.get`).

### Tree-sitter S-Expression Query Mechanics
For compiled and curly-brace languages, Tree-sitter query expressions extract target nodes deterministically:

```scheme
;; Extract call expressions with member access in TypeScript / Go
(call_expression
  function: (member_expression
    object: (identifier) @caller
    property: (property_identifier) @method)
  arguments: (arguments) @args)
```

---

## 4. Error Resilience & Boundary Constraints

1. **Syntax Error Resilience:**
   - If target code contains syntax errors (e.g. unfinished editing, invalid language dialect), the scanner catches parsing exceptions (`SyntaxError`, Tree-sitter parse errors) locally.
   - The scanner skips the invalid file, logs an informational warning, and continues scanning remaining files without crashing the audit.

2. **File Size Boundaries:**
   - Files exceeding `SDATConfig.file_size_limit_mb` (default: 5MB) are excluded to prevent AST memory spikes.
   - Minified files (e.g. `bundle.min.js`, single-line files exceeding 10,000 characters) are detected and pruned.

3. **Symlink Boundary Protection:**
   - Scanners follow paths strictly within the authorized project directory root, preventing symlink traversal attacks outside the target perimeter.

4. **Thread Safety & Performance:**
   - AST node traversal is 100% read-only and thread-safe.
   - Parsing of independent files executes across thread pools bounded by `SDATConfig.max_workers`.
