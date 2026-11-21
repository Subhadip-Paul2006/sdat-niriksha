# Concept Authoring Template

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative structural template and specification for authoring system-design concept definitions within the SDAT Knowledge Base. |
| **Scope** | `sdat/resources/concepts/`, `concepts/`, and KnowledgePack concept definitions evaluated by Foundation and Domain agents. |
| **Intended Consumers** | System architects, domain specialist authors, swarm agent engineers. |
| **Source References** | `.sdat/instructions/concept-authoring.md`, `concepts/CONTRIBUTING.md`, `sdat/knowledge/models.py`. |
| **Relationships** | Aligns with [`.sdat/workflows/concept-authoring-workflow.md`](../workflows/concept-authoring-workflow.md) and [`.sdat/skills/concept-evaluation.md`](../skills/concept-evaluation.md). |

---

## Template Specification & Usage Guidelines

Every concept file authored for the SDAT Knowledge Base must be created as a Markdown document with a YAML frontmatter header, adhering to the 7-section canonical structure specified below.

### Naming & Placement Conventions
- **Directory:** Place concept files under `concepts/<category>/<concept-slug>.md` (e.g. `concepts/caching/distributed-caching.md`).
- **Filename:** Strictly lowercase alphanumeric characters with hyphens (e.g., `circuit-breaker.md`, `rate-limiting.md`).
- **Language Invariant:** System design concepts represent behavioral and architectural invariants, independent of language. Always provide multi-language code patterns.

---

## Canonical Frontmatter Schema

```yaml
---
id: <category>.<concept-slug>
category: <foundation | domain-name>
name: <Human Readable Concept Name>
tier: <1 | 2 | 3>
owning_agent: <F-XX | D-XX>
maturity: <draft | stable | mature>
languages:
  - any
tags:
  - resilience
  - reliability
  - performance
related:
  - <related.concept.id.1>
  - <related.concept.id.2>
---
```

### Frontmatter Field Specifications

| Field | Type | Description | Allowed Values / Validation |
|:---|:---|:---|:---|
| `id` | string | Unique dot-delimited identifier | `<category>.<concept-slug>` (e.g. `foundation.caching`) |
| `category` | string | Architectural concept category | `foundation`, or one of 37 domain identifiers |
| `name` | string | Human-readable title | Plain text title |
| `tier` | integer | Concept hierarchy level | `1` (Foundation), `2` (Workload), `3` (Specialized) |
| `owning_agent` | string | Responsible swarm auditor agent | `F-01` through `F-20`, or `D-01` through `D-37` |
| `maturity` | enum | Lifecycle stability status | `draft`, `stable`, `mature`, `deprecated` |
| `languages` | list | Applicable language environments | `[any]` or list (`python`, `typescript`, `go`, etc.) |
| `tags` | list | Discoverability keywords | List of lowercase kebab-case strings |
| `related` | list | Cross-cutting concept associations | Valid concept IDs |

---

## The 7 Mandatory Sections

### 1. Overview
A 3 to 6 sentence architectural summary explaining the concept, why it exists, what systemic problem it solves, and its role in resilient distributed architectures.

### 2. Core Principles
A bulleted enumeration of 3 to 7 non-negotiable architectural axioms governing the correct implementation and lifecycle of this concept (e.g., "All caches must declare an explicit TTL at write time").

### 3. Sub-Concepts
Granular architectural breakdown detailing:
- Key operational variants and strategies.
- Architectural trade-offs (e.g., Cache-Aside vs Write-Through vs Write-Behind).
- Systemic failure modes and secondary effects (e.g., cache stampede, thundering herd, cascading failure).

### 4. Implementation Patterns (Multi-Language)
Production-grade, idiomatic code examples demonstrating genuine architectural implementations across at least three distinct languages:
- **Python:** Using standard library or canonical packages (e.g., `tenacity`, `redis-py`).
- **TypeScript / Node.js:** Idiomatic async/await patterns with proper typings.
- **Go / Rust / Java:** Idiomatic concurrency, context cancellation, or thread-safe primitives.

### 5. Smells Checklist
A structured tabular matrix of architectural antipatterns and misconfigurations that swarm agents detect:

| Smell Identifier | Severity | Anti-Pattern Description | Detection Indicator | Blast Radius |
|:---|:---:|:---|:---|:---|
| SMELL-01 | CRITICAL | Cache write without TTL expiration | `client.set` missing `ex`/`px` argument | Memory exhaustion, stale data corruption |
| SMELL-02 | HIGH | Hardcoded fixed-interval retries without jitter | `time.sleep(1)` inside retry loop | Upstream retry storm during recovery |
| SMELL-03 | MEDIUM | Missing fallback path on circuit breaker trip | External call without fallback wrapper | Unhandled 500 error propagated to user |

### 6. Scanner Signals Specification
Concrete Common Evidence Model (`EvidenceFact`) patterns matched by AST scanners:
- **Positive Signals (Presence):** AST `kind` (`import`, `call`, `instantiation`) proving intentional implementation.
- **Negative Signals (Absence):** Explicit absence markers (`absent_pattern`) indicating missing safeguards.
- **Misconfiguration Signals:** Call patterns matching observed parameters with missing required arguments (e.g. `ttl_observed: false`, `timeout_observed: false`).

### 7. Remediation Templates
Actionable engineering remediation guidance formatted for report rendering:
- **Diagnostic Explanation:** Why the observed pattern violates system design standards.
- **Safe Defaults:** Production-ready configuration recommendations (e.g., `max_retries=3`, `timeout=5.0s`, `jitter=full`).
- **Verbatim Code Remediation:** Concrete before-and-after code transformation snippets showing the exact code modification required.
