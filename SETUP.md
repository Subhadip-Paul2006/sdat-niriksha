# Setup Guide — System Design Audit Tool (SDAT)

**With optional Archify diagram generation**

This guide walks you through installing and running SDAT for the first time, and optionally generating interactive Archify diagrams from your audit results.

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

**Archify is optional and requires no additional dependencies** — it produces self-contained HTML files using Python's standard library and bundled templates.

**If you're on Windows:** Use WSL2 or Git Bash. The tool uses POSIX paths internally. PowerShell support is planned (Phase 4).

---

## 2. Installation

### Option A — Git Submodule (Recommended)

This is the primary distribution method. SDAT lives inside your project as `.system-design-tool/`.

```bash
# In the root of your target repository:
git submodule add https://github.com/<your-username>/system-design-tool.git .system-design-tool
git submodule update --init --recursive
```

Verify:
```bash
ls .system-design-tool/
# Expected: README.md, PRD.md, TRD.md, concepts/, scanners/, etc.
```

### Option B — pip install (Coming Phase 10)

```bash
pip install sdat
```

### Option C — Manual (Development)

```bash
git clone https://github.com/<your-username>/system-design-tool.git
cd system-design-tool
```

---

## 3. Configuration

1. Copy the example config:
   ```bash
   cp .system-design-tool/config.yaml.example .system-design-tool/config.yaml
   ```

2. Edit `config.yaml` to select the AI auditor provider and Archify settings:
   ```yaml
   auditor:
     provider: claude-code    # or: cursor | antigravity | ollama | none
     timeout_seconds: 600

   archify:
     enabled: false           # set to true for interactive diagrams
     output_dir: docs/audit/diagrams
     diagram_types: [architecture, workflow, data-flow]
   ```

3. No API keys required for the `none` provider (no AI, signal-only audit).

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
- `../docs/audit/01-inventory.md`
- `../docs/audit/02-gaps.md`
- `../docs/audit/03-misconfigurations.md`
- `.sdat-cache/signals.json`
- `.sdat-cache/decisions.json`

### With Archify diagrams

```bash
cd .system-design-tool
ARCHIFY_ENABLED=true make audit TARGET=../
```

This additionally produces:
- `../docs/audit/diagrams/architecture.html` — interactive component diagram
- `../docs/audit/diagrams/workflow.html` — gap analysis flow diagram
- `../docs/audit/diagrams/data-flow.html` — risk propagation diagram

### What happens under the hood

```mermaid
flowchart TD
    A["make audit"] --> B["1. Load config.yaml"]
    B --> C["2. Validate TARGET path<br/>(no drive roots, no symlinks)"]
    C --> D["3. Run each enabled scanner<br/>against TARGET"]
    D --> E["4. Produce .sdat-cache/signals.json"]
    E --> F["5. Build context summary<br/>(1-2K tokens)"]
    F --> G["6. Invoke AI auditor<br/>→ .sdat-cache/decisions.json"]
    G --> H["7. Render three reports<br/>→ docs/audit/"]
    H --> I{Archify enabled?}
    I -->|Yes| J["8. Generate interactive diagrams<br/>→ docs/audit/diagrams/"]
    I -->|No| K["9. Done!"]
    J --> K
```

---

## 5. Reading the Reports

### 01-inventory.md

Shows every system-design concept the tool found *implemented* in the project. Each entry includes:
- Concept name and category
- Confidence score
- Evidence file path and line range
- How it's wired in
- **With Archify:** Open `architecture.html` to see an interactive diagram of all implemented components

### 02-gaps.md

Shows concepts that *should* be present (based on the project type — e.g., a payment API should have rate limiting) but aren't found at all. Each gap includes:
- Priority (critical / high / medium / low)
- Why the concept matters for *this specific project*
- How to add it (1-3 sentences)
- **With Archify:** Open `workflow.html` to see where the architecture breaks down

### 03-misconfigurations.md

The high-signal report. Shows concepts that exist but are fragile:
- Cache without TTL
- Retries without max attempts or jitter
- JWT without audience validation
- Unbounded pagination queries
- No graceful shutdown
- Hardcoded credentials in config

Each misconfiguration includes the affected file, line range, and a fix recommendation.
- **With Archify:** Open `data-flow.html` to see how data moves through misconfigured components

---

## 6. Using Archify Diagrams

### Opening Diagrams

Archify produces single-file HTML documents — no server required:

```bash
# Open in default browser
open docs/audit/diagrams/architecture.html

# Or on Windows
start docs/audit/diagrams/architecture.html
```

### Diagram Types

| Diagram | What It Shows | When to Use |
|---------|--------------|-------------|
| **Architecture** | All implemented components, services, databases, and their connections | Onboarding new team members, architecture reviews |
| **Workflow** | Missing process flows, CI/CD gaps, approval chains | Identifying what's broken in your delivery pipeline |
| **Data Flow** | How data moves through misconfigured components | Security reviews, data governance audits |

### Interactive Features

- **Zoom & Pan:** Navigate large architecture diagrams
- **Click to Expand:** Click any component to see its SDAT finding details
- **Export:** Download as PNG, SVG, or Mermaid source
- **Search:** Find specific concepts across all diagrams

---

## 7. Understanding Knowledge Base Categories

SDAT covers 18 categories across the full spectrum of modern system design:

| # | Category | Concepts | Domain |
|---|----------|----------|--------|
| 1 | Caching | Redis, CDN, application-level, invalidation | Performance |
| 2 | Reliability | Circuit breaker, retries, bulkhead, graceful shutdown | Resilience |
| 3 | Data Management | Connection pooling, query optimization, transactions, sharding | Data |
| 4 | Security | Auth, input validation, secret management, CORS, rate limiting | Security |
| 5 | Observability | Logging, metrics, tracing, APM, alerting | Monitoring |
| 6 | Performance | Async patterns, pagination, compression | Performance |
| 7 | Scalability | Horizontal scaling, auto-scaling, edge computing | Scale |
| 8 | API Design | REST, GraphQL, gRPC, versioning, idempotency | Integration |
| 9 | Storage | Object, block, file, time-series, document, graph | Data |
| 10 | Container & Orchestration | Docker, Kubernetes, Helm, service mesh | Infrastructure |
| 11 | CI/CD & GitOps | Pipelines, IaC, blue/green, canary | DevOps |
| 12 | **Live Streaming & Media** | HLS/DASH, WebRTC, RTSP/RTMP, transcoding, DRM | **Real-Time Media** |
| 13 | **Voice & Audio** | SIP/VoIP, codecs, ASR, TTS, VAD, noise cancellation | **Real-Time Audio** |
| 14 | **NLP & Text Processing** | Tokenization, NER, sentiment, embeddings, RAG | **AI/ML** |
| 15 | **Transformers & AI Models** | Attention, model serving, quantization, LoRA, LLM orchestration | **AI/ML** |
| 16 | **AI/ML Infrastructure** | ML pipelines, feature stores, model registry, experiment tracking | **AI/ML** |
| 17 | **Networking & Communication** | TCP/UDP, HTTP/2 & 3, WebSocket, message queues, service mesh | **Networking** |
| 18 | **Cybersecurity** | Threat modeling, zero trust, SIEM/SOC, WAF/DDoS, compliance | **Security** |

---

## 8. Updating SDAT

When you need the latest features:

```bash
cd .system-design-tool
git submodule update --remote
# Review changes:
git diff HEAD
```

Commit the submodule pointer update to your host repo:

```bash
cd ../
git add .system-design-tool
git commit -m "chore: update sdat submodule"
```

---

## 9. Troubleshooting

### "Scanner not found for file extension `.xyz`"

The file extension isn't registered in `scanners/registry.yaml`. Add it or open an issue.

### "AI auditor CLI not found"

Install the required tool or switch to `provider: none` in `config.yaml`.

### "PermissionError: target path is a drive root"

You passed `/` or `C:\` as TARGET. Pass a specific project directory. Use `--force` to override.

### "0 signals produced"

Either the project genuinely uses none of the concepts in the knowledge base (unlikely), or no scanners are enabled. Check `config.yaml`.

### "Archify diagrams not generated"

Ensure `archify.enabled: true` is set in `config.yaml`. Check that the renderer produced valid markdown reports first.

### Reports are stale after code changes

Re-run `make audit`. Reports are generated fresh every run. Historical reports are stored in `docs/audit/runs/<timestamp>/`.

---

## 10. Using SDAT with AI Coding Agents

### Claude Code

```
In .system-design-tool/:
claude -p "Run the system-design audit against ../ and produce the three reports in docs/audit/ with Archify diagrams"
```

### Cursor

```
In .system-design-tool/:
Run the system-design audit and generate the three reports in docs/audit/ with optional Archify diagrams
```

### Google Anti-gravity

```
In .system-design-tool/:
Run the system-design audit. Use the Claude Code adapter. Target is ../. Generate Archify diagrams if enabled.
```

### General pattern

The prompt to any agent is always the same structure:
1. "Run the scanners in `scanners/` against the target repo (read TARGET from `config.yaml`)"
2. "Produce `signals.json` in `.sdat-cache/`"
3. "Run the AI audit using the prompts in `auditor/prompts/`"
4. "Render the three reports to `docs/audit/` using the renderer in `renderer/`"
5. "If Archify is enabled, generate interactive diagrams from the reports"

---

## 11. FAQ

**Q: Does SDAT run on my target repo's code?**
No. It only reads. It writes three markdown files to `docs/audit/` and two JSON files to its own `.sdat-cache/`.

**Q: Do I need an API key?**
No. The default `none` auditor works without any API key. Ollama requires a local server. Claude Code and Cursor use their own local CLI auth.

**Q: Can I customize the knowledge base?**
Yes. Edit files in `concepts/` and run `make rebuild-kb-index`. See PHASES.md Phase 1 and Phase 11.

**Q: How long does an audit take?**
Scanning: < 60s for 100k LOC. AI audit: 1–5 minutes depending on LLM latency. Rendering: < 1s. Total: under 10 minutes.

**Q: Can I run SDAT in CI?**
Yes, planned for Phase 12. Currently runs locally only.

**Q: What is Archify and do I need it?**
[Archify](https://github.com/tt-a1i/archify) is an agent skill for generating interactive architecture, workflow, sequence, data-flow, and lifecycle diagrams. It's optional — SDAT works fully without it. Enable it with `archify.enabled: true` in `config.yaml` to get visual diagrams alongside your reports.

**Q: Are Archify diagrams secure?**
Yes. Archify receives only parsed, structured data from SDAT reports — never raw source code. Generated HTML is self-contained with no external resource loading.

**Q: Can I add concepts for my specific domain (e.g., live streaming, ML)?**
Absolutely. SDAT's knowledge base is designed for community contribution. See `concepts/CONTRIBUTING.md` for the concept file schema. We actively seek contributions for live streaming, voice, NLP, transformers, AI/ML, networking, and cybersecurity domains.
