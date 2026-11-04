# Security, Privacy & Boundary Protection

This document outlines the security architecture, data handling practices, and privacy guarantees implemented by **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. Core Security Guarantees

SDAT is designed with enterprise security constraints in mind:

1. **Read-Only Target Operation:**
   - SDAT treats the target audited codebase as strictly read-only.
   - It **never** modifies, formats, rewrites, or deletes files in the target project.
   - All reports, caches, and telemetry are written strictly to explicit output directories (defaulting to `docs/audit` or `--output-dir`).
2. **Drive Root & Path Traversal Defense:**
   - In [`sdat/orchestrator.py`](file:///d:/SDAT/sdat/orchestrator.py), `_resolve_target()` validates all target paths before execution.
   - Any attempt to target drive roots (such as `C:\` on Windows or `/` on Unix) or empty roots raises a `PermissionError` and immediately aborts the audit.
3. **Automated Secret & Key Exclusions:**
   - The file discovery engine ([`sdat/orchestrator.py:is_secret_file`](file:///d:/SDAT/sdat/orchestrator.py)) automatically rejects and ignores sensitive files before any scanner reads them.

### Blocked Secret Patterns

The following filenames and extensions are permanently ignored:

- **Forbidden Basenames:** `.env`, `.env.local`, `.env.production`, `.env.staging`, `.env.test`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`.
- **Forbidden Extensions:** `.key`, `.pem`, `.p12`, `.pfx`, `.pkcs12`, `.keystore`, `.jks`.

---

## 2. Privacy & Data Flow Analysis

### Default Mode: 100% Offline & Deterministic

When running in default configuration (`auditor.provider: none`):
- **Zero Network Packets:** No network sockets are opened to external hosts.
- **Local AST Analysis:** Code parsing occurs entirely in local memory via standard language AST parsers.
- **No Analytics / No Phone-Home:** SDAT contains zero external analytics, telemetry pings, or user tracking.

### AI-Enriched Mode: Strict Token Budgeting & Redaction

When an AI provider is explicitly activated:

| Data Type | Sent to Provider? | Safeguards & Constraints |
|:----------|:-----------------:|:-------------------------|
| Full Source Code Files | **NO** | Only individual code snippets matching known patterns are extracted. |
| Code Snippets | **YES (Partial)** | Capped at a maximum of 8 lines per finding; strictly bounded by `context_budget_tokens: 4000`. |
| Passwords, Keys, Tokens | **NO** | Filtered by `is_secret_file()` and AST regex sanitizers. |
| Concept Names & Statuses | **YES** | Public distributed systems concepts (e.g. `core.caching`, `core.retries`). |
| System Usernames & Paths | **NO** | Paths are normalized relative to the target root. |

---

## 3. Credential Hygiene & Environment Isolation

- **No Hardcoded Keys:** SDAT source code, configuration files, and test suites contain zero embedded API tokens or private keys.
- **Environment Resolution:** Provider keys (`OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc.) are resolved strictly from the process environment (`os.environ`).
- **Redacted Telemetry:** The `telemetry.json` file records provider health and execution duration, but explicitly redacts credentials (`"api_key_set": true`, without the key value).

---

## 4. Reporting Security Vulnerabilities

If you discover a security vulnerability or secret leakage bug in SDAT:

1. **Do not create a public GitHub issue.**
2. Consult [`SECURITY.md`](../SECURITY.md) for confidential disclosure instructions.
3. Contact the maintainer privately to allow responsible patch development and coordination before public disclosure.
