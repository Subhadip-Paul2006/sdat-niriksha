# System Design Concept Coverage & Evidence Model

This document establishes the verified inventory, taxonomy, and executable coverage of the system design concepts audited by **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. Methodology & Coverage Integrity

In SDAT, **"Names are clues; behavior is evidence."**

We enforce a strict distinction between theoretical documentation, AST-derived static facts, and live runtime behavior:
- **Never infer project purpose from language alone:** A programming language describes how code is written, never what a system does. Backend REST rules are never evaluated against a CLI tool or game simply because it is written in Python or TypeScript.
- **Specification != Implementation:** A concept existing as a Markdown specification (`concepts/**/*.md`), a YAML rule (`config/rules/signals/*.yaml`), or an entry in `concepts/INDEX.yaml` does not prove executable testability.
- **Static Analysis vs. Runtime Telemetry:** Static AST scanning cannot determine dynamic properties such as P99 latency SLAs, database connection pool exhaustion under load, cache hit/miss ratios, or distributed hot-partition imbalances. Such concepts are classified strictly under `REQUIRES_EXTERNAL_EVIDENCE`.

---

## 2. Concept Status Classification Taxonomy

Every concept evaluated by SDAT is classified into one of the following authoritative states:

| Status | Definition | Executable Rule Present | Verified in Test Suite |
|:-------|:-----------|:-----------------------:|:----------------------:|
| `COMPLETE — VERIFIED` | Fully implemented with multi-language scanner rules, evaluator dispatch, and dedicated regression test assertions. | Yes | Yes |
| `IMPLEMENTED — VERIFICATION REQUIRED` | Executable AST/signal rules and agent dispatch exist, but broader end-to-end integration test coverage is required. | Yes | Partial |
| `PARTIAL` | Detection logic exists for basic presence (e.g. library imports), but misconfiguration or deep behavioral analysis is pending. | Partial | Partial |
| `SPECIFICATION ONLY` | High-level system design specification and smell catalog exist in `concepts/`, but no automated code scanner rule has been implemented yet. | No | No |
| `REGISTERED BUT NOT EXECUTED` | Registered in `sdat.knowledge.registry` for forward taxonomy compatibility, but lacks an active agent evaluator or rule dispatch path. | No | No |
| `REQUIRES EXTERNAL EVIDENCE` | System design invariant requires live production telemetry, metrics, or execution profiles; static AST evidence is fundamentally insufficient. | N/A | Yes |

---

## 3. Grounded Concept Inventory Breakdown

Based on our multi-source taxonomy audit reconciling `concepts/INDEX.yaml` (88 legacy concepts), `sdat/knowledge/registry.py` (88 canonical concepts), and the expanded domain packs:

```
Total Expanded Catalog: 155 entries
├── COMPLETE — VERIFIED: 11 concepts (7.1%)
├── IMPLEMENTED — VERIFICATION REQUIRED: 83 concepts (53.5%)
├── PARTIAL: 18 concepts (11.6%)
├── REGISTERED BUT NOT EXECUTED: 22 concepts (14.2%)
├── REQUIRES EXTERNAL EVIDENCE: 9 concepts (5.8%)
└── SPECIFICATION ONLY: 12 concepts (7.7%)
```

### 3.1 Complete & Verified Concepts (Core Tier 1)

These 11 concepts have end-to-end AST extractors, canonical signal rules, swarm dispatch, and dedicated assertions in the test suite:

1. `core.caching` (Legacy alias: `foundation.caching`)
   - **Evaluated by:** `F-01 Caching Agent`
   - **Scanners:** Python (`redis`, `functools.lru_cache`, `cachetools`), TypeScript (`ioredis`, `node-cache`), Go (`go-redis`).
   - **Verifications:** Import presence, TTL argument inspection (`ex=`, `px=`), eviction policy declarations.
2. `core.retries` (Legacy alias: `foundation.retries`)
   - **Evaluated by:** `F-02 Retries Agent`
   - **Scanners:** Python (`tenacity`, `urllib3.util.retry`), TypeScript (`p-retry`, `axios-retry`), Java (`resilience4j.retry`).
   - **Verifications:** Backoff strategy presence, exponential jitter checks, max-retries capping.
