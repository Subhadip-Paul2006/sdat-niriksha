# SDAT General Systems Design, Networking & Infrastructure Coverage Matrix

**Document Version:** 1.0.0  
**Status:** Canonical Architectural Audit & Gap Matrix  
**Classification:** System Design Audit Tool (NIRĪKṢĀ / तन्त्रविन्यास-निरीक्षा)  
**Standard:** IEEE 24748 / ISO 42010 Architecture Knowledge Management  

---

## 1. Executive Summary & Audit Baseline

This document provides the authoritative baseline audit and coverage matrix for expanding SDAT (NIRĪKṢĀ) beyond project-specific rules into general-purpose system-design, networking, distributed-systems, reliability, performance, infrastructure, storage, and security auditing.

### 1.1 Status Classification Taxonomy

Every concept evaluated across the 24 domains is classified strictly according to repository reality using the following standardized labels:

* **`FULLY_COVERED_AND_TESTED`**: A meaningful concept definition, operational evaluation path, typed evidence handling, and automated unit/integration tests exist in the repository.
* **`PARTIALLY_COVERED`**: Related capabilities exist, but important checks, signals, or test assertions are missing.
* **`SPEC_ONLY`**: Documentation or concept specification exists (e.g. in `concepts/` or `concepts/INDEX.yaml`), but operational detection is not integrated or verified.
* **`DETECTION_POSSIBLE_NOT_IMPLEMENTED`**: Available source/configuration evidence could support a useful check, but the necessary rule, pattern matcher, or detector is missing.
* **`REQUIRES_CONFIG_EVIDENCE`**: A reliable assessment requires deployment manifests, proxy configuration, infrastructure-as-code, or topology metadata.
* **`REQUIRES_RUNTIME_TELEMETRY`**: Actual performance measurements, traffic behavior, latency percentiles, queue depth, or failure metrics are necessary.
* **`ARCHITECTURAL_CONTEXT_REQUIRED`**: Correct evaluation requires an explicit architectural decision, workload characteristic, or consistency guarantee that cannot safely be inferred from source code alone.
* **`NOT_SUPPORTED`**: The current architecture does not yet support a meaningful check for the concept.

### 1.2 Detection Layer Hierarchy

* **Level 1 — Static Source Analysis:** AST traversal, call target resolution, import matching, decorator extraction, and code pattern analysis across supported languages.
* **Level 2 — Deployment & Infrastructure Configuration:** Parsed configuration files including Dockerfiles, Docker Compose, Kubernetes YAML, Terraform, and proxy configurations (Nginx, Envoy, HAProxy).
* **Level 3 — Architecture & External Context:** Explicit design declarations, system architecture metadata, and documented contracts.
* **Level 4 — Runtime Telemetry:** Dynamic operational metrics including latency percentiles (p50/p95/p99), error budgets, connection pool saturation, and replication lag.

---

## 2. 24-Domain Coverage Matrix

| Domain ID | Domain Name | Core Topics | Pre-Expansion State | Post-Expansion Target | Primary Detection Layer | Implementation Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **D01** | Algorithmic Complexity & Architecture | Time/space complexity, data structures, Little's Law, Amdahl's Law, CPU/IO bounds, DoS risks | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Static AST) + Level 3 | **Batch 1 (High)** |
| **D02** | Scalability & Capacity Planning | Horizontal/vertical scaling, sharding, hot keys, admission control, autoscaling oscillations | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 2 + Level 4 | **Batch 1 (High)** |
| **D03** | Performance, Latency & Throughput | p50/p95/p99 percentiles, tail latency, connection pooling, batching, streaming vs buffering | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Pools/Timeouts) + Level 4 | **Batch 1 (High)** |
| **D04** | CAP Theorem & Distributed Consistency | PACELC, linearizability, eventual consistency, quorum reads/writes, split-brain, consensus | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Idempotency) + Level 3 | **Batch 1 (High)** |
| **D05** | OSI Model, TCP/IP & Networking | L4/L7 boundaries, socket lifecycle, TCP keepalive, DNS caching/TTL, HTTP/1.1-2-3, TLS 1.3 | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 2 (Configs) | **Batch 1 (High)** |
| **D06** | Proxies, Gateways, CDNs & Routing | Reverse proxies, API gateways, service mesh, header forwarding, TLS termination, CORS | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 2 (Proxy config) | **Batch 1 (High)** |
| **D07** | Load Balancing Algorithms | Round Robin, Least Connections, Consistent Hashing, Power of Two Choices, Locality-Aware | `SPEC_ONLY` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 2 (LB manifests) | **Batch 1 (High)** |
| **D08** | Consistent Hashing & Distributed Routing | Hash rings, virtual nodes, rendezvous hashing, shard keys, rebalancing costs, skew | `SPEC_ONLY` | `FULLY_COVERED_AND_TESTED` | Level 1 (Ring AST) + Level 3 | **Batch 2 (Resilience)** |
| **D09** | Caching & Content Delivery | Cache-aside, stampedes, thundering herds, invalidation, single-flight, memory pressure | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 + Level 4 (Hit ratio) | **Batch 1 (High)** |
| **D10** | Databases & Storage Systems | ACID/BASE, isolation anomalies, N+1 queries, connection exhaustion, WAL, CDC, sharding | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 (ORM/SQL) + Level 3 | **Batch 1 (High)** |
| **D11** | APIs, Service Communication & Workflows | REST, gRPC, GraphQL, idempotency keys, backoff/jitter, sagas, outbox, circuit breakers | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 (Client/Transport) | **Batch 1 (High)** |
| **D12** | Queues & Asynchronous Processing | Message brokers, consumer groups, dead-letter queues, backpressure, consumer lag, outbox | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 + Level 4 (Lag) | **Batch 2 (Resilience)** |
| **D13** | Reliability, Resilience & Availability | SPOF, circuit breakers, bulkheads, timeouts, load shedding, cascading failures, SLOs | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 + Level 3 + Level 4 | **Batch 2 (Resilience)** |
| **D14** | Security & Trust Boundaries | Threat models, RBAC/ABAC, JWT, mTLS, SQL injection, SSRF, IDOR, secrets rotation, CORS | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 (AST) + Level 2 | **Batch 1 (High)** |
| **D15** | Concurrency & Resource Management | Thread safety, race conditions, deadlocks, mutexes, thread pools, event loops, leaks | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Concurrency AST) | **Batch 2 (Resilience)** |
| **D16** | Observability & Operational Diagnostics | Structured logging, metrics, tracing, RED/USE metrics, high cardinality, alert fatigue | `FULLY_COVERED_AND_TESTED` | `EXPANDED_AND_TESTED` | Level 1 (SDKs) + Level 4 | **Batch 1 (High)** |
| **D17** | Containers & Cloud Infrastructure | Multi-stage Docker, non-root, k8s probes, requests/limits, HPA, PDBs, IaC drift | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 2 (Dockerfile/k8s) | **Batch 3 (Infra)** |
| **D18** | Application Architecture & Boundaries | Monolith vs microservices, hexagonal, clean architecture, DDD, modular boundaries | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Imports/Layers) + Level 3 | **Batch 1 (High)** |
| **D19** | Data Integrity, Transfer & Algorithms | Checksums, HMACs, chunked uploads, Bloom filters, pagination, schema evolution | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Algorithms) | **Batch 3 (Infra)** |
| **D20** | Multi-Tenancy, Data Governance & Privacy | Tenant isolation (schema/row), tenant cache keys, noisy neighbors, PII, encryption | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 3 | **Batch 3 (Infra)** |
| **D21** | Cost Efficiency & Resource Optimization | Idle resources, overprovisioning, cache vs DB costs, egress costs, unbounded work | `DETECTION_POSSIBLE_NOT_IMPLEMENTED` | `FULLY_COVERED_AND_TESTED` | Level 1 + Level 2 + Level 4 | **Batch 3 (Infra)** |
| **D22** | Protocol Evolution & Interoperability | Backward/forward compatibility, versioned endpoints, expand-and-contract migrations | `PARTIALLY_COVERED` | `FULLY_COVERED_AND_TESTED` | Level 1 (Migrations/Routes) | **Batch 2 (Resilience)** |
| **D23** | ML, NLP, Vector Search & AI Serving | Model serving, request batching, GPU scheduling, context limits, vector index, RAG bounds | `FULLY_COVERED_AND_TESTED` (Code) | `EXPANDED_AND_TESTED` (Infra) | Level 1 + Level 3 | **Batch 3 (Infra)** |
| **D24** | Advanced Networking & Infrastructure | Anycast, BGP, multi-region failover, overlay networks, MTU, connection draining | `SPEC_ONLY` | `FULLY_COVERED_AND_TESTED` (Manifests) | Level 2 (Configs) + Level 4 | **Batch 3 (Infra)** |

