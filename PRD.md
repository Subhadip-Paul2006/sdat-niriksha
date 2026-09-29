# Product Requirements Document — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned (Phase 0 / 1) — no production code exists yet
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

---

## 1. Product Vision

A drop-in system-design auditor that turns any codebase — yours, a fork, a hackathon starter, a friend's half-finished project — into three readable reports:

1. **Inventory** — what's already there
2. **Gaps** — what's missing
3. **Misconfigurations** — what's fragile

The tool runs locally, requires no API keys, and works against any project regardless of language stack.

---

## 2. Target Users

### Primary Personas

| Persona | Description | Core Need |
|---------|-------------|-----------|
| **OSS Contributor** | A developer contributing to an unfamiliar open-source repo | "Tell me where the system-design risk is before I touch anything" |
| **Hackathon Participant** | A developer forking a starter repo under time pressure | "Show me what's missing so I can prioritize the architectural work" |
| **Code Reviewer / Mentor** | A senior engineer auditing a junior's or friend's project | "Give me a checklist of what's wrong so I don't have to grep the whole codebase" |
| **System-Design Learner** | A developer studying for interviews or building intuition | "Show me how system-design concepts map onto real code" |

### Anti-Personas (Explicitly NOT Target Users)

- Enterprises requiring SOC2 / ISO27001 compliance certifications
- Teams needing real-time, deployed monitoring (use Datadog / New Relic / Sentry)
- Users looking for auto-fix capabilities (this tool only reports; it never modifies)

---

## 3. Core Use Cases

### UC-1: First-Time Onboarding to an OSS Repo

> Subhadip forks `github.com/example/cool-project` to contribute a caching layer. He needs to know: is there already a cache? Is Redis used correctly? Where are the query bottlenecks?

**Flow:**
1. Fork repo
2. Add SDAT as submodule
3. Run `make audit`
4. Read `02-gaps.md` and `03-misconfigurations.md`
5. Plan implementation work based on priority-tagged findings

### UC-2: Hackathon Audit Before Building

> Subhadip joins a 48-hour hackathon. His team forked a Next.js + FastAPI starter. He wants to know what architectural work is needed before they start coding features.

**Flow:**
1. Add SDAT to the forked starter
2. Run `make audit` — full report in under 5 minutes
3. Distribute `02-gaps.md` to the team as the "architectural backlog"
4. Build features, re-run audit periodically

### UC-3: Pre-PR Architectural Review

> Subhadip is about to open a PR on a friend's repo. He runs SDAT to make sure he hasn't introduced a misconfiguration.

**Flow:**
1. Run SDAT before opening PR
2. Verify `03-misconfigurations.md` doesn't contain his changes
3. Open PR with confidence

### UC-4: Self-Learning via Comparison

> Subhadip audits five well-known open-source projects and diffs their reports to learn how different teams solve the same architectural problems.

**Flow:**
1. Run SDAT on each project
2. Compare `01-inventory.md` across projects
3. Build a personal mental model of common patterns

---

## 4. Functional Requirements

### FR-1: Submodule Installation

The tool MUST install as a Git submodule without modifying any other file in the host repository beyond `.gitmodules`.

### FR-2: Multi-Language Static Scanning

The tool MUST ship language adapters for at minimum: Python, TypeScript / JavaScript (Node.js), Go, PHP, Java/Kotlin, Ruby, plus frontend frameworks (React, Next.js, Vue, Svelte, Angular).

### FR-3: Knowledge Base Versioning

The tool MUST ship a versioned knowledge base of system-design concepts in a structured, human-readable format. The knowledge base MUST be semver-versioned and bundled with each release (no remote fetch required).

### FR-4: AI Audit Invocation

The tool MUST provide a script (`run.sh` / `make audit`) that:
1. Runs all relevant language scanners against the target directory
2. Produces a `signals.json` artifact
3. Invokes the configured AI auditor agent with the signals + knowledge base
4. Captures the agent's structured decisions as `decisions.json`
5. Renders three markdown reports into `docs/audit/`

