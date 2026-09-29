# System Design Audit Tool (SDAT)

A portable, language-agnostic **system-design auditor** that you drop into any codebase as a submodule. It **classifies** the project type across 24 categories (networking, blockchain, IoT, ML/NLP, Android/iOS, OS dev, agentic automation, bots, hacking tools, database internals, and more), **researches similar projects** on the internet, then dispatches a **swarm of 20 domain-specialized AI agents** that audit in parallel, producing **five reports** — research, transparency, inventory, gaps, and misconfigurations.

SDAT is complemented by **[Archify](https://github.com/tt-a1i/archify)**, an agent skill for generating self-contained interactive architecture, workflow, sequence, data-flow, and lifecycle diagrams — ideal for visualizing the findings SDAT produces.

```mermaid
flowchart TD
    subgraph A["🏠 Your Target Repository"]
        direction TB
        subgraph B[".system-design-tool/ (SDAT Submodule)"]
            direction TB
            KB["📚 Knowledge Base<br/>Layer 1<br/>120+ Concepts with<br/>owning_agent per concept"]
            S1["🔍 Scanners<br/>Layer 1.5<br/>10 language adapters"]
            KB <--> S1
            subgraph C["🤖 Swarm<br/>Layer 2"]
                A1["A-01 API Surface"]
                A2["A-02 AuthN & AuthZ"]
                A3["A-03 Billing & Tokenization"]
                A4["A-04 Data Layer"]
                A5["A-05 Caching & Perf"]
                A6["A-06 Reliability"]
                A7["A-07 Observability"]
                A8["A-08 Async & Messaging"]
                A9["A-09 Infrastructure"]
                A10["A-10 AI/LLM Integration"]
                MERGE["Merger<br/>(dedupe + rank)"]
                A1 & A2 & A3 & A4 & A5 --> MERGE
                A6 & A7 & A8 & A9 & A10 --> MERGE
            end
            S1 -->|signals.json| C
            R["📄 Renderer<br/>Layer 3"]
            MERGE -->|decisions.json| R
        end
        subgraph D["📁 docs/audit/ (Output)"]
            SW["00-swarm-report.md<br/>Agent transparency"]
            I["01-inventory.md"]
            G["02-gaps.md"]
            M["03-misconfigurations.md"]
        end
        R --> SW & I & G & M
    end

    subgraph E["🔧 AI Providers"]
        CC["Claude Code"]
        OL["Ollama (local)"]
        CU["Cursor"]
        AG["Anti-Gravity"]
        NO["None (stub)"]
    end

    C -.->|adapter per agent| E

    subgraph F["🎨 Visualization"]
        AF["Archify<br/>Interactive Diagrams<br/>Mermaid Export"]
    end
    D -.->|feed findings| AF
```

---

## Who It's For

- **Open-source contributors** onboarding into an unfamiliar project who need to know where the architectural risk lives.
- **Hackathon teams** who forked a starter repo and need a fast read on what system-design pieces are already wired in versus what they need to build.
- **Engineers auditing friends' or colleagues' projects** before suggesting changes.
- **Anyone studying system design** who wants to see how concepts map onto real codebases.
- **Teams building live streaming, voice, NLP, AI/ML, networking, or cybersecurity systems** who need to validate their architecture against best practices.

---

## What It Does

Given any repository, SDAT **classifies** the project type, **researches similar projects** on the internet, then dispatches a **swarm of 20 domain-specialized AI agents** that audit in parallel, producing **five** deterministic markdown reports under `docs/audit/`:

| Report | File | What It Tells You |
|--------|------|-------------------|
| **Research Report** *(read first)* | `00-research-report.md` | Project classification, similar open-source projects, peer patterns, best-practice references, self-improvement notes |
| **Swarm Report** *(read second)* | `01-swarm-report.md` | Which agents ran (selected by classification), what each found, redirects, coverage map |
| **Inventory** | `02-inventory.md` | Which system-design concepts are already implemented, where, and how |
| **Gaps** | `03-gaps.md` | Which concepts *should* be present but are missing — with priority |
| **Misconfigurations** | `04-misconfigurations.md` | Which concepts exist but are fragile — the report that prevents crashes |

Each finding is annotated with the **owning agent ID** so you can trace every result back to the specialist that produced it.

## Knowledge Base Coverage

SDAT's knowledge base covers **120+ system-design concepts** across **18 categories**, including:

```mermaid
mindmap
  root((SDAT Knowledge Base))
    Distributed Systems
      Load Balancing
      Service Discovery
      Circuit Breaker
      Event Sourcing
      CQRS
      Distributed Locking
      Leader Election
      Consensus Algorithms
    Caching & Performance
      Redis Caching
      CDN Caching
      Application Caching
      Cache Invalidation
      Write-Through / Write-Behind
      Cache Stampede Prevention
    Reliability & Resilience
      Retries & Backoff
      Bulkhead Pattern
      Graceful Shutdown
      Health Checks
      Chaos Engineering
      SLA / SLO / SLI
    Data Management
      Connection Pooling
      Query Optimization
      Database Transactions
      Sharding & Partitioning
      Data Replication
      Event Streaming
      Change Data Capture
    Security
      Authentication & Authorization
      Input Validation
      Secret Management
      CORS Configuration
      Rate Limiting
      DDoS Protection
      mTLS & Zero Trust
    Observability
      Structured Logging
      Metrics & Monitoring
      Distributed Tracing
      APM Integration
      Alerting & Paging
      Audit Logging
    Scalability
      Horizontal Scaling
      Auto-Scaling Policies
      Database Scaling
      Message Queue Scaling
      Edge Computing
      CDN Strategy
    API Design
      REST Best Practices
      GraphQL Schema Design
      gRPC & Protobuf
      API Versioning
      Pagination Strategies
      Idempotency
      Webhook Design
    Storage
      Object Storage (S3)
      Block Storage
      File Systems
      Time-Series DBs
      Document DBs
      Graph DBs
      Data Lake / Warehouse
    Container & Orchestration
      Docker Best Practices
      Kubernetes Deployment
      Helm Charts
      Service Mesh (Istio)
      Container Security
      Resource Management
    Live Streaming & Media
      HLS / DASH Streaming
      WebRTC Signaling
      RTSP / RTMP Ingestion
      Media Transcoding
      Adaptive Bitrate
      CDN for Media
      DRM Protection
    Voice & Audio
      SIP / VoIP Signaling
      Audio Codecs (Opus, AAC)
      Real-Time Audio Processing
      Speech-to-Text Pipeline
      Text-to-Speech Pipeline
      Voice Activity Detection
      Noise Cancellation
    NLP & Text Processing
      Tokenization Strategies
      Named Entity Recognition
      Sentiment Analysis
      Text Classification
      Named Entity Linking
      Language Detection
      Text Embeddings
      RAG Pipeline Design
    Transformers & AI Models
      Transformer Architecture
      Attention Mechanisms
      Model Serving (vLLM, Triton)
      Model Quantization
      LoRA / PEFT Fine-Tuning
      Prompt Engineering Patterns
      LLM Orchestration
      Embedding Models
    AI/ML Infrastructure
      ML Pipeline Orchestration
      Feature Stores
      Model Registry & Versioning
      Experiment Tracking
      Training Infrastructure (GPU clusters)
      Inference Optimization
      A/B Testing for Models
      Data Labeling Pipelines
    Networking & Communication
      TCP/UDP Protocols
      HTTP/2 & HTTP/3 (QUIC)
      WebSocket Connections
      gRPC Streaming
      Message Queues (Kafka, RabbitMQ)
      Service Communication Patterns
      Network Topology Design
    Cybersecurity
      Threat Modeling
      Penetration Testing
      Vulnerability Scanning
      SIEM & SOC Integration
      Zero Trust Architecture
      Intrusion Detection/Prevention
      Cryptographic Protocols
      Compliance (SOC2, HIPAA, GDPR)
    DevOps & GitOps
      CI/CD Pipelines
      Infrastructure as Code (Terraform)
      Configuration Management
      Secrets Management (Vault)
      GitOps Workflows
      Blue/Green & Canary Deployments
      Immutable Infrastructure
```

---

## Quick Start

```bash
# 1. In your forked target repository:
git submodule add https://github.com/<your-username>/system-design-tool.git .system-design-tool
git submodule update --init --recursive

# 2. Run the audit
cd .system-design-tool
make audit TARGET=../
# or, equivalently:
./run.sh audit ../

# 3. Read the reports — start with the swarm report
ls ../docs/audit/
cat ../docs/audit/00-swarm-report.md   # see who did what
cat ../docs/audit/03-misconfigurations.md   # critical findings first
cat ../docs/audit/02-gaps.md            # what needs building
cat ../docs/audit/01-inventory.md       # what's already there
```

## Visualize with Archify

After running an audit, use [Archify](https://github.com/tt-a1i/archify) to generate interactive diagrams from your findings:

```bash
# Feed SDAT findings to Archify for visualization
archify generate --input docs/audit/ --output diagrams/audit-architecture.html
```

Archify produces portable, single-file HTML diagrams with interactive reach (upstream/downstream tracing), PNG export, and share cards — ideal for presenting audit results to stakeholders.

---

## Supported Languages

| Backend | Frontend | Status |
|---------|----------|--------|
| Python (FastAPI, Django, Flask) | React | ✅ Stable |
| Node.js (Express, NestJS) | Next.js | ✅ Stable |
| TypeScript | Vue | ✅ Stable |
| Go | Svelte | ✅ Stable |
| PHP (Laravel, Symfony) | Angular | 🟡 Partial |
| Java / Kotlin | — | 🟡 Partial |
| Ruby (Rails) | — | 🟡 Partial |

---

## How It Works — The Swarm Pipeline

```mermaid
flowchart LR
    subgraph SRC["📂 Target Repository"]
        PY[".py files"]
        TS[".ts/.tsx files"]
        GO[".go files"]
        CFG["config files"]
        DP["deployment files"]
    end

    subgraph SCAN["🔍 Layer 1.5: Scanners"]
        PS[Python Scanner]
        TSS[TypeScript Scanner]
        GS[Go Scanner]
        FS[Frontend Scanner]
    end

    subgraph KB["📚 Layer 1: Knowledge Base"]
        IDX[INDEX.yaml]
        CON[Concept Files<br/>120+ concepts with owning_agent]
        IDX --- CON
    end

    subgraph SWARM["🤖 Layer 2: Swarm Orchestrator"]
        subgraph AGENTS["10 Domain Agents (parallel)"]
            A1[A-01 API Surface]
            A2[A-02 AuthN & AuthZ]
            A3[A-03 Billing & Tokenization]
            A4[A-04 Data Layer]
            A5[A-05 Caching & Performance]
            A6[A-06 Reliability]
            A7[A-07 Observability]
            A8[A-08 Async & Messaging]
            A9[A-09 Infrastructure & Deployment]
            A10[A-10 AI/LLM Integration]
        end
        MERGE["Merger<br/>(dedupe + rank + redirect)"]
    end

    subgraph REND["📄 Layer 3: Renderer"]
        SWR[Swarm Report]
        RI[Inventory]
        RG[Gaps]
        RM[Misconfigurations]
    end

    subgraph OUT["📁 Output: docs/audit/"]
        O0["00-research-report.md"]
        O1["01-swarm-report.md"]
        O2["02-inventory.md"]
        O3["03-gaps.md"]
        O4["04-misconfigurations.md"]
    end

    SRC --> SCAN
    SCAN -->|signals.json| SWARM
    KB -->|INDEX.yaml + kb-slice/ per agent| SWARM
    AGENTS --> MERGE
    MERGE --> REND
    REND --> OUT
```

**Data flow is strictly unidirectional:** Scanners → signals.json → Swarm Orchestrator (fan-out to agents) → per-agent decisions.json → Merger → unified decisions.json → Renderer → reports. No layer feeds back into an earlier one.

---

## What It Does NOT Do

- ❌ It does not modify your code. It is a read-only auditor.
- ❌ It does not require any cloud API keys. The default knowledge base is local.
- ❌ It does not push to GitHub, open pull requests, or touch remotes.
- ❌ It does not execute arbitrary code from the target repo.
- ❌ It does not read secret files (`.env`, `*.key`, `*.pem`).

---

## Documentation Index

Before contributing or extending, read in this order:

1. **[PRD.md](PRD.md)** — what the product is, who uses it, what it must do.
2. **[TRD.md](TRD.md)** — how the four-layer architecture works internally.
3. **[SECURITY.md](SECURITY.md)** — trust boundaries, threat model, and why the tool is safe to run on untrusted forks.
4. **[PHASES.md](PHASES.md)** — the implementation roadmap from Phase 0 to Phase 12.
5. **[SETUP.md](SETUP.md)** — installation, prerequisites, and daily usage.
6. **[AI_INSTRUCTIONS.md](AI_INSTRUCTIONS.md)** — the behavioral contract for AI agents operating on this codebase.

## Project Architecture at a Glance

```mermaid
flowchart TD
    subgraph USR["👤 User"]
        CMD["make audit TARGET=../"]
    end

    subgraph SDAT["🔧 SDAT Core"]
        ORCH["orchestrator.py<br/>CLI Entry Point"]
        CONF["config.yaml<br/>Scanner & Auditor Config"]
        ORCH -->|reads| CONF
    end

    subgraph PIPELINE["⚙️ Pipeline"]
        DISC["1. File Discovery<br/>Walk target, filter extensions"]
        SCAN["2. Scanning<br/>tree-sitter + regex heuristics"]
        SIGNAL["3. Signal Generation<br/>presence / absence / weakness / config"]
        CTX["4. Context Build<br/>1-2K token repo summary"]
        AUDIT["5. AI Audit<br/>3 prompts → JSON decisions"]
        VALID["6. Validation<br/>JSON schema enforcement"]
        RENDER["7. Rendering<br/>Jinja2 → markdown reports"]
    end

    subgraph CACHE["💾 .sdat-cache/"]
        SIG["signals.json"]
        DEC["decisions.json"]
        MAN["manifest.json"]
    end

    subgraph DOCS["📄 docs/audit/"]
        R1["01-inventory.md"]
        R2["02-gaps.md"]
        R3["03-misconfigurations.md"]
    end

    CMD --> ORCH
    ORCH --> DISC --> SCAN --> SIGNAL --> CTX --> AUDIT --> VALID --> RENDER
    SIGNAL --> SIG
    AUDIT --> DEC
    ORCH --> MAN
    RENDER --> DOCS
```

## System Design Concepts Spectrum

SDAT audits projects across the full spectrum of modern system design:

```mermaid
graph LR
    subgraph BASIC["🏗️ Foundation"]
        L1["Load Balancing"]
        L2["Caching"]
        L3["Connection Pooling"]
        L4["Health Checks"]
    end

    subgraph ADVANCED["⚡ Advanced Patterns"]
        A1["Circuit Breaker"]
        A2["Event Sourcing"]
        A3["CQRS"]
        A4["Saga Pattern"]
        A5["Bulkhead Isolation"]
        A6["Rate Limiting"]
    end

    subgraph MODERN["🚀 Modern Architecture"]
        M1["Microservices"]
        M2["Service Mesh"]
        M3["Event-Driven"]
        M4["Serverless"]
        M5["Edge Computing"]
        M6["Zero Trust Security"]
    end

    subgraph AI_ML["🧠 AI / ML Systems"]
        X1["LLM Orchestration"]
        X2["RAG Pipelines"]
        X3["Model Serving"]
        X4["Feature Stores"]
        X5["MLflow / Experiment Tracking"]
        X6["Embedding Databases"]
    end

    subgraph REALTIME["📡 Real-Time Systems"]
        R1["WebRTC / Live Streaming"]
        R2["WebSocket / Socket.IO"]
        R3["Kafka / Event Streaming"]
        R4["Voice Processing (SIP/WebRTC)"]
        R5["NLP Pipelines (spaCy, HuggingFace)"]
    end

    subgraph SEC["🔐 Security & Compliance"]
        S1["mTLS & Certificate Mgmt"]
        S2["OAuth2 / OIDC"]
        S3["WAF / DDoS Protection"]
        S4["Secrets Management"]
        S5["SIEM Integration"]
        S6["GDPR / HIPAA Compliance"]
    end

    BASIC --> ADVANCED --> MODERN --> AI_ML
    MODERN --> REALTIME
    MODERN --> SEC
```

---

## Contributing

The knowledge base in `concepts/` is the heart of the tool. New system-design concepts, new language signals, and new audit-check heuristics are all welcome as pull requests. See `PHASES.md` Phase 11 for the contribution workflow.

## License

MIT.