3. `core.circuit-breaker` (Legacy alias: `foundation.circuit-breaker`)
   - **Evaluated by:** `F-03 Circuit Breaker Agent`
   - **Scanners:** Python (`pybreaker`, `tenacity`), Go (`gobreaker`), Java (`resilience4j.circuitbreaker`).
   - **Verifications:** Fallback handler definitions, failure rate thresholds, reset timeout configurations.
4. `core.rate-limiting` (Legacy alias: `foundation.rate-limiting`)
   - **Evaluated by:** `F-04 Rate Limiting Agent`
   - **Scanners:** Python (`slowapi`, `redis-limiter`), Go (`rate`, `ulule/limiter`), TypeScript (`express-rate-limit`).
5. `core.structured-logging` (Legacy alias: `foundation.logging`)
   - **Evaluated by:** `F-09 Logging Agent`
   - **Scanners:** Python (`structlog`, `loguru`), Go (`zap`, `zerolog`, `slog`), TypeScript (`pino`, `winston`).
6. `core.secrets-management` (Legacy alias: `foundation.config`)
   - **Evaluated by:** `F-10 Secrets Agent`
   - **Scanners:** Environment loaders (`dotenv`, `godotenv`, `viper`, `pydantic-settings`).
   - **Security Invariant:** Zero hardcoded API keys or plaintext private keys in source trees.
7. `backend.api-architecture`
   - **Evaluated by:** `D-01 API Design Agent`
   - **Scanners:** FastAPI, Flask, Express, NestJS, Gin, Echo route definitions and schema validation.
8. `backend.authentication`
   - **Evaluated by:** `F-11 Auth Agent`
   - **Scanners:** JWT verification, bcrypt password hashing, OAuth2 token endpoints.
9. `deployment.ci-cd`
   - **Evaluated by:** `D-21 DevOps Agent`
   - **Scanners:** File existence and structural checks for `.github/workflows/*.yml`, `.gitlab-ci.yml`, `Jenkinsfile`.
10. `data.orm`
    - **Evaluated by:** `F-12 Database Agent`
    - **Scanners:** SQLAlchemy, Prisma, GORM, Django ORM, TypeORM query and index structures.
11. `messaging.event-driven` (Legacy alias: `foundation.message-queues`)
    - **Evaluated by:** `F-15 Message Queue Agent`
    - **Scanners:** Kafka, RabbitMQ, Celery, BullMQ, NATS pub/sub bindings.

---

## 4. Concepts Requiring External Runtime Evidence

The following 9 concepts cannot be validated through static source code scanning alone. In an SDAT audit, if external runtime telemetry is absent, SDAT emits `REQUIRES_EXTERNAL_EVIDENCE` or `INSUFFICIENT_EVIDENCE` instead of an erroneous false-PASS:

1. `core.connection-pooling-exhaustion`
   - **Limitation:** AST can detect pool configuration (e.g., `pool_size=20`), but cannot observe dynamic thread contention, connection leaks, or exhaustion during traffic spikes.
2. `core.hot-partition-imbalance`
   - **Limitation:** Static code can inspect partition key hashing strategies (e.g., `hash(user_id)`), but cannot measure live key distribution skew or node hotspotting without production metrics.
3. `performance.p99-latency-budget`
   - **Limitation:** Latency is a runtime physical execution property dependent on CPU scheduling, network topology, and database IOPS. Static code cannot verify whether a 50ms P99 SLA is met.
4. `resilience.failover-convergence-time`
   - **Limitation:** Measuring failover recovery duration requires real cluster partition simulation (chaos testing) and heartbeat logs.
5. `scalability.auto-scaling-responsiveness`
   - **Limitation:** Dynamic pod/instance autoscaling depends on Kubernetes metrics server lag and container startup times.
6. `storage.write-amplification`
   - **Limitation:** SSD block endurance and LSM-tree compaction overhead require kernel and storage engine I/O telemetry.
7. `networking.dns-propagation-delay`
   - **Limitation:** Edge TTL expiration and recursive resolver behavior require multi-region network probes.
8. `concurrency.thread-deadlock-detection`
   - **Limitation:** Complex multi-lock acquisitions under heavy non-deterministic concurrency require thread dumps or eBPF profiling.
9. `memory.leak-under-sustained-load`
   - **Limitation:** Heap fragmentation and memory leaks over days of execution require continuous runtime APM telemetry.

---

## 5. Evidence Decision Model

The Mermaid flowchart below illustrates SDAT's evidence evaluation pipeline, distinguishing static AST facts from configuration declarations and external runtime telemetry to guarantee zero false-PASS outcomes.

```mermaid
flowchart TD
    START([Input Evidence Fact]) --> CLASSIFY{Classify Required\nEvidence Source}
    
    CLASSIFY -- "Static Code / AST" --> CHK_AST{AST Pattern\nDetected in Code?}
    CLASSIFY -- "Configuration" --> CHK_CFG{Config Key / Value\nDeclared & Valid?}
    CLASSIFY -- "Runtime Dependent" --> CHK_TELEM{Runtime Telemetry\nProvided in Audit?}

    subgraph S_STATIC["Static Code Evaluation"]
        CHK_AST -- "Missing Entirely" --> S_MISSING["Decision: MISSING\nPriority: Critical/High\nSeverity: Absent Pattern"]
        CHK_AST -- "Imports Present Only" --> CHK_USAGE{Actual Behavioral\nCall / Usage?}
        CHK_USAGE -- "No Behavioral Call" --> S_MISCONFIG["Decision: MISCONFIGURED\nSmell: Dead Import / Unused Client"]
        CHK_USAGE -- "Behavioral Call Verified" --> CHK_SMELLS{Smell Checklist\n(e.g., Missing TTL, No Jitter)}
        CHK_SMELLS -- "Smell Triggered" --> S_MISCONFIG2["Decision: MISCONFIGURED\nActionable Remediation Card"]
        CHK_SMELLS -- "Clean Implementation" --> S_PASS["Decision: IMPLEMENTED\nConfidence: 0.85 - 1.0\nInfo Level Finding"]
    end

    subgraph S_CONFIG["Configuration Evaluation"]
        CHK_CFG -- "Missing Key" --> C_MISSING["Decision: MISSING\nExample: No connection timeout"]
        CHK_CFG -- "Hardcoded Secret" --> C_CRITICAL["Decision: MISCONFIGURED\nPriority: CRITICAL\nViolation: Plaintext Credential"]
        CHK_CFG -- "Valid Environment Binding" --> C_PASS["Decision: IMPLEMENTED\nConfidence: 0.95"]
    end

    subgraph S_RUNTIME["Runtime Telemetry Boundary"]
        CHK_TELEM -- "No Telemetry Bundle" --> R_REQUIRES["Decision: REQUIRES_EXTERNAL_EVIDENCE\nStatus: UNVERIFIED\nExplicit Disclosure of Static Limits"]
        CHK_TELEM -- "Telemetry Contradicts Code" --> R_MISCONFIG["Decision: MISCONFIGURED\nExample: High P99 despite caching"]
        CHK_TELEM -- "Telemetry Confirms SLA" --> R_PASS["Decision: IMPLEMENTED\nConfidence: 0.90+"]
    end

    S_MISSING & S_MISCONFIG & S_MISCONFIG2 & S_PASS --> MERGER[Decision Aggregation & Report Generation]
    C_MISSING & C_CRITICAL & C_PASS --> MERGER
    R_REQUIRES & R_MISCONFIG & R_PASS --> MERGER

    classDef pass fill:#16a34a,stroke:#15803d,color:#ffffff;
    classDef warn fill:#ca8a04,stroke:#a16207,color:#ffffff;
    classDef fail fill:#dc2626,stroke:#b91c1c,color:#ffffff;
    classDef neutral fill:#2563eb,stroke:#1d4ed8,color:#ffffff;

    class S_PASS,C_PASS,R_PASS pass;
    class S_MISCONFIG,S_MISCONFIG2,R_REQUIRES warn;
    class S_MISSING,C_MISSING,C_CRITICAL,R_MISCONFIG fail;
    class START,CLASSIFY,MERGER neutral;
```
