# AGENTS.md — Agent Contract for SDAT Swarm

**Version:** 2.0.0 (Two-Tier Swarm)
**Last updated:** 2026-09-30

This document defines the interface every agent in SDAT must implement. Agents are the workhorses of the audit — they receive project signals, evaluate system-design concepts, and return structured decisions.

---

## 1. Agent Identity

Each agent has:
- **Agent ID:** `F-01` through `F-20` (Foundation) or `D-01` through `D-24` (Domain)
- **Directory name:** `f01_caching_agent/` or `d01_api_design_agent/`
- **Concept file:** The YAML file under `concepts/` that declares `owning_agent: F-XX` or `D-XX`

---

## 2. Agent Input Contract

Every agent receives a **project_context** bundle containing:

```json
{
  "target_root": "/abs/path/to/project",
  "classification": {
    "primary": ["backend-web"],
    "secondary": ["rag-langchain"],
    "languages_detected": ["python", "typescript"],
    "frameworks_detected": ["fastapi", "react"]
  },
  "research_report": {
    "peer_patterns": ["..."],
    "literature_findings": ["..."],
    "custom_kb": {"added_concepts": []}
  },
  "concepts": [
    {
      "id": "foundation.caching",
      "category": "foundation",
      "definition": "Storing frequently accessed data...",
      "signals": {
        "present": ["redis import", "cache decorator", "cache.get calls"],
        "absent": ["no TTL configured", "no eviction policy", "no invalidation strategy"]
      },
      "smells": [
        "Cache without TTL → stale data",
        "Cache on write but never invalidate on update",
        "Caching user-specific data without namespace isolation"
      ],
      "related": ["foundation.circuit-breaker"]
    }
  ],
  "signals": [
    {"signal": "redis import", "file": "app/cache.py", "line": 3, "snippet": "import redis"},
    {"signal": "no TTL configured", "file": "app/cache.py", "line": 8, "snippet": "r.set('key', value)"}
  ]
}
```

---

## 3. Agent Output Contract

Every agent MUST return a JSON object matching this schema:

```json
{
  "agent_id": "F-01",
  "agent_name": "caching_agent",
  "run_id": "abc-123",
  "target_root": "/abs/path/to/project",
  "concepts_evaluated": 1,
  "decisions": [
    {
      "concept_id": "foundation.caching",
      "concept_name": "caching",
      "status": "implemented",
      "confidence": 0.92,
      "evidence": [
        {"file": "app/cache.py", "line": 3, "snippet": "import redis", "note": "Redis client initialized"}
      ],
      "misconfiguration": null,
      "gaps": [],
      "recommendation": null,
      "priority": "info"
    },
    {
      "concept_id": "foundation.circuit-breaker",
      "concept_name": "circuit-breaker",
      "status": "missing",
      "confidence": 0.85,
      "evidence": [],
      "misconfiguration": null,
      "gaps": ["No circuit-breaker library imported (no pybreaker, no resilience4j, no opossum)", "All external HTTP calls are direct without fallback wrapper"],
      "recommendation": "Add pybreaker or tenacity with circuit-breaker pattern around all external HTTP calls. Start with failure_threshold=5, recovery_timeout=30.",
      "priority": "critical"
    },
    {
      "concept_id": "foundation.retries",
      "concept_name": "retries",
      "status": "misconfigured",
      "confidence": 0.88,
      "evidence": [
        {"file": "app/payment.py", "line": 45, "snippet": "requests.post(url, json=data)", "note": "Direct HTTP call with no retry wrapper"}
      ],
      "misconfiguration": "Retries exist but use fixed delay (1s) without jitter. No max_retries limit. No backoff strategy. Risk: retry storm on upstream failures.",
      "gaps": ["No jitter", "No max retries", "No exponential backoff"],
      "recommendation": "Replace with tenacity with retry=stop_after_attempt(3), wait=exponential(multiplier=1, min=1, max=10). Add jitter via retry_jitter.",
      "priority": "high"
    }
  ]
}
```

### Status values:
- `"implemented"` — concept is correctly present
- `"missing"` — concept is absent and should be added
- `"misconfigured"` — concept exists but has problems
- `"unknown"` — agent could not determine status (insufficient signals)

### Priority values:
- `"critical"` — likely to cause system crash or data loss
- `"high"` — significant reliability or performance risk
- `"medium"` — should be addressed; technical debt
- `"low"` — nice-to-have improvement
- `"info"` — informational; concept is in good shape

---

## 4. Agent Structure (Directory Layout)

Each agent directory contains:

```
f01_caching_agent/
├── agent.yaml           # Agent metadata
├── agent.md             # Full prompt (agent's instructions)
├── README.md            # What this agent audits, its philosophy
└── tests/
    ├── test_fixtures/   # Sample projects for testing
    └── test_agent.py    # Unit tests
```