### FR-5: Three-Report Deliverable

The tool MUST produce exactly three reports, in this order:
- `01-inventory.md`
- `02-gaps.md`
- `03-misconfigurations.md`

Each report MUST cite file paths and (where possible) line numbers as evidence.

### FR-6: Provider-Agnostic AI Auditor

The tool MUST support plugging in any AI coding agent that can read files and execute a script. The reference implementations MUST include adapters for at least: Claude Code, Cursor, Google Anti-gravity, and a local Ollama-based auditor.

### FR-7: Deterministic Rendering

The renderer MUST be deterministic: given the same `decisions.json`, it MUST produce byte-identical output. No LLM calls during rendering.

### FR-8: Offline Operation

The tool MUST function fully without network access for the scanner and renderer layers. The AI auditor layer may optionally use a cloud LLM, but the tool MUST remain 100% operational when `LLM_PROVIDER=none`.

### FR-9: Read-Only Behavior

The tool MUST NOT modify any file in the target repository other than writing the three reports to `docs/audit/` and the two intermediate artifacts (`signals.json`, `decisions.json`) to its own output directory.

### FR-10: No Remote Side Effects

The tool MUST NOT push to Git, create branches, open pull requests, or perform any remote operation under any circumstance.

---

## 5. Non-Functional Requirements

### NFR-1: Performance

Scanning a 100k-line repository MUST complete in under 60 seconds on a modern laptop. Full audit (including AI auditor) MUST complete in under 10 minutes.

### NFR-2: Portability

The tool MUST run on Linux, macOS, and Windows. Path handling MUST be cross-platform (no hardcoded `/` or `\` separators).

### NFR-3: Reliability

Scanner output MUST be deterministic for a given repository state (no timestamps, no randomness). The tool MUST NOT crash on malformed source files — it MUST skip them and log a warning.

### NFR-4: Maintainability

The knowledge base MUST be editable as plain markdown files. Adding a new concept MUST NOT require writing any Python or shell code.

### NFR-5: Auditability

Every finding in every report MUST be traceable back to:
1. The signal in `signals.json` that triggered the check
2. The knowledge-base entry that defines the concept
3. The file path and line range cited as evidence

### NFR-6: Safety

The tool MUST refuse to run on the host repository root (`/`, `C:\`, etc.). The tool MUST refuse to write reports outside the target repository's `docs/audit/` directory.

### NFR-7: Extensibility

Adding a new language adapter MUST require only writing one scanner module under `scanners/<language>.py` and registering it in `scanners/registry.yaml`. No changes to the orchestrator, AI auditor, or renderer required.

---

## 6. Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Concept coverage | ≥ 95% of the curated knowledge base is checked on every audit | Decisions emitted / concepts in KB |
| False-positive rate on Misconfigurations report | < 20% as judged by sampled manual review | Quarterly manual audit of 10 runs |
| Time to first report (100k LOC repo) | < 10 minutes | `make audit` wall-clock |
| Language coverage | All 7 listed languages ship with stable adapters | Phase completion checklist |
| Onboarding friction | `make audit` works without reading docs | "5-minute usability test" with 3 fresh users |

---

## 7. Out of Scope (Explicitly Excluded)

- ❌ Auto-fixing code
- ❌ Real-time runtime monitoring
- ❌ Cloud-hosted SaaS offering
- ❌ Native GUI / desktop application
- ❌ IDE plugins (VS Code, JetBrains)
- ❌ Code generation or refactoring suggestions in the output (we only diagnose)
- ❌ Telemetry, analytics, or any data exfiltration from the host repo

---

## 8. Open Questions

1. Should the AI auditor also produce a fourth "Architecture Summary" report (1-page narrative)? — Deferred to Phase 7.
2. Should we ship a "diff-against-prior-run" feature? — Deferred to Phase 8.
3. Should the knowledge base be a separate repo (submodule-of-submodule) for community contributions? — Deferred to Phase 11.