# Setup Guide — System Design Audit Tool (SDAT)

**v0.3.0 — Classifier + Research Agent + Swarm Edition**

This guide walks you through installing and running SDAT. SDAT now classifies your project across 24 categories, researches similar projects on the internet, and dispatches a swarm of up to 20 specialized agents.

---

## 1. Prerequisites

| Dependency | Minimum Version | Check |
|------------|-----------------|-------|
| Python | 3.10+ | `python --version` |
| pip | Latest | `pip --version` |
| Git | 2.30+ | `git --version` |
| Make | Any | `make --version` (optional but recommended) |
| Claude Code | Latest | `claude --version` (if using Claude Code auditor) |
| Google Anti-gravity | Latest | `agy --version` (if using Anti-gravity auditor) |
| Ollama | Latest | `ollama --version` (if using local LLM auditor) |
| Internet access | Optional | Only for the Research Agent |

**If you're on Windows:** Use WSL2 or Git Bash.

---

## 2. Installation

### Option A — Git Submodule (Recommended)

```bash
# In the root of your target repository:
git submodule add https://github.com/<your-username>/system-design-tool.git .system-design-tool
git submodule update --init --recursive
```

Verify:
```bash
ls .system-design-tool/
# Expected: README.md, PRD.md, TRD.md, concepts/, scanners/, classifier/, research/, swarm/, renderer/
```

### Option B — pip install (Coming Phase 11)

```bash
pip install sdat
```

---

## 3. Configuration

```bash
cp .system-design-tool/config.yaml.example .system-design-tool/config.yaml
```

Key settings:

```yaml
classifier:
  enabled: true                 # run project classification
  use_llm_refinement: false     # heuristic-only (no LLM cost)

research:
  enabled: true                 # set to false to skip web searches
  provider: claude-code
  trusted_domains_only: true    # hard allowlist of domains
  build_custom_kb_on_no_peers: true

swarm:
  mode: auto                    # auto-selects agents based on classification
  always_on: [A-06, A-07]       # reliability + observability always run
  max_concurrent_agents: 4

auditor:
  provider: claude-code         # or: cursor | antigravity | ollama | none
```

---

## 4. Running an Audit

### Make target

```bash
cd .system-design-tool
make audit TARGET=../
```

### Direct script

```bash
cd .system-design-tool
./run.sh audit ../
```

Both methods produce:
- `../docs/audit/00-research-report.md` — **read this first**
- `../docs/audit/01-swarm-report.md`
- `../docs/audit/02-inventory.md`
- `../docs/audit/03-gaps.md`
- `../docs/audit/04-misconfigurations.md`
- `.sdat-cache/signals.json`
- `.sdat-cache/decisions.json`
- `.sdat-cache/classification.json`
- `.sdat-cache/research/` (peer projects, references)

### What happens under the hood

```
make audit
  │
  ├── 1. Lightweight scan (5% file sample)
  ├── 2. Classification → classification.json
  │       primary + secondary categories, confidence scores
  │       languages, frameworks, recommended agent set
  ├── 3. Research Agent (if enabled and online)
  │       ├─ Search GitHub for similar projects
  │       ├─ Search literature for best practices
  │       ├─ Compare target vs peers → priority overrides
  │       └─ Render 00-research-report.md
  ├── 4. Full scanner invocation → signals.json
  ├── 5. Build dynamic agent dispatch set from classification
  ├── 6. Invoke selected agents in parallel (bounded by max_concurrent_agents)
  ├── 7. Merge agent decisions → decisions.json
  │       ├─ Dedupe by concept_id
  │       ├─ Higher-confidence wins on conflict
  │       └─ Re-route redirects
  ├── 8. Render 4 reports (swarm + 3 content)
  └── 9. Print summary + file paths
```

### Selective agent runs

```bash
# Only run billing + auth agents (skip classification-driven selection)
make audit TARGET=../ AGENTS="A-02,A-03"

# Force all 20 agents (skip classifier)
make audit TARGET=../ SWARM_MODE=all

# Skip research phase (offline mode)
make audit TARGET=../ RESEARCH_ENABLED=false
```

---

## 5. Reading the Reports

### 00-research-report.md *(read first)*

Answers:
- What kind of project is this? (Primary + secondary categories)
- What other projects like this exist? (Similar GitHub repos)
- What do those projects do that yours doesn't? (Peer patterns missing)
- What books/articles are most relevant?

Includes priority recommendations that influence the audit.

### 01-swarm-report.md *(read second)*

Answers:
- Which agents ran (and which were skipped by classification)
- What each agent found
- Redirects (out-of-scope findings)
- Coverage map (what % of KB was actually evaluated)

### 02-inventory.md

Implemented concepts with file paths and snippets.

### 03-gaps.md

Missing concepts with priority and "how to add it" notes.

### 04-misconfigurations.md

The high-signal report: implemented-but-fragile patterns with fixes.

---

## 6. Project Categories Supported

SDAT recognizes 24 project categories (a project can match multiple):