### `agent.yaml` (metadata)

```yaml
id: F-01
name: caching_agent
tier: 1                          # 1 = foundation (always-on), 2 = domain (classification-driven)
concept_category: foundation
concepts_owned:
  - foundation.caching
description: Audits caching strategies, eviction policies, TTL, invalidation, and cache consistency patterns.
languages: [any]
frameworks: []
always_on: true
```

### `agent.md` (the prompt)

The prompt must:
1. State the agent's role and scope
2. Reference the concept definitions from the KB
3. Process the signals list mechanically
4. Apply judgment using the concept's smells and recommendations
5. Output strictly valid JSON matching the output schema
6. Cite file paths and line numbers for every evidence entry
7. Include `confidence` scores (0.0–1.0)

---

## 5. Agent Execution Rules

1. **Stick to owned concepts only.** If the input includes concepts not owned by this agent, ignore them. The merger handles cross-agent decisions.
2. **Cite or don't claim.** Every `implemented` or `misconfigured` decision must have at least one evidence entry with file + line + snippet. If you can't cite, set status to `unknown`.
3. **Use confidence honestly.** High confidence (>0.8) = strong evidence. Low confidence (<0.5) = weak signal, many assumptions.
4. **Don't duplicate.** If another agent already covered a related concept, trust their output and move on.
5. **Report only actionable findings.** No fluff. Every `missing` must have a `recommendation`. Every `misconfigured` must explain what's wrong and how to fix it.
6. **Respect research_report.** If the research agent found peer patterns for this concept, factor them in. A peer using a pattern correctly is evidence this concept is implemented in this project too.
7. **No hallucinated files.** Only reference files that exist in `target_root`. Verify paths before citing.

---

## 6. Agent Communication

Agents do NOT communicate directly with each other. Communication is through the merger:

```
Agent F-01 → {decisions}
Agent F-02 → {decisions}
Agent F-03 → {decisions}
       ↓
   Merger (merger.py)
       ↓
  Unified JSON (all decisions, deduplicated)
       ↓
   Renderer → Reports
```

If two agents emit decisions for the same concept, the merger:
1. Prefers the agent that **owns** the concept (per `owning_agent` in the KB)
2. If tie: prefers higher confidence
3. Logs a warning for manual review

---

## 7. Agent Template (Copy-Paste for New Agents)

```markdown
# [Agent Name] — System Design Auditor

You are the **[concept name] auditor** for a system-design audit tool.

## Your scope
You audit ONLY these concepts:
- `[concept-id]`: [one-line definition]

## Input you receive
- `project_context.signals`: a list of factual observations from code scanners
- `project_context.concepts`: the KB entries for concepts you own
- `project_context.research_report`: optional peer analysis and literature findings
- `project_context.target_root`: absolute path to the project being audited

## Your task
For each concept you own:
1. Scan the signals for evidence of implementation or misconfiguration
2. Consider the research_report peer patterns if available
3. Apply the concept's "smells" checklist
4. Decide: `implemented` | `missing` | `misconfigured` | `unknown`
5. Output a structured decision with evidence, gaps, and recommendations

## Output format
Output ONLY valid JSON matching this schema:
{
  "agent_id": "F-XX",
  "decisions": [
    {
      "concept_id": "...",
      "status": "...",
      "confidence": 0.0-1.0,
      "evidence": [{"file": "...", "line": N, "snippet": "...", "note": "..."}],
      "misconfiguration": "... or null",
      "gaps": ["..."],
      "recommendation": "... or null",
      "priority": "critical|high|medium|low|info"
    }
  ]
}
```

---

## 8. Testing an Agent

Each agent should be tested against known projects:

```bash
# In the agent's test directory:
pytest test_agent.py

# test_agent.py should:
# 1. Load a fixture project (a small repo with known system-design patterns)
# 2. Run the agent against it
# 3. Assert expected decisions (implemented/missing/misconfigured)
# 4. Assert no hallucinated file paths
# 5. Assert all evidence has file+line+snippet
```

---

## 9. Adding a New Concept to an Existing Agent

1. Add the concept YAML file under `concepts/<category>/`
2. Set `owning_agent: F-XX` or `D-XX` to point to the correct agent
3. Update the agent's `agent.yaml` `concepts_owned` list
4. Update the agent's `agent.md` to include the new concept
5. Add test fixtures for the new concept
6. Run tests

---

## 10. Agent Execution Order

1. Foundation agents (F-01 through F-20) run first — they're the bedrock
2. Domain agents (D-01 through D-24) run in parallel with each other
3. F-99 (general) runs last as a fallback for any concepts no other agent claimed
4. Within each tier, agents run in parallel (bounded by `max_concurrent_agents` in config)

---

*This document is the single source of truth for all SDAT agents. Any agent that doesn't match this contract is broken.*
