# Security Architecture & Threat Model — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned (Phase 0 / 1)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

SDAT runs against codebases that may be untrusted (forked OSS repos, hackathon teammates' projects). This document defines the trust model, threat boundaries, and defense invariants.

---

## 1. Trust Model

```
Trusted:                           Untrusted:
  Your local machine                 Any repository SDAT audits
  Your agent CLI config             Host repo source code
  The knowledge base (SDAT's own)   Host repo dependencies (node_modules/, vendor/)
  The SDAT repo itself              Any subprocess spawned by host code
```

**The cardinal rule:** SDAT reads from the target repo. It never executes host code. It never fetches from the internet on behalf of the host repo. It never trusts the host repo's own `.env`, secrets, or configuration files.

---

## 2. Trust Boundaries

### Boundary T-1: SDAT ↔ Host Repository Filesystem

| Direction | What crosses | Validation |
|-----------|-------------|------------|
| SDAT → Host | Writes `docs/audit/*.md` to target root | Path must be inside target root; directory must be `docs/audit/` exactly |
| Host → SDAT | Source files read for scanning | Only standard project files (`.py`, `.ts`, etc.); `.env`, `*.key`, `*.pem` are skipped |
| SDAT → Host | Zero execution | No subprocess, no import, no `exec()`, no shell-out to target code |

**Enforcement:**
- Path canonicalization via `Path.resolve()` before every operation
- Every resolved path MUST be a subpath of the target root (str prefix check after `resolve()`)
- Drive roots (`C:\`, `D:\`, `/`) MUST raise `PermissionError` immediately
- Symlinks are resolved and checked against the target root; symlinks escaping the root raise `PermissionError`

### Boundary T-2: SDAT ↔ AI Auditor CLI

| Direction | What crosses | Validation |
|-----------|-------------|------------|
| SDAT → Auditor | Structured prompts (JSON schema + signals) | Prompts contain only SDAT's own data — no host-repo values are injected into prompts beyond file paths and code snippets |
| Auditor → SDAT | JSON responses | Validated against `schema-decision.json`; malformed output is rejected |

**Enforcement:**
- Only allowlisted CLI tools may be invoked (hardcoded in `auditor/adapters/`)
- All invocations use `subprocess.run([...], shell=False)` with a tokenized arg list
- Environment variables are stripped from subprocess invocation; only `PATH` and adapter-specific vars are set explicitly

### Boundary T-3: SDAT ↔ Host Repository Git Remotes

SDAT MUST NOT execute:
- `git push`, `git push --force`, `git push --all`
- `git remote add`, `git remote set-url`
- `gh pr create`, `gh pr merge`, `git request-pull`
- Any command that mutates remote state

This is enforced at the CLI wrapper level — only `git` commands for local inspection (`log`, `diff`, `status`, `rev-parse`) are allowed in the executor.

### Boundary T-4: SDAT ↔ Secrets

SDAT MUST NOT:
- Read `.env`, `.env.*`, `*.env` files during scanning
- Read `*.pem`, `*.key`, `*.pkcs12`, `id_rsa*`, `id_ed25519*` files
- Store any secret value in `.sdat-cache/` or `docs/audit/`
- Echo environment variable values to stdout

---

## 3. Threat Model

### Threat T-1: Malicious Source Code in Host Repo

**Attack vector:** The audited repository contains obfuscated or hidden code that attempts to exploit the scanner. For example, a Python file with a crafted import that triggers code execution when tree-sitter parses it.

**Likelihood:** Low. Tree-sitter parses only; it does not execute code. Python `ast` parser is similarly safe.

**Mitigation:** All scanners use pure-parsing libraries (tree-sitter, regex). No scanner executes the target language's runtime. Files are opened in read-only text mode.

**Residual risk:** Minimal. The `tree-sitter` C library has had parser-confusion bugs in the past (CVE-2023-46849). Pin tree-sitter versions in `pyproject.toml` and update regularly.

### Threat T-2:  via Host Repo Content

**Attack vector:** A `.md` file in the host repo contains crafted text designed to manipulate the AI auditor into generating incorrect findings or leaking information.

**Likelihood:** Low-Medium. LLMs can be influenced by carefully crafted input.

**Mitigation:**
- The AI auditor receives a structured prompt built by SDAT, not raw host repo content
- Only code snippets and file paths (not free-text repo content) are passed to the LLM
- LLM output is validated against a strict JSON schema; free-form prose is rejected
- The orchestrator enforces a maximum context budget

**Residual risk:** Low. Schema validation and limited context prevent meaningful injection.

### Threat T-3: Path Traversal via Malicious Filenames

**Attack vector:** A file in the target repo is named `../../etc/passwd.py` or similar, attempting to make the scanner write outside the target root.

**Likelihood:** Low. Git doesn't allow such filenames. Filesystems may allow them, but tree-sitter and `pathlib` handle them.

**Mitigation:** Every file path is resolved with `Path.resolve()` and checked with `str(target_root) in resolved_path` before any I/O. Symlink resolution is checked too.

**Residual risk:** Minimal.

### Threat T-4: Dependency Confusion in Scanners

**Attack vector:** An attacker publishes a package with the same name as a scanner dependency, poisoning the pip install.

**Likelihood:** Low. SDAT has minimal dependencies (tree-sitter bindings, Jinja2, PyYAML, pydantic).

**Mitigation:** Pin exact versions in `pyproject.toml`. Use `pip hash` mode for CI. Keep dependency count minimal.

**Residual risk:** Low.

### Threat T-5: Credential Leakage via Audit Reports

**Attack vector:** A misconfiguration finding includes a code snippet containing a real API key. If the report is shared publicly, the key leaks.

**Likelihood:** Medium. Users may not notice secrets in code before running SDAT.

**Mitigation:**
- SDAT skips `.env`, `*.key`, `*.pem` files entirely (not even read)
- SDAT does NOT include full file contents in reports — only short snippets (max 8 lines)
- The renderer does NOT include full file paths that would expose host-repo structure
- `docs/audit/` is in `.gitignore` by default — reports don't get committed accidentally

**Residual risk:** Medium. Users should still review reports before sharing. This is a user-side hygiene issue, not a tool bug.

### Threat T-6: DoS via Extremely Large Repos

**Attack vector:** A malicious repo with millions of tiny files or a single multi-GB file exhausts disk/memory during scanning.

**Likelihood:** Low.

**Mitigation:**
- `file_size_limit_mb: 5` in config — skips files over 5MB
- `max_files_per_scan: 50000` — stops scanning after 50k files
- File scanning is sequential (no parallel scanning by default) — bounded memory

**Residual risk:** Low.

---

## 4. Invariants (Non-Negotiable)

These MUST hold at all times. Any violation is a bug, not a trade-off.

| # | Invariant | Enforcement |
|---|-----------|-------------|
| INV-1 | SDAT never executes code from the target repo | Scanner uses pure-parsing libraries only |
| INV-2 | SDAT never writes outside `docs/audit/` and `.sdat-cache/` | Path validation in orchestrator |
| INV-3 | SDAT never reads secret files | Allowlist of file extensions for scanning |
| INV-4 | SDAT never performs remote Git operations | Hardcoded CLI allowlist |
| INV-5 | SDAT never stores secret values in artifacts | No secret values in JSON schema |
| INV-6 | SDAT never accesses paths outside the target root | `resolve()` + subpath check |
| INV-7 | SDAT never invokes shell=True | `subprocess.run([...], shell=False)` everywhere |

---

## 5. Secrets Handling

### What SDAT detects

The scanner identifies *signals* about secret-management patterns (e.g., "no secret management framework found", "credentials loaded from environment variables"). These are system-design *concepts*, not the secrets themselves.

### What SDAT does NOT do

- It does NOT extract, log, or display secret values
- It does NOT parse `.env` files to check for missing variables
- It does NOT store code snippets longer than 8 lines

### User responsibility

If a code snippet in a misconfiguration report contains what looks like a real credential, the user must:
1. Rotate the credential immediately
2. Fix the underlying code
3. Re-run the audit

---

## 6. Dependency Security

**Current dependency list (Phase 0/1 minimal set):**

```
tree-sitter        (AST parsing for all languages)
tree-sitter-python (Python grammar)
tree-sitter-typescript (TS/JS grammars — multiple packages)
tree-sitter-go
tree-sitter-php
tree-sitter-java
tree-sitter-kotlin
tree-sitter-ruby
jinja2             (rendering)
pyyaml             (config + KB index)
pydantic           (data models)
click              (CLI)
```

**Process:**
- Pin exact versions in `pyproject.toml`
- `pip install --require-hashes` in CI
- Dependabot enabled on the repo
- Monthly `pip audit` in CI

---

## 7. Security Review Checklist (Per Phase)

Before marking any phase as complete, verify:

- [ ] All new code paths validated against INV-1 through INV-7
- [ ] No new `.env` or config file introduces real secrets
- [ ] No new subprocess invocation without `shell=False`
- [ ] No new filesystem access without path validation
- [ ] No new external network calls (unless explicitly authorized)
- [ ] `tests/` includes at least one security test per new module
- [ ] No secrets in `git diff` or `git log`
