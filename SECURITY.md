# Security Architecture & Threat Model — System Design Audit Tool (SDAT)

**Status:** Active — v0.1.0 security specification
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

SDAT runs against codebases that may be untrusted (forked OSS repos, hackathon teammates' projects). This document defines the trust model, threat boundaries, and defense invariants.

SDAT integrates with **[Archify](https://github.com/tt-a1i/archify)** for visualization. Archify operates as a post-processing layer that consumes SDAT's structured reports — it never accesses the target repository filesystem directly, maintaining the same security boundaries.

```mermaid
flowchart TD
    subgraph TRUSTED["✅ Trusted Zone"]
        TM["Your Local Machine"]
        AC["Agent CLI Config"]
        KB["SDAT Knowledge Base"]
        SDAT_R["SDAT Repository Itself"]
    end

    subgraph UNTRUSTED["⚠️ Untrusted Zone"]
        HR["Host Repository Source Code"]
        DEP["Host Dependencies<br/>(node_modules/, vendor/)"]
        ENV["Host .env / Secrets"]
        SUB["Host Subprocesses"]
    end

    subgraph BOUNDARIES["🔒 Security Boundaries"]
        T1["T-1: Filesystem<br/>Read-only, path-validated"]
        T2["T-2: AI Auditor<br/>Structured prompts, schema-validated"]
        T3["T-3: Git Remotes<br/>No remote operations"]
        T4["T-4: Secrets<br/>Skipped entirely"]
    end

    TRUSTED -->|validated crossing| BOUNDARIES
    BOUNDARIES -->|read-only access| UNTRUSTED

    subgraph ARCHIFY_SEC["🎨 Archify Security"]
        AP["Report Parser<br/>(no filesystem access)"]
        IR["IR Builder<br/>(no filesystem access)"]
        HTML["HTML Generator<br/>(self-contained)"]
    end
    BOUNDARIES -->|reports only| ARCHIFY_SEC
```

---

## 1. Trust Model

```
Trusted:                           Untrusted:
  Your local machine                 Any repository SDAT audits
  Your agent CLI config             Host repo source code
  The knowledge base (SDAT's own)   Host repo dependencies (node_modules/, vendor/)
  The SDAT repo itself              Any subprocess spawned by host code
  Archify (when bundled)            Any diagrams or reports from untrusted sources
```

**The cardinal rule:** SDAT reads from the target repo. It never executes host code. It never fetches from the internet on behalf of the host repo. It never trusts the host repo's own `.env`, secrets, or configuration files.

---

## 2. Trust Boundaries

### Boundary T-1: SDAT ↔ Host Repository Filesystem

| Direction | What crosses | Validation |
|-----------|-------------|------------|
| SDAT → Host | Writes `docs/audit/*.md` to target root | Path must be inside target root; directory must be `docs/audit/` exactly |
| SDAT → Host | Writes `.sdat-cache/` artifacts | Path must be inside target root |
| Host → SDAT | Source files read for scanning | Only standard project files (`.py`, `.ts`, etc.); `.env`, `*.key`, `*.pem` are skipped |
| SDAT → Host | Zero execution | No subprocess, no import, no `exec()`, no shell-out to target code |

**Enforcement:**
- Path canonicalization via `Path.resolve()` before every operation
- Every resolved path MUST be a subpath of the target root (str prefix check after `resolve()`)
- Drive roots (`C:\`, `D:\`, `/`) MUST raise `PermissionError` immediately
- Symlinks are resolved and checked against the target root; symlinks escaping the root raise `PermissionError`

### Boundary T-1.5: SDAT ↔ Archify Output

| Direction | What crosses | Validation |
|-----------|-------------|------------|
| SDAT → Archify | Markdown reports (structured text only) | No raw code snippets >8 lines |
| Archify → Output | Single-file HTML | Self-contained, no external resource loading |
| Archify → FS | Diagram files written to `docs/audit/diagrams/` | Path validated inside target root |

**Enforcement:**
- Archify receives only parsed, structured data from SDAT reports
- No raw host-repo content passes to Archify
- Generated HTML is self-contained (no external CDN scripts)
- Archify never reads host repo files directly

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
- Archify diagrams are generated from parsed reports, not raw source — no additional secret exposure

**Residual risk:** Medium. Users should still review reports before sharing. This is a user-side hygiene issue, not a tool bug.

### Threat T-6: DoS via Extremely Large Repos

**Attack vector:** A malicious repo with millions of tiny files or a single multi-GB file exhausts disk/memory during scanning.

**Likelihood:** Low.

**Mitigation:**
- `file_size_limit_mb: 5` in config — skips files over 5MB
- `max_files_per_scan: 50000` — stops scanning after 50k files
- File scanning is sequential (no parallel scanning by default) — bounded memory

**Residual risk:** Low.

### Threat T-7: Archify Malicious Diagram Content

**Attack vector:** A crafted audit report generates an Archify diagram containing malicious JavaScript in the self-contained HTML output.

**Likelihood:** Very Low. Archify's IR is schema-validated before rendering. Generated HTML uses a fixed, audited template with no user-injectable script paths.

**Mitigation:**
- Archify IR is validated against a strict JSON schema before rendering
- HTML template is hardcoded — no dynamic script injection
- All diagram data is rendered as SVG/Mermaid within a sandboxed context
- Output files are marked with a security advisory in the header

**Residual risk:** Minimal.

---

## 4. Invariants (Non-Negotiable)

These MUST hold at all times. Any violation is a bug, not a trade-off.

```mermaid
flowchart LR
    subgraph INV["🛡️ Security Invariants"]
        I1["INV-1<br/>Never execute host code"]
        I2["INV-2<br/>Never write outside<br/>docs/audit/ + .sdat-cache/"]
        I3["INV-3<br/>Never read secret files"]
        I4["INV-4<br/>Never perform remote Git ops"]
        I5["INV-5<br/>Never store secret values"]
        I6["INV-6<br/>Never access paths outside<br/>target root"]
        I7["INV-7<br/>Never use shell=True"]
        I8["INV-8<br/>Archify never reads<br/>host repo directly"]
    end

    subgraph ENFORCE["Enforcement Points"]
        E1["Scanner: pure-parsing libs"]
        E2["Orchestrator: path validation"]
        E3["Scanner: file extension allowlist"]
        E4["CLI: hardcoded allowlist"]
        E5["Schema: no secret fields"]
        E6["Orchestrator: resolve() + check"]
        E7["Subprocess: tokenized args"]
        E8["Archify: report-only input"]
    end

    I1 --> E1
    I2 --> E2
    I3 --> E3
    I4 --> E4
    I5 --> E5
    I6 --> E6
    I7 --> E7
    I8 --> E8
```

| # | Invariant | Enforcement |
|---|-----------|-------------|
| INV-1 | SDAT never executes code from the target repo | Scanner uses pure-parsing libraries only |
| INV-2 | SDAT never writes outside `docs/audit/` and `.sdat-cache/` | Path validation in orchestrator |
| INV-3 | SDAT never reads secret files | Allowlist of file extensions for scanning |
| INV-4 | SDAT never performs remote Git operations | Hardcoded CLI allowlist |
| INV-5 | SDAT never stores secret values in artifacts | No secret values in JSON schema |
| INV-6 | SDAT never accesses paths outside the target root | `resolve()` + subpath check |
| INV-7 | SDAT never invokes `shell=True` | `subprocess.run([...], shell=False)` everywhere |
| INV-8 | Archify never reads host repo files directly | Archify consumes only parsed SDAT reports |

---

## 5. Secrets Handling

### What SDAT detects

The scanner identifies *signals* about secret-management patterns (e.g., "no secret management framework found", "credentials loaded from environment variables"). These are system-design *concepts*, not the secrets themselves.

### What SDAT does NOT do

- It does NOT extract, log, or display secret values
- It does NOT parse `.env` files to check for missing variables
- It does NOT store code snippets longer than 8 lines
- It does NOT pass raw source code to the AI auditor (only parsed signals)
- Archify diagrams are generated from parsed findings, not raw source

### User responsibility

If a code snippet in a misconfiguration report contains what looks like a real credential, the user must:
1. Rotate the credential immediately
2. Fix the underlying code
3. Re-run the audit
4. Regenerate any shared Archify diagrams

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

**Optional (Archify integration):**

```
mermaid-py         (diagram rendering)
jinja2             (HTML template rendering)
```

**Process:**
- Pin exact versions in `pyproject.toml`
- `pip install --require-hashes` in CI
- Dependabot enabled on the repo
- Monthly `pip audit` in CI
- Monthly `npm audit` for Archify frontend assets (if bundled)

---

## 7. Security Review Checklist (Per Phase)

Before marking any phase as complete, verify:

- [ ] All new code paths validated against INV-1 through INV-8
- [ ] No new `.env` or config file introduces real secrets
- [ ] No new subprocess invocation without `shell=False`
- [ ] No new filesystem access without path validation
- [ ] No new external network calls (unless explicitly authorized)
- [ ] `tests/` includes at least one security test per new module
- [ ] No secrets in `git diff` or `git log`
- [ ] If Archify integration added: Archify receives only parsed reports, never raw source
- [ ] If Archify integration added: Generated HTML is self-contained with no external resource loading

---

## 8. Compliance Considerations

SDAT helps projects meet compliance requirements by detecting security-relevant system-design gaps:

```mermaid
flowchart TD
    subgraph SDAT["SDAT Security Detection"]
        S1["🔐 Authentication Patterns<br/>(OAuth2, JWT, mTLS)"]
        S2["🛡️ Input Validation<br/>(sanitization, rate limiting)"]
        S3["🔒 Secret Management<br/>(vault, env vars, KMS)"]
        S4["📋 Audit Logging<br/>(structured logs, immutability)"]
        S5["🌐 Network Security<br/>(CORS, WAF, DDoS)"]
        S6["🔍 Threat Modeling<br/>(attack surfaces, mitigations)"]
    end

    subgraph COMPLIANCE["Compliance Frameworks"]
        C1["SOC 2 Type II<br/>Audit logging, access control, encryption"]
        C2["HIPAA<br/>Audit trails, access controls, data encryption"]
        C3["GDPR<br/>Data minimization, consent, right to delete"]
        C4["PCI DSS<br/>Network segmentation, logging, encryption"]
        C5["ISO 27001<br/>Risk management, access control, incident response"]
    end

    S1 & S2 & S3 & S4 & S5 & S6 -.->|supports| C1 & C2 & C3 & C4 & C5
```

| Framework | SDAT Concepts That Help |
|-----------|------------------------|
| SOC 2 Type II | Audit logging, access control, encryption in transit, availability monitoring |
| HIPAA | Audit trails, access controls, data encryption, PHI handling patterns |
| GDPR | Data minimization patterns, consent management, right-to-delete implementations |
| PCI DSS | Network segmentation, WAF rules, encryption at rest, logging |
| ISO 27001 | Risk management patterns, access control, incident response infrastructure |
