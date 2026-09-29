# Technical Requirements Document — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned (Phase 0 / 1) — v0.3.0 architecture specification (Swarm + Research Edition)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines HOW SDAT achieves the requirements specified in `PRD.md`. It is normative — any code that deviates from it without a documented `PHASES.md` exception is a bug.

---

## 1. System Topology — Five-Layer Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Host Repository (target)                        │
│                                                                         │
│   ┌───────────────────────────────────────────────────────────────┐    │
│   │                  .system-design-tool/  (submodule)           │    │
│   │                                                               │    │
│   │   ┌──────────────┐                                            │    │
│   │   │  Knowledge   │ ◄─── shared by classifier + agents         │    │
│   │   │  Base (KB)   │                                            │    │
│   │   └──────▲───────┘                                            │    │
│   │          │                                                     │    │
│   │   ┌──────┴───────┐                                            │    │
│   │   │  Scanners    │                                            │    │
│   │   │  (L1.5)      │                                            │    │
│   │   └──────┬───────┘                                            │    │
│   │          │                                                     │    │
│   │   ┌──────▼───────┐                                            │    │
│   │   │  Classifier  │──► project-classification.json             │    │
│   │   │  (L2.0)      │                                            │    │
│   │   └──────┬───────┘                                            │    │
│   │          │                                                     │    │
│   │   ┌──────▼───────┐                                            │    │
│   │   │  Research    │──► 00-research-report.md                   │    │
│   │   │  Agent       │    + .sdat-cache/research/custom-kb/       │    │
│   │   │  (L2.5)      │                                            │    │
│   │   └──────┬───────┘                                            │    │
│   │          │                                                     │    │
│   │          ▼                                                     │    │
│   │   ┌──────────────┐     ┌──────────────────────────────┐       │    │
│   │   │ Orchestrator │────►│ Dynamic Agent Selection      │       │    │
│   │   │  (L3.0)      │     │ (from classification)        │       │    │
│   │   └──────┬───────┘     └──────────────────────────────┘       │    │
│   │          │                                                     │    │
│   │          ▼                                                     │    │
│   │   ┌────────────────────────────────────────────┐               │    │
│   │   │     Swarm (subset of 20 agents)            │               │    │
│   │   │     + A-99: General                        │               │    │
│   │   └────────────────────┬───────────────────────┘               │    │
│   │                        │                                       │    │
│   │                        ▼                                       │    │
│   │                 ┌──────────────┐                                │    │
│   │                 │   Merger     │ ──► unified decisions.json     │    │
│   │                 └──────┬───────┘                                │    │
│   │                        │                                       │    │
│   │                        ▼                                       │    │
│   │                 ┌──────────────┐                                │    │
│   │                 │   Renderer   │ ──► docs/audit/*.md            │    │
│   │                 └──────────────┘                                │    │
│   │                                                               │    │
│   └───────────────────────────────────────────────────────────────┘    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

**Five logical layers:**

| Layer | Name | Deterministic | Uses LLM |
|-------|------|---------------|----------|
| L1 | Knowledge Base | ✅ | No |
| L1.5 | Language Scanners | ✅ | No |
| L2.0 | Classifier | Partial (heuristic) | Optional (refinement) |
| L2.5 | Research Agent | ❌ | Yes (web + reasoning) |
| L3.0 | Orchestrator + Swarm | ❌ | Yes (agents only) |
| L4 | Merger + Renderer | ✅ | No |

---

## 2. Project Classifier

### 2.1 Purpose

Determine what kind of project this is. Output drives agent selection.

### 2.2 Classifier Inputs

1. **Manifest files**: `package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, `composer.json`, `Podfile`, `pubspec.yaml`, `Gemfile`, `pom.xml`, `build.gradle`, `Makefile`, `CMakeLists.txt`, `*.gemspec`, `setup.py`
2. **Directory structure**: `ios/`, `android/`, `firmware/`, `kernel/`, `contracts/`, `models/`, `agents/`, `plugins/`, `cli/`, `cmd/`, `src-tauri/`, `flow/`, etc.
3. **File extensions**: ratios of `.py` to `.rs` to `.swift`, presence of `.sol`, `.vy`, `.cu`, etc.
4. **Sample file contents**: top 5 most-recently-modified files per category directory (snippet analysis)
5. **README / docs**: first 100 lines, tag extraction
6. **CI/CD configs**: `.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`

### 2.3 Classification Logic

```
classify(target):
    signals = collect_signals(target)       # fast, sampled
    heuristic_scores = apply_heuristics(signals)   # deterministic rules
    if config.classifier.use_llm_refinement:
        refined = llm_refine(signals, heuristic_scores)  # optional LLM pass
        return merge(heuristic_scores, refined)
    else:
        return heuristic_scores
```

### 2.4 Classifier Output Schema

```json
{
  "schema_version": "1.0.0",
  "target_root": "/abs/path/to/target",
  "classified_at": "2026-09-30T14:22:01Z",
  "primary": ["backend-web", "ai-ml"],
  "secondary": ["rag-langchain"],
  "confidence": {
    "backend-web": 0.94,
    "ai-ml": 0.87,
    "rag-langchain": 0.71,
    "cli-tools": 0.18
  },
  "languages_detected": ["python", "typescript"],
  "frameworks_detected": ["fastapi", "react", "langchain", "chromadb"],
  "manifest_files_analyzed": ["package.json", "pyproject.toml"],
  "directory_signals": {
    "ios/": false,
    "android/": false,
    "contracts/": false,
    "kernel/": false,
    "models/": true,
    "agents/": false
  },
  "recommended_agents": ["A-01", "A-04", "A-10", "A-03", "A-06", "A-07"],
  "skipped_agents": ["A-08", "A-11", "A-14", "A-15"],
  "skip_reasons": {
    "A-08": "No async messaging detected (no Celery, no Kafka, no RabbitMQ imports)",
    "A-14": "No mobile directory or mobile manifest files detected"
  },
  "reasoning": "FastAPI backend with LangChain RAG pipeline. ML models in models/. No async messaging layer detected. Confidence in cli-tools is low because no cli/ directory or entry-point script found."
}
```

### 2.5 Classification Heuristics (Deterministic)

| Signal | Boosts |
|--------|--------|
| `models/` directory, `.pkl`/`.pt`/`.h5` files | `ml`, `personal-llm`, `transformers` |
| `contracts/` directory, `.sol` files, `hardhat.config.*` | `blockchain-web3` |
| `ios/` + `.swift` files | `mobile-android-ios` |
| `android/` + Kotlin + `AndroidManifest.xml` | `mobile-android-ios` |
| `pubspec.yaml` + `.dart` files | `mobile-android-ios` (Flutter variant) |
| `kernel/`, `drivers/`, `.ko` files | `os-building` |
| `firmware/`, `embedded/`, GPIO imports | `hardware-iot` |
| `Routers/`, `socket.*` usage, raw TCP/UDP | `networking` |
| `cmd/`, `cli/`, Click/Typer/Clap imports | `cli-tools` |
| Telegram/Discord/Slack bot SDK imports | `bots` |
| `.github/workflows/` with action steps | `workflow-automation` |
| LangChain / LlamaIndex imports, `vectorstore/` | `rag-langchain` |
| Multiple `agent.py` files, `tools.py`, A2A protocols | `multi-agent-orchestrator` |
| Pentest frameworks (Metasploit modules, Burp extensions) | `cybersecurity`, `hacking-tools` |
| React/Vue/Svelte/Angular + Vite/webpack | `frontend-web` |
| FastAPI/Express/NestJS/Gin/Actix + SQL/NoSQL | `backend-web` |
| SQL query files, migration scripts, custom storage engines | `database-projects` |
| PyTorch torchvision / YOLO / OpenCV imports | `computer-vision` |
| PyTorch Geometric / DGL imports | `graph-neural-networks` |
| LSTM/GRU/RNN explicit layer imports | `sequential-models` |

### 2.6 Dynamic Agent Selection

The classifier output maps to agents:

```yaml
# config/swarm_agent_map.yaml
agent_map:
  backend-web: [A-01, A-02, A-04, A-05]
  frontend-web: [A-01, A-02]
  cli-tools: [A-01]
  networking: [A-06, A-07, A-08]
  cybersecurity: [A-02, A-16]
  blockchain-web3: [A-02, A-15, A-16]
  hardware-iot: [A-09, A-17]
  ml: [A-04, A-10]
  nlp: [A-10]
  computer-vision: [A-11]
  graph-neural-networks: [A-12]
  sequential-models: [A-13]
  transformers: [A-10]
  rag-langchain: [A-03, A-04, A-10]
  workflow-automation: [A-08]
  plugins: [A-01]
  packages-libraries: [A-01]
  personal-llm: [A-03, A-10]
  multi-agent-orchestrator: [A-08, A-10]
  bots: [A-02, A-18, A-08]
  hacking-tools: [A-16]
  mobile-android-ios: [A-14]
  database-projects: [A-04, A-19]
  agentic-automation: [A-08, A-20]
  os-building: [A-09, A-17]

# Always-on agents regardless of classification:
always_on: [A-06, A-07]
```

The orchestrator computes the dispatch set:

```python
dispatch_set = set(swarm_config.always_on)
for category in classification.primary + classification.secondary:
    dispatch_set.update(agent_map[category])
dispatch_set -= set(swarm_config.skip_agents)
dispatch_set |= set(swarm_config.force_agents)
```

---

## 3. Research Agent

### 3.1 Purpose

Before the audit, gather external context: similar projects, best practices, books/articles. Produce a research report that the user reads FIRST.

### 3.2 Research Pipeline

```
1. Take classification output
2. Generate search queries:
   - "{language} {primary_category} production architecture"
   - "{language} {primary_category} best practices system design"
   - "{framework} {secondary_category} example projects github"
   - "top open source {primary_category} projects 2026"
   - "{primary_category} system design book"
3. Execute searches via web_fetch / web_search
4. Filter: only trusted domains (GitHub, arxiv.org, official docs, recognized publishers)
5. Extract: project name, language, framework, architecture highlights, system-design patterns used
6. Cluster results; deduplicate
7. Compare target's signal set vs. peer's signal set → identify gaps
8. Render research report
```

### 3.3 Research Agent Inputs

```
research/inputs/
├── classification.json          # from L2.0
├── signals-light.json           # from L1.5 (sampled)
├── target-summary.md            # 1-page auto-generated summary
└── search-strategy.yaml         # query templates
```

### 3.4 Research Agent Outputs

```
research/outputs/
├── similar-projects.json        # GitHub repos found, ranked by relevance
├── references.json              # Books, articles, docs
├── peer-patterns.json           # Patterns extracted from peers
├── custom-kb-slice/             # If no peers found: custom knowledge base slice
│   ├── concepts/
│   └── INDEX.yaml
└── research-report.json         # Structured form of 00-research-report.md
```

### 3.5 Research Report (`00-research-report.md`)

```markdown
# System Design Research Report

**Target:** `/abs/path/to/target`
**Classification:** backend-web + rag-langchain (confidence: 0.94, 0.71)
**Languages:** Python, TypeScript
**Frameworks:** FastAPI, React, LangChain, ChromaDB
**Generated:** 2026-09-30T14:22:01Z

---

## Similar Projects Found

7 open-source projects with similar profile:

| Project | Stars | Language | Framework | Key Patterns |
|---------|-------|----------|-----------|--------------|
| langchain-ai/langchain | 95k | Python | LangChain | RAG, vector stores, agent loops |
| run-llama/llama_index | 35k | Python | LlamaIndex | RAG, indexing, retrieval |
| ... | ... | ... | ... | ... |

(Full table with 7-10 entries)

---

## Patterns Used by Peers (Missing in Your Project)

| Pattern | Used by | Missing in Target |
|---------|---------|-------------------|
| Streaming responses (SSE) | 5 of 7 peers | Yes — no streaming detected |
| Prompt caching | 4 of 7 peers | Yes |
| Reranking step | 6 of 7 peers | Yes |
| Query rewriting | 5 of 7 peers | Yes |
| Observability (Langfuse/LangSmith) | 6 of 7 peers | Yes — no trace collection |

---

## Books & Articles Consulted

- "Designing Data-Intensive Applications" by Kleppmann — relevant chapters cited
- "LLM Engineer's Handbook" (2025)
- LangChain official docs: https://...
- Pinecone RAG best practices: https://...

---

## Self-Improvement Notes

Not applicable — sufficient peer references found.

---

## Concepts Recommended for Audit Priority

Based on peer analysis, the swarm should prioritize:
1. Streaming responses (RAG category)
2. Prompt caching (personal-llm category)
3. Reranking pipeline (rag-langchain)
4. Observability integration (always-on)
5. Query rewriting (rag-langchain)

These are surfaced to the orchestrator as `priority_overrides` for the audit phase.
```

### 3.6 Self-Improvement Mode (No References Found)

When the Research Agent cannot find ≥ 3 similar projects (novel/emerging domain):

```
1. Detect: insufficient peers (count < 3 OR all peers score < relevance_threshold)
2. Fall back to general literature:
   - Search arxiv.org for relevant academic papers
   - Search O'Reilly, Manning, Packt book catalogs
   - Search conference proceedings (NeurIPS, OSDI, SOSP, VLDB, SIGCOMM)
3. Synthesize a custom knowledge base slice:
   - Extract patterns from literature
   - Author concept files in the standard format
   - Save to .sdat-cache/research/custom-kb-slice/
4. Emit research-self-improvement.md:
   - Lists what literature was consulted
   - Lists custom concepts synthesized
   - Notes confidence level (LOW/MEDIUM/HIGH)
   - Invites user to review the custom slice
5. Use the custom slice as the KB for the audit
```

### 3.7 Research Agent Security

The Research Agent is the **first layer that makes outbound network requests**. This expands the attack surface significantly.

**Threats:**

| Threat | Mitigation |
|--------|-----------|
| Malicious search result with  | Sanitize all fetched content; cap excerpt length; never inject into prompts without validation |
| Phishing link in search results | Only fetch from allowlisted domains (github.com, arxiv.org, official docs) |
| Untrusted markdown with embedded scripts | Render with sanitization; never `eval()` fetched content |
| Network exfiltration of target code | Never include target repo content in search queries; only metadata |

See SECURITY.md §3.4 for the full threat model.

---

## 4. Component Architecture

### 4.1 Layer 1 — Knowledge Base (extended)

**`owning_agent` is now critical** — every concept MUST declare which of the 20 agents owns it.

```yaml
---
id: blockchain-web3.gas-optimization
category: blockchain-web3
owning_agent: A-15            # Blockchain / Web3 Agent
maturity: stable
languages: [solidity, rust]
tags: [gas, optimization, smart-contract]
related: [blockchain-web3.reentrancy-guard, blockchain-web3.event-emission]
---
```

**New categories added:**

- `ml-*` (computer vision, GNN, sequential, transformer sub-categories)
- `blockchain-web3-*`
- `os-building-*`
- `hardware-iot-*`
- `mobile-android-ios-*`
- `database-internals-*`
- `agentic-automation-*`
- `multi-agent-orchestrator-*`
- `personal-llm-*`
- `rag-langchain-*`
- `hacking-tools-*`
- `bots-*`
- `cybersecurity-*` (now an agent domain)

### 4.2 Layer 1.5 — Language Scanners (extended)

New scanners required:

```
scanners/
├── python_scanner.py
├── typescript_scanner.py
├── go_scanner.py
├── rust_scanner.py              # NEW
├── c_cpp_scanner.py             # NEW (combined C/C++)
├── php_scanner.py
├── java_scanner.py
├── ruby_scanner.py
├── swift_scanner.py             # NEW
├── dart_scanner.py              # NEW (Flutter)
├── react_scanner.py
├── vue_scanner.py
├── svelte_scanner.py
└── angular_scanner.py
```

`scanners/registry.yaml` updated with the new entries.

### 4.3 Layer 2.0 — Classifier

**Location:** `classifier/` directory.

```
classifier/
├── classify.py                  # entry point
├── manifest_parser.py           # reads package.json, pyproject.toml, etc.
├── directory_analyzer.py        # walks directory structure
├── framework_detector.py        # regex/AST for framework markers
├── heuristics.yaml              # deterministic rule set
├── llm_refiner.py               # optional LLM-based refinement (off by default)
└── output_schema.json
```

### 4.4 Layer 2.5 — Research Agent

**Location:** `research/` directory.

```
research/
├── research_agent.py            # entry point
├── web_search.py                # uses web_search / web_fetch primitives
├── github_search.py             # GitHub-specific search (REST API: search/repositories)
├── reference_filter.py          # allowlist of trusted domains
├── peer_analyzer.py             # extracts patterns from peer READMEs
├── literature_search.py         # arxiv, book catalogs
├── custom_kb_builder.py         # synthesizes concept files from literature
└── research_report_renderer.py
```

The Research Agent uses the same provider adapters as the swarm, but is independently configurable:

```yaml
research:
  provider: claude-code
  enabled: true
  max_search_queries: 10
  max_peers_to_analyze: 5
  peer_min_relevance: 0.6
  literature_min_papers: 3
  build_custom_kb_on_no_peers: true
  network_timeout_seconds: 30
  trusted_domains_only: true
  allowed_domains:
    - github.com
    - raw.githubusercontent.com
    - arxiv.org
    - openreview.net
    - langchain.com
    - python.org
    - rust-lang.org
    - nodejs.org
    - kubernetes.io
    - docker.com
    - soliditylang.org
```

### 4.5 Layer 3.0 — Orchestrator + Swarm

**Location:** `swarm/` directory (unchanged, but dispatch logic now reads classifier output).

```
swarm/
├── orchestrator.py              # now reads classification.json to build dispatch set
├── merger.py
├── agents/
│   ├── api_surface_agent/         # A-01
│   ├── auth_agent/                # A-02
│   ├── billing_agent/             # A-03
│   ├── data_layer_agent/          # A-04
│   ├── caching_agent/             # A-05
│   ├── reliability_agent/         # A-06
│   ├── observability_agent/       # A-07
│   ├── async_messaging_agent/     # A-08
│   ├── infrastructure_agent/      # A-09
│   ├── ai_llm_agent/              # A-10
│   ├── computer_vision_agent/     # A-11 (NEW)
│   ├── gnn_agent/                 # A-12 (NEW)
│   ├── sequential_agent/          # A-13 (NEW)
│   ├── mobile_agent/              # A-14 (NEW)
│   ├── blockchain_agent/          # A-15 (NEW)
│   ├── security_pentest_agent/    # A-16 (NEW)
│   ├── os_embedded_agent/         # A-17 (NEW)
│   ├── bot_agent/                 # A-18 (NEW)
│   ├── database_internals_agent/  # A-19 (NEW)
│   ├── agentic_automation_agent/  # A-20 (NEW)
│   └── general_agent/             # A-99
└── swarm_report_renderer.py
```

**Dispatch flow (extended):**

```python
classification = load_classification()
research = load_research_report()        # optional, may be None if offline

dispatch_set = compute_dispatch_set(
    classification,
    swarm_config.always_on,
    swarm_config.force_agents,
    swarm_config.skip_agents,
)

# Apply research priority overrides (peer analysis boosts certain concepts)
priority_overrides = extract_priority_overrides(research)

# Dispatch agents in parallel, bounded by max_concurrent_agents
results = dispatch_agents(dispatch_set, classification, research)

# Merge
unified = merger.merge(results)
unified = merger.apply_priority_overrides(unified, priority_overrides)

# Render
renderer.render_all(unified, classification, research, results)
```

### 4.6 Layer 4 — Renderer (extended for research + swarm reports)

```
renderer/
├── render_research_report.py    # NEW
├── render_swarm_report.py
├── render_inventory.py
├── render_gaps.py
├── render_misconfigurations.py
└── templates/
    ├── research_report.md.j2   # NEW
    ├── swarm_report.md.j2
    ├── inventory.md.j2
    ├── gaps.md.j2
    └── misconfigurations.md.j2
```

Output:

```
docs/audit/
├── 00-research-report.md      # NEW — read this first
├── 01-swarm-report.md
├── 02-inventory.md
├── 03-gaps.md
└── 04-misconfigurations.md
```

---

## 5. Data Models

### 5.1 Classification Output

See §2.4.

### 5.2 Research Output

```python
@dataclass(frozen=True)
class ResearchOutput:
    similar_projects: list[PeerProject]
    references: list[Reference]              # books, articles, papers
    peer_patterns: list[PatternUsage]        # pattern -> peers using it -> present_in_target
    custom_kb_slice_path: Path | None        # populated if no peers found
    priority_overrides: dict[ConceptID, Priority]
    confidence: Literal["high", "medium", "low"]

@dataclass(frozen=True)
class PeerProject:
    name: str
    url: str
    stars: int
    language: str
    framework: str
    architecture_highlights: list[str]
    patterns_observed: list[ConceptID]
    relevance_score: float
```

### 5.3 Per-Agent Decision (unchanged)

Same as v0.2.0.

### 5.4 Unified Decision (unchanged)

Same as v0.2.0.

### 5.5 Manifest (extended)

```json
{
  "run_id": "2026-09-30T14:22:01Z",
  "sdat_version": "0.3.0",
  "kb_version": "1.6.0",
  "auditor_provider": "claude-code",
  "research_provider": "claude-code",
  "classification": {
    "primary": ["backend-web", "rag-langchain"],
    "confidence_avg": 0.82
  },
  "research": {
    "similar_projects_found": 7,
    "references_consulted": 12,
    "peer_patterns_extracted": 18,
    "priority_overrides_emitted": 5
  },
  "agents_dispatched": 6,
  "agents_succeeded": 6,
  "agents_failed": 0,
  "agents_skipped_by_classification": 14,
  "concepts_total": 127,
  "concepts_evaluated": 41,
  "concepts_skipped_no_signals": 70,
  "concepts_skipped_no_agent": 16,
  "findings_implemented": 14,
  "findings_missing": 19,
  "findings_misconfigured": 8,
  "redirects_total": 2,
  "duration_seconds": 412.5
}
```

---

## 6. Storage & State

| Artifact | Location | Lifecycle |
|----------|----------|-----------|
| Knowledge base | `concepts/` | Versioned via Git |
| Classification | `.sdat-cache/run-<ts>/classification.json` | Per-run |
| Signals (light) | `.sdat-cache/run-<ts>/signals-light.json` | Per-run (used by classifier) |
| Signals (full) | `.sdat-cache/run-<ts>/signals.json` | Per-run |
| Research output | `.sdat-cache/run-<ts>/research/` | Per-run |
| Custom KB slice | `.sdat-cache/run-<ts>/research/custom-kb-slice/` | Per-run, optional |
| Per-agent I/O | `.sdat-cache/run-<ts>/agents/<id>/` | Per-run |
| Decisions | `.sdat-cache/run-<ts>/decisions.json` | Per-run |
| Reports | `docs/audit/*.md` | Per-run, overwritten |
| Manifest | `.sdat-cache/run-<ts>/manifest.json` | Per-run |

---

## 7. Configuration (extended)

```yaml
scanners:
  enabled: [python, typescript, rust, go, c_cpp, php, java, ruby, swift, dart, react, vue, svelte, angular]
  lightweight_sample_rate: 0.05   # for classifier scan

classifier:
  enabled: true
  use_llm_refinement: false       # deterministic by default
  min_confidence_threshold: 0.5
  max_categories: 5               # cap primary + secondary

research:
  enabled: true
  provider: claude-code
  max_search_queries: 10
  max_peers_to_analyze: 5
  peer_min_relevance: 0.6
  literature_min_papers: 3
  build_custom_kb_on_no_peers: true
  network_timeout_seconds: 30
  trusted_domains_only: true
  allowed_domains:
    - github.com
    - arxiv.org
    - python.org
    - rust-lang.org
    - nodejs.org
    - langchain.com

swarm:
  mode: auto                      # auto | all | manual
  always_on: [A-06, A-07]
  force_agents: []                # always include regardless of classification
  skip_agents: []                 # never include
  max_concurrent_agents: 4
  per_agent_timeout_seconds: 600
  total_timeout_seconds: 1800
  dispatch_strategy: concurrent-all
  reroute_redirects: true

# ... rest of config (auditor, renderer) unchanged
```

---

## 8. Error Handling

| Failure | Behavior |
|---------|----------|
| Classifier heuristic fails on a manifest | Log warning, fall back to language-only classification |
| Classifier LLM refinement times out | Use heuristic result as-is |
| Research Agent cannot reach internet | Skip research, proceed to audit, log in swarm report |
| Research Agent finds 0 peers | Trigger self-improvement mode, build custom KB slice |
| Custom KB slice generation fails | Proceed with main KB only, log warning |
| Dispatched agent crashes | Mark its concepts `unknown`, surface in swarm report |
| Agent emits decisions for out-of-scope concepts | Reject, route to `redirects[]` |
| Two agents emit decisions for same concept | Higher-confidence wins, log warning |
| All dispatched agents fail | Fail the audit with clear message and partial results |

---

## 9. Performance Budget

| Stage | Budget | Notes |
|-------|--------|-------|
| Lightweight classification scan | 15s | ~5% file sample |
| Classification heuristics | <1s | Pure Python |
| Research Agent web searches | 30–120s | Network-bound; fails gracefully |
| Research Agent peer analysis | 30–60s | Per-peer file fetch + analyze |
| Full scanner invocation | 60s | Full scan after classification |
| Per-agent context build | <2s | |
| Per-agent invocation | 600s timeout, parallel up to `max_concurrent_agents` | |
| All agents complete | 600s typical, 1800s hard ceiling | |
| Merger | <1s | |
| Rendering | <2s | |
| **Total** | **<15 minutes** | With research; <10 minutes without |

---

## 10. Architectural Decisions Log

| ADR | Decision | Reason |
|-----|----------|--------|
| ADR-001 to ADR-024 | (v0.2.0 decisions) | Unchanged |
| ADR-025 | **Classifier before Research Agent** | Classification output drives search queries; can't research without knowing the category |
| ADR-026 | **Research Agent before Swarm** | Peer patterns inform priority overrides; cheaper than re-running agents |
| ADR-027 | **Self-improvement mode when no peers found** | Don't fail on novel domains; synthesize custom KB |
| ADR-028 | **Dynamic agent selection from classification** | Don't dispatch A-11 (Computer Vision) on a CLI tool; bounded work |
| ADR-029 | **Always-on: A-06, A-07** | Reliability + observability apply to every project type |
| ADR-030 | **Network access limited to allowlisted domains** | Defends against  from search results |
| ADR-031 | **24-category taxonomy covers emerging domains** | Web3, IoT, OS dev, agentic automation, RAG, multi-agent all require specialized agents |
| ADR-032 | **20 specialized agents + A-99 general** | One agent per major system-design domain; general catches uncategorized |
| ADR-033 | **Rust + C/C++ + Swift + Dart scanners** | Required for OS, IoT, iOS, Flutter — all major project categories |
| ADR-034 | **Research output feeds `priority_overrides`** | Peer consensus elevates concepts to audit priority |
| ADR-035 | **Custom KB slice lives in `.sdat-cache/` only** | Don't pollute the main KB with auto-generated, lower-confidence concepts |

---

## 11. Migration from v0.2.0

v0.2.0 users (single-agent design, no classifier) can upgrade to v0.3.0:

1. Pull the latest `config.yaml` (adds `classifier:`, `research:` blocks)
2. Add new scanners to `scanners/registry.yaml` (Rust, C/C++, Swift, Dart)
3. Add `owning_agent` to any concept without one (defaults to `A-99`)
4. Optionally enable `swarm.mode: auto` (vs. legacy `manual`)

The five-report structure replaces the previous four-report structure; old reports are auto-archived.