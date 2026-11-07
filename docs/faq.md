# Frequently Asked Questions (FAQ) — SDAT / NIRĪKṢĀ

This document answers common questions from software engineers, architects, and DevOps teams evaluating and using **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## General Questions

### 1. What is SDAT and what problem does it solve?
SDAT is an open-source, deterministic architecture auditor for real-world software systems. While conventional linters (like ESLint, Ruff, or SonarQube) check code syntax, style, and known CVE vulnerabilities, SDAT audits **distributed systems design patterns**—such as circuit breakers, retry strategies with exponential backoff and jitter, connection pool isolation, caching TTL and eviction, idempotency keys, and rate limiters.

### 2. What does "NIRĪKṢĀ" mean?
**NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा*)** is the internal Sanskrit codename for the System Design Audit Tool. It translates roughly to *"system design inspection and deep architectural observation."* Both the `sdat` and `niriksha` commands point to the same CLI executable.

### 3. What is the difference between `sdat` and `niriksha` CLI commands?
There is no difference in behavior. Both are registered console entry points installed by the `sdat-niriksha` package:
```bash
sdat audit .
# is 100% equivalent to:
niriksha audit .
```

---

## Architecture & Determinism

### 4. Does SDAT require an AI model or internet connection to run?
**No.** SDAT's core audit engine is **100% offline and deterministic**. By default (`auditor.provider: none`), SDAT uses AST scanners, the Common Evidence Model (CEM), and canonical signal rules without making any network calls or calling any LLM APIs. AI is strictly an **optional enhancement layer** for generating narrative remediation cards and plain-language summaries.

### 5. What is the "Zero False-PASS" principle?
A core rule in SDAT is: **"Names are clues; behavior is evidence."**
Superficial tools often emit a false "PASS" simply because a file or class contains the word `Cache` or `Retry`. SDAT looks for concrete AST execution—such as client instantiation and method invocations with arguments.
Furthermore, operational concepts that cannot be proven from static source code alone (such as P99 tail latency SLAs, connection pool exhaustion under load, or distributed lock contention) are categorized as `REQUIRES_EXTERNAL_EVIDENCE`, never as a false `IMPLEMENTED`.

### 6. Why did a concept show as `REQUIRES_EXTERNAL_EVIDENCE` instead of `IMPLEMENTED`?
Certain system design guarantees depend on live runtime behavior, traffic volume, or operational conditions. For example, you can statically verify that a connection pool is initialized with `max_connections=20`, but you cannot statically verify that the pool never exhausts under production load. To avoid giving engineers a false sense of security, SDAT requires external telemetry facts (such as Prometheus metrics or APM logs) to mark runtime-dependent concepts as `IMPLEMENTED`.

---

## Security & Privacy

### 7. Does SDAT ever modify or touch my target codebase?
**No.** SDAT operates in **strictly read-only mode** on the target repository. It never writes temporary files, modifies source code, or executes build scripts in the audited project. All reports and telemetry are written to the configured output directory (default: `<target>/.sdat/reports/<run-id>` or `--output-dir`).

### 8. Does SDAT transmit my source code to external servers?
**No.** In default offline mode, zero data leaves your local machine.
If you explicitly enable a cloud AI provider (e.g. OpenRouter, Anthropic, or OpenAI), SDAT sends only small, sanitized AST code snippets (capped at 8 lines per finding) within a strict token ceiling (`4,000 tokens`). Secret files (`.env*`, `*.pem`, `*.key`, `id_rsa*`) are permanently excluded and never read. If you require zero external transmission while using AI, you can use **Ollama** with local open-weights models (e.g. `qwen2.5-coder`).

---

## Languages & Compatibility

### 9. Which programming languages are supported?
SDAT provides built-in AST and token scanners for 7 languages:
- **Python** (via native `ast`)
- **TypeScript / JavaScript** (via Babel/token parser)
- **Go** (via Go AST parser)
- **Rust** (via syntax & Cargo parser)
- **Java / Kotlin** (via structural scanner)
- **C / C++** (via preprocessor and symbol scanner)
- **PHP** (via token and include scanner)

### 10. Can SDAT audit polyglot monorepos?
**Yes.** SDAT runs all enabled scanners against the target directory. If your repository contains a Python FastAPI backend, a TypeScript React frontend, and a Go background worker, SDAT correlates evidence across all three languages into a single unified audit report.

---

## CI/CD & Integration

### 11. How do I run SDAT in CI/CD pipelines?
Use the `--non-interactive` flag to fail fast without prompting:
```bash
sdat audit . --no-ai --non-interactive --output-dir reports/audit
```
SDAT returns standard exit codes:
- `0`: Audit succeeded with no critical misconfigurations.
- `1`: Critical architectural misconfigurations found or fatal execution error.
- `2`: CLI usage syntax error.

### 12. Where are audit reports generated?
By default, reports are written to:
- `01-inventory.md`: Discovered architectural patterns.
- `02-gaps.md`: Missing canonical capabilities.
- `03-misconfigurations.md`: Antipatterns and fragile configurations.
- `04-remediation.md`: Actionable fix steps and code snippets.
- `index.html`: Standalone interactive HTML5 dashboard.
- `telemetry.json`: Machine-readable audit metrics for CI/CD gates.
