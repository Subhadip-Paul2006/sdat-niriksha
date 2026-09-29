# LAUNCH.md — From Concept to v0.1.0

**Goal:** Ship a working system-design audit tool on GitHub within 4 weeks.

---

## Week 1: Foundation (The Bedrock)

**Output:** 20 foundation concept files + directory structure

### Day 1–2: Setup
- Create the GitHub repo
- Write PHASES.md (project rules)
- Create directory structure
- Write first 3 concept files: F-01 caching, F-04 circuit breaker, F-20 security

### Day 3–5: Concept Marathon
- Write 5 concepts/day × 4 days = 20 concepts total
- Each concept = YAML frontmatter + definition + signals + smells + recommendations
- This is the most important work. Do it well.

### Day 6–7: First Agent Stubs
- Create directory structure for 20 F-agents
- Write agent.md templates (copy-paste, fill in specifics)
- Write basic orchestrator that dispatches all 20 agents and collects output

**Week 1 checkpoint:** All 20 foundation concepts written. 20 agent stubs exist. Orchestrator runs end-to-end on a simple test project.

---

## Week 2: First Vertical Slice

**Output:** Working audit on Python/FastAPI projects

### Day 8–9: Python Scanner
- Implement python_scanner.py
- Detect imports, function calls, decorators
- Emit structured signals JSON
- Write unit tests

### Day 10–11: Foundation Agents (Full Prompts)
- Write full agent.md for top 5 most important agents:
  - F-01 caching, F-04 circuit breaker, F-05 retries, F-13 rate limiting, F-20 security
- Each agent receives scanner signals, applies concept judgment, outputs JSON
- Test against 2 real FastAPI repos

### Day 12–13: Merger + Renderer
- Write merger.py (merge agent outputs, deduplicate, resolve conflicts)
- Write renderer.py (produce 3 markdown reports)
- Test: run full pipeline, verify output quality

### Day 14: Refine
- Find 2–3 real repos (FastAPI itself, a payment API, a ML service)
- Run the audit, inspect reports
- Fix false positives, add missing signals, tighten prompts
- Iterate until reports are genuinely useful

**Week 2 checkpoint:** `make audit` works. Three clean reports on real Python projects.

---

## Week 3: Classification + Research + Dynamic Dispatch

**Output:** Two-tier swarm with smart agent selection

### Day 15–16: Classifier
- Write classifier with 28 categories
- Test against repos of different types
- Verify correct category assignment

### Day 17: Research Agent
- Write peer analyzer + literature analyzer
- Set up trusted domain allowlist
- Implement content sanitization

### Day 18: Dynamic Dispatch
- Update orchestrator to read classification
- Implement agent map
- Wire F-01–F-20 as always-on
- Wire D-agents by classification

### Day 19: Domain Agents (First 5)
- D-01 API Design, D-02 Billing, D-03 Data Layer, D-21 Frontend, D-22 Backend

### Day 20–21: End-to-End Test + Polish
- Run full audit on diverse repos
- Verify correct agent dispatch
- Fix timing bugs
- Polish output formatting

**Week 3 checkpoint:** Two-tier swarm works. Research agent runs before swarm. Reports include peer analysis.

---

## Week 4: Scanner Expansion + Release Prep

**Output:** v0.1.0 ready to ship

### Day 22–23: More Scanners
- TypeScript scanner (React + Express)
- Go scanner
- That's enough for v0.1.0 — more languages in v0.2

### Day 24: Remaining Foundation Agents
- Complete the remaining F-agents (F-06 through F-03 that weren't done in Week 2)

### Day 25: Documentation
- Write CONTRIBUTING.md
- Write SECURITY.md
- Polish README with examples and screenshots

### Day 26: CI + Testing
- Set up GitHub Actions
- Run SDAT on itself (meta-audit!)
- Verify all tests pass

### Day 27: Community Prep
- Write announcement post (LinkedIn + Twitter)
- Prepare demo GIF/screenshots
- Add "How to Contribute" section

### Day 28: Tag v0.1.0 + Launch
- Tag the release
- Push to GitHub
- Announce

**Week 4 checkpoint:** v0.1.0 live on GitHub. Working audit on at least 3 language stacks.

---

## After v0.1.0

- v0.2: More language scanners, more domain agents, community contributions
- v0.3: IDE integration (VS Code extension, Claude Desktop plugin)
- v0.4: CI/CD integration (GitHub Action, PR comment bot)
- v1.0: Production-ready, used by 100+ repos

---

## The Golden Rule

> **Don't ship a feature that you haven't tested on at least 2 real repos.**

If you can't run it on real code and get useful output, it's not done.
