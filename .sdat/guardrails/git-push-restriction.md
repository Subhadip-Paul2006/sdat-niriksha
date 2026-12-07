# Git Push & Remote Mutation Prohibition Guardrail

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Enforce an absolute prohibition on automated git push operations, remote repository mutations, tag creations, or pull request emissions. |
| **Single Responsibility** | Guarantee that all autonomous agent changes remain strictly local, preserving complete human authority over remote repositories. |
| **Intended Consumers** | Autonomous coding agents (Claude Code, Antigravity, Gemini), CI/CD runner bots, and developer workflows. |
| **Scope** | Git operations, version control commands, remote repository interactions, and package publishing workflows. |
| **Source References** | `AI_INSTRUCTIONS.md` (Rule 14), `SECURITY.md` (Boundary T-3), `CONTRIBUTING.md`. |
| **Related Documents** | [`.sdat/guardrails/safety-boundaries.md`](safety-boundaries.md), [`.sdat/commands/release-commands.md`](../commands/release-commands.md), [`.sdat/workflows/release-workflow.md`](../workflows/release-workflow.md). |

---

## 1. The Git Push Prohibition Invariant (RULE 14)

SDAT enforces an uncompromising, non-negotiable safety guardrail across all autonomous agents: **The AI must NEVER execute remote git mutations.**

```
┌────────────────────────────────────────────────────────┐
│               CANONICAL AGENT WORKFLOW                 │
│                                                        │
│ Modify locally ──► Test locally ──► Show diff ──► STOP │
│                                                        │
│ (Remote pushes and PRs require EXPLICIT HUMAN ACTION)  │
└────────────────────────────────────────────────────────┘
```

Autonomous agents MUST NEVER:
1. Execute `git push` (with or without flags, upstream sets, or force arguments).
2. Execute `git push --force` or `git push --tags`.
3. Create, rename, or delete remote tracking branches (`git push origin :branch`).
4. Programmatically open, update, or merge GitHub Pull Requests via `gh pr create`, GitHub REST/GraphQL APIs, or CLI tools.
5. Create or push git tags or GitHub Releases.
6. Publish packages to PyPI, npm, Docker Hub, or any external package registry.

Even if active SSH credentials, GPG signing keys, or valid `GITHUB_TOKEN` values exist in the shell environment, automated remote emission is strictly forbidden.

---

## 2. Rationale & Human Authority

1. **Human Sovereignty:** The human maintainer retains 100% unilateral authority over what code is delivered to upstream remotes, reviewed in public pull requests, or published to end users.
2. **Blast Radius Containment:** Preventing automated git pushes ensures that any unforeseen defect, edge-case failure, or incomplete implementation remains strictly quarantined on the local machine where it can be inspected, corrected, or reverted without impacting teammates or CI pipelines.
3. **Branch Hygiene:** Feature branch workflows (such as `feature/sdat-ai-operating-system`) must be curated and verified locally before submission.

---

## 3. Permitted Local Git Operations

Autonomous agents ARE permitted to perform non-destructive, inspection-focused local git operations:

- `git status` / `git status --porcelain` / `git status --short`
- `git diff` / `git diff --staged` / `git diff origin/main`
- `git branch` (listing local branches)
- `git log` / `git log -n 5` / `git show`
- `git rev-parse HEAD`

### Restricted Local Git Operations
- Local commits (`git commit`) are permitted ONLY when explicitly instructed by the user or required by a staged workflow definition. Commits must never include secrets, untracked caches, or unverified changes.
- Branch switching (`git checkout`, `git switch`) is permitted only between designated local working branches.

---

## 4. Enforcement & Immediate Stop Condition

Any attempt by an automated agent or script to invoke `git push`, invoke `gh pr create`, or publish artifacts to external networks constitutes an immediate, critical safety breach.

If an agent encounters a command sequence containing `git push`:
- **STOP immediately.**
- Refuse execution of the push step.
- Report the local branch status and diff to the user, advising them to manually review and push if desired.