---

## 3. Detailed Audit by Domain & Topic

### Domain 1: Foundational Architecture & Algorithmic Complexity
* **Time and Space Complexity (O(1), O(log n), O(n), O(n²), Exponential):** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (AST scanners can detect nested loops over collections, deep recursive functions, and quadratic string concatenation).
* **Algorithmic Efficiency & Data Structures:** `PARTIALLY_COVERED` (General collection instantiations observed; efficiency trade-offs require static pattern detection).
* **Workload Characteristics (CPU, Memory, I/O, Network):** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Blocking calls inside async loops detected via AST).
* **Coupling, Cohesion & Separation of Concerns:** `FULLY_COVERED_AND_TESTED` in Backend domain (`backend.service-boundaries`, `backend.request-lifecycle`).
* **Stateless vs Stateful Design:** `FULLY_COVERED_AND_TESTED` (`backend.scalability`).
* **Amdahl's Law & Little's Law:** `ARCHITECTURAL_CONTEXT_REQUIRED` (Theoretical speedup ceilings and queue latency relations require workload input).

### Domain 2: Scalability & Capacity Planning
* **Horizontal vs Vertical Scaling:** `FULLY_COVERED_AND_TESTED` (`backend.scalability` verifies stateless process models).
* **Partitioning, Sharding & Workload Distribution:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Database router and shard key selection in configs).
* **Hot Partitions & Hot Keys:** `REQUIRES_RUNTIME_TELEMETRY` (Traffic distribution asymmetry cannot be inferred from code alone).
* **Admission Control & Autoscaling Stabilization:** `REQUIRES_CONFIG_EVIDENCE` (Kubernetes HPA, concurrency limits, Envoy admission control).

### Domain 3: Performance, Latency, Throughput & Bandwidth
* **Latency Percentiles (p50, p95, p99, p99.9) & Tail Latency:** `REQUIRES_RUNTIME_TELEMETRY` (Static code cannot measure production latency distributions).
* **Connection Pooling:** `FULLY_COVERED_AND_TESTED` (`performance.connection-pool`, `backend.connection-pooling`).
* **Batching & Request Coalescing:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Static detection of dataloader, batch queue, or singleflight patterns).
* **Streaming vs Complete Buffering:** `FULLY_COVERED_AND_TESTED` (`streaming.websockets`, `streaming.message-broker`).

### Domain 4: CAP Theorem & Distributed Consistency
* **CAP Theorem Interpretation & PACELC:** `ARCHITECTURAL_CONTEXT_REQUIRED` (Database selection implies defaults, but system-level partition behavior requires explicit design context).
* **Eventual vs Strong Consistency & Read-After-Write:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Replica read routing, quorum configuration).
* **Idempotency & Duplicate Operations:** `FULLY_COVERED_AND_TESTED` (`backend.idempotency`, `BE-IDEMP-01`).
* **Distributed Transactions & Sagas:** `PARTIALLY_COVERED` (Local transactions covered via `backend.transaction-boundaries`; distributed sagas require pattern detector).

### Domain 5: OSI Model, TCP/IP & Networking Fundamentals
* **L4 vs L7 Load Balancing & Boundaries:** `SPEC_ONLY` (`networking.load-balancer`, `networking.proxy`).
* **Socket Lifecycle, Deadlines & Timeouts:** `FULLY_COVERED_AND_TESTED` (`resilience.timeouts`, `backend.timeout-management`).
* **DNS Resolution, TTL & Caching:** `SPEC_ONLY` (`networking.dns`).
* **HTTP/1.1, HTTP/2, HTTP/3, QUIC & WebSockets:** `FULLY_COVERED_AND_TESTED` (`streaming.websockets`, `backend.api-architecture`).
* **TLS 1.2/1.3, mTLS & Certificate Validation:** `FULLY_COVERED_AND_TESTED` (`security.https`, `sdat/scanners/`).

### Domain 6: Proxies, Gateways, CDNs & Service Routing
* **Reverse Proxies & Ingress:** `FULLY_COVERED_AND_TESTED` (`networking.proxy`).
* **CDN & Edge Caching:** `FULLY_COVERED_AND_TESTED` (`performance.cdn`).
* **Header Forwarding (X-Forwarded-For, Forwarded):** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Proxy header trust configuration).
* **CORS & Routing Rules:** `FULLY_COVERED_AND_TESTED` (`security.cors`).

### Domain 7: Load Balancing & Traffic-Distribution Algorithms
* **Round Robin, Weighted RR, Least Connections, Power of Two Choices, Consistent Hashing:** `SPEC_ONLY` (`networking.load-balancer`).
* **Health Checks & Failed Target Removal:** `FULLY_COVERED_AND_TESTED` (`deployment.healthchecks`).
* **Real Traffic Skew & Fairness:** `REQUIRES_RUNTIME_TELEMETRY`.

### Domain 8: Consistent Hashing, Partitioning & Distributed Routing
* **Hash Rings & Virtual Nodes:** `SPEC_ONLY` (`foundation.consistent-hashing`).
* **Shard Keys & Partition Migration:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Database router models and partition metadata).

### Domain 9: Caching & Content Delivery
* **Cache-Aside, Write-Through, Write-Behind:** `FULLY_COVERED_AND_TESTED` (`foundation.caching`, `backend.caching`, `core.caching`).
* **Cache Stampede / Thundering Herd Prevention:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Cache get without singleflight lock or jitter).
* **Cache Hit Ratios & Memory Eviction:** `REQUIRES_RUNTIME_TELEMETRY`.

### Domain 10: Databases, Persistence & Storage Systems
* **ORM, Migrations, Indexing, Backups:** `FULLY_COVERED_AND_TESTED` (`data.orm`, `data.migrations`, `data.indexing`, `data.backup`).
* **Connection Pooling:** `FULLY_COVERED_AND_TESTED` (`backend.connection-pooling`).
* **N+1 Queries:** `PARTIALLY_COVERED` (ORM relation loading without join/prefetch).

### Domain 11: APIs, Service Communication & Distributed Workflows
* **REST & API Design:** `FULLY_COVERED_AND_TESTED` (`backend.api-architecture`).
* **Circuit Breakers, Retries, Exponential Backoff:** `FULLY_COVERED_AND_TESTED` (`resilience.circuit-breaker`, `resilience.retries`, `backend.retry-architecture`).
* **Idempotency Keys:** `FULLY_COVERED_AND_TESTED` (`backend.idempotency`).
* **Transactional Outbox & Inbox Patterns:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED`.

### Domain 12: Queues, Streaming & Asynchronous Processing
* **Message Brokers & Background Workers:** `FULLY_COVERED_AND_TESTED` (`streaming.message-broker`, `backend.background-jobs`, `backend.async-processing`).
* **Dead-Letter Queues:** `FULLY_COVERED_AND_TESTED` (`resilience.dead-letter`).
* **Consumer Lag & Backpressure:** `REQUIRES_RUNTIME_TELEMETRY`.

### Domain 13: Reliability, Resilience & Availability
* **Timeouts, Retries, Circuit Breakers:** `FULLY_COVERED_AND_TESTED` (`resilience.*`).
* **Health Checks:** `FULLY_COVERED_AND_TESTED` (`deployment.healthchecks`).
* **SLO, Error Budgets, RTO/RPO:** `ARCHITECTURAL_CONTEXT_REQUIRED` + `REQUIRES_RUNTIME_TELEMETRY`.

### Domain 14: Security & Trust Boundaries
* **Secrets Management, HTTPS, CORS, Headers, Sanitization:** `FULLY_COVERED_AND_TESTED` (`security.*`).
* **Authentication & Authorization (RBAC):** `FULLY_COVERED_AND_TESTED` (`backend.authentication`, `backend.authorization`).
* **SSRF, SQL Injection, CSRF:** `PARTIALLY_COVERED` (`security.sanitization`).

### Domain 15: Concurrency, Synchronization & Resource Management
* **Concurrency & Async Execution:** `FULLY_COVERED_AND_TESTED` (`backend.concurrency`, `backend.resource-lifecycle`).
* **Deadlocks, Race Conditions, Mutex Contention:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Unbounded thread pool creation, raw lock acquisition without timeout).

### Domain 16: Observability & Operational Diagnostics
* **Structured Logging, Metrics, Tracing:** `FULLY_COVERED_AND_TESTED` (`foundation.logging`, `observability.metrics`, `observability.tracing`).
* **Alerting & Paging:** `SPEC_ONLY` (`observability.alerting`).
* **High-Cardinality Telemetry & PII Leakage:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED`.

### Domain 17: Containers, Cloud Infrastructure & Deployment
* **Containers & Orchestration:** `FULLY_COVERED_AND_TESTED` (`deployment.containers`, `deployment.orchestration`).
* **Infrastructure as Code & CI/CD:** `FULLY_COVERED_AND_TESTED` (`deployment.iaac`, `deployment.ci-cd`).
* **Container Security (Non-Root) & Resource Limits:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Dockerfile / k8s resource requests).

### Domain 18: Application Architecture & Service Boundaries
* **Service Modularity & Request Lifecycle:** `FULLY_COVERED_AND_TESTED` (`backend.service-boundaries`, `backend.request-lifecycle`).
* **Hexagonal / DDD Boundaries:** `ARCHITECTURAL_CONTEXT_REQUIRED`.

### Domain 19: Data Integrity, Transfer & Efficient Algorithms
* **Checksums, Hashes, Pagination:** `PARTIALLY_COVERED` (`performance.pagination`).
* **Bloom Filters, Merkle Trees, Streaming Chunking:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED`.

### Domain 20: Multi-Tenancy, Data Governance & Privacy
* **PII Protection & Audit Logging:** `SPEC_ONLY` (`compliance.pii`, `compliance.audit-log`).
* **Tenant Isolation in Queries & Cache:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED`.

### Domain 21: Cost Efficiency & Resource Optimization
* **Resource Optimization & Waste Reduction:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED` (Unbounded query limits, missing cache TTLs).
* **Live Cloud Cost & Billing:** `REQUIRES_RUNTIME_TELEMETRY`.

### Domain 22: Protocol Evolution & Interoperability
* **Database Migrations:** `FULLY_COVERED_AND_TESTED` (`data.migrations`).
* **API Versioning & Backward Compatibility:** `DETECTION_POSSIBLE_NOT_IMPLEMENTED`.

### Domain 23: ML, NLP, Vector Search & AI-Serving Architecture
* **Numerical Correctness & Optimization Hygiene:** `FULLY_COVERED_AND_TESTED` (`ml.*`).
* **Tensor Contracts & Attention Masking:** `FULLY_COVERED_AND_TESTED` (`nlp.*`).
* **Model Serving, Vector Search & RAG Boundaries:** `SPEC_ONLY` (`ml.model-serving`, `ml.transformers`).

### Domain 24: Advanced Networking & Distributed Infrastructure
* **Service Mesh & Load Balancers:** `SPEC_ONLY` (`networking.service-mesh`, `networking.load-balancer`).
* **BGP, Anycast, Packet Loss:** `REQUIRES_CONFIG_EVIDENCE` / `REQUIRES_RUNTIME_TELEMETRY`.

---

## 4. Implementation Phasing Strategy

```mermaid
flowchart TD
    classDef verified fill:#1b4332,stroke:#40916c,stroke-width:2px,color:#d8f3dc;
    classDef batch1 fill:#1d4ed8,stroke:#3b82f6,stroke-width:2px,color:#eff6ff;
    classDef batch2 fill:#7c2d12,stroke:#f97316,stroke-width:2px,color:#fff7ed;
    classDef batch3 fill:#4c1d95,stroke:#8b5cf6,stroke-width:2px,color:#f5f3ff;

    V0["Existing Tested Capabilities<br/>(Backend, Frontend, ML, NLP, Signal Rules)"]:::verified

    B1["Batch 1: Core System Design & Foundations<br/>- Algorithmic Complexity & Quadratic Loops<br/>- Load Balancing Algorithm Configurations<br/>- CAP / PACELC & Consistency Declarations<br/>- TCP/DNS/HTTP Network Protocol Guardrails<br/>- Cache Stampede & Singleflight Guardrails"]:::batch1

    B2["Batch 2: Distributed Systems & Resilience<br/>- Consistent Hashing & Ring Distribution<br/>- Transactional Outbox & Saga Patterns<br/>- Concurrency Safety & Mutex Timeouts<br/>- Protocol Versioning & Deprecation<br/>- Distributed Idempotency Propagation"]:::batch2

    B3["Batch 3: Infrastructure, Security & AI Serving<br/>- Container Non-Root & Security Profiles<br/>- Kubernetes Requests/Limits & PDBs<br/>- Multi-Tenant Data Isolation<br/>- Vector Search & Inference Latency Budgets<br/>- Cost Optimization & Unbounded Limits"]:::batch3

    V0 --> B1
    B1 --> B2
    B2 --> B3
```