| # | Category | Example Projects |
|---|----------|------------------|
| 1 | Networking | TCP servers, protocol implementations, proxies |
| 2 | Cybersecurity | Auth flows, encryption, pentest tools |
| 3 | Blockchain / Web3 | Solidity contracts, wallets, DeFi |
| 4 | Hardware / IoT | Firmware, embedded, sensors, MQTT |
| 5 | Machine Learning | Training pipelines, PyTorch, model serving |
| 6 | NLP | Tokenization, embeddings, transformers |
| 7 | Computer Vision | CNN, R-CNN, YOLO, OpenCV |
| 8 | Graph Neural Networks | PyG, DGL, GAT, GCN |
| 9 | Sequential Models | RNN, LSTM, GRU, forecasting |
| 10 | Transformers | Attention, HuggingFace, vLLM |
| 11 | Frontend (Web) | React, Vue, Svelte, Next.js |
| 12 | Backend (Web) | FastAPI, Express, Gin, NestJS |
| 13 | RAG / LangChain | Retrieval pipelines, vector DBs |
| 14 | CLI Tools | Click, Typer, Clap, terminal UI |
| 15 | Workflow / Automation | CI/CD, Airflow, Prefect |
| 16 | Plugins | Plugin architectures, hooks |
| 17 | Packages / Libraries | SDKs, public APIs |
| 18 | Personal LLM / Fine-tuning | LoRA, GGUF, Ollama |
| 19 | Multi-Agent Orchestration | A2A, agent swarms |
| 20 | Bots (Telegram/Discord) | Bot APIs, message handlers |
| 21 | Security / Hacking Tools | Pentest frameworks, fuzzers |
| 22 | Mobile (Android / iOS) | Swift, Kotlin, Flutter |
| 23 | Database Projects | Query engines, migrations, ORMs |
| 24 | Agentic Automation | Browser automation, RPA |

---

## 7. Languages Supported

| Language | Extensions | Common Use Cases |
|----------|-----------|------------------|
| Python | `.py` | Backend, ML/AI, scripting |
| TypeScript / JS | `.ts`, `.tsx`, `.js`, `.jsx` | Frontend, Node.js backend |
| Go | `.go` | Backend, CLI tools, infrastructure |
| **Rust** | `.rs` | Systems software, embedded, Web3 |
| **C / C++** | `.c`, `.cpp`, `.h`, `.hpp` | OS kernels, embedded, drivers |
| PHP | `.php` | Laravel, WordPress |
| Java | `.java`, `.kt` | Spring Boot, Android |
| Ruby | `.rb` | Rails |
| **Swift** | `.swift` | iOS, macOS, SwiftUI, Vapor |
| **Dart / Flutter** | `.dart` | Flutter apps, mobile |
| React | `.jsx`, `.tsx` | Frontend |
| Vue | `.vue` | Frontend |
| Svelte | `.svelte` | Frontend |
| Angular | `.ts` + templates | Frontend |

---

## 8. Updating SDAT

```bash
cd .system-design-tool
git submodule update --remote
cd ../
git add .system-design-tool
git commit -m "chore: update sdat submodule"
```

---

## 9. Troubleshooting

### "Classifier couldn't determine project type"

The manifest files are missing or non-standard. The tool will fall back to language-only classification. Check `classification.json` in `.sdat-cache/run-<ts>/`.

### "Research Agent skipped: no network access"

`research.enabled: true` but the system has no internet. The audit proceeds without the research phase. The swarm report notes this.

### "Research Agent found 0 peers"

The project is in a novel or niche domain. The self-improvement mode triggers automatically and synthesizes a custom KB slice. Review `.sdat-cache/run-<ts>/research/custom-kb-slice/`.

### "Skipped 14 agents: project classification"

Only agents relevant to the detected project categories were dispatched. To force all agents:
```yaml
swarm:
  mode: all
```

### "PermissionError: target path is a drive root"

You passed `/` or `C:\` as TARGET. Pass a specific project directory.

### "0 signals produced"

Either the project genuinely uses none of the concepts in the knowledge base, or no scanners are enabled. Check `config.yaml > scanners.enabled`.

### Reports are stale after code changes

Re-run `make audit`. Reports are generated fresh every run.

---

## 10. Using SDAT with AI Coding Agents

### Claude Code

```
In .system-design-tool/:
claude -p "Run the system-design audit against ../ and produce the five reports in docs/audit/"
```

### Cursor

```
In .system-design-tool/:
Run the system-design audit. Classify the project, do the research phase, then dispatch the swarm and render all five reports.
```

### Google Anti-gravity

```
In .system-design-tool/:
Run the system-design audit with full pipeline: classify, research, swarm audit, render.
```

### Ollama (local)

```bash
AUDITOR_PROVIDER=ollama RESEARCH_PROVIDER=ollama make audit TARGET=../
```

---

## 11. FAQ

**Q: Does SDAT modify my code?**
No. Read-only. Writes 5 markdown reports to `docs/audit/` and JSON artifacts to its own `.sdat-cache/`.

**Q: Do I need an API key?**
No. The `none` auditor and offline research both work without API keys. Claude Code and Cursor use local CLI auth. Ollama runs locally.

**Q: Can the Research Agent leak my code?**
No. The Research Agent receives only classification metadata and manifest summaries — never your source code. See SECURITY.md INV-8.

**Q: Can I disable the research phase?**
Yes: `research.enabled: false` in `config.yaml`. Or `make audit RESEARCH_ENABLED=false` for one run.

**Q: How long does an audit take?**
- Without research: ~3–5 minutes
- With research (online): ~5–10 minutes
- With self-improvement mode (novel domain): up to 15 minutes

**Q: Can I run SDAT in CI?**
Yes, planned for Phase 13.

**Q: Can I add new categories or agents?**
Yes. See PHASES.md Phase 12 (community contributions) and Phase 14 (custom agents).