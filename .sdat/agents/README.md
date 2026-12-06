# SDAT Agent Catalog — `.sdat/agents/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Canonical documentation of all 58 configured SDAT agents, with authoritative traceability to `sdat/swarm/registry.py`, `sdat/resources/config/agents/`, and `sdat/resources/config/swarm_agent_map.yaml`. |
| **Primary Responsibility** | Provide a single queryable reference for every agent's ID, tier, category, runtime status, owned concepts, definition source, and dispatch conditions. |
| **Intended Consumers** | Extension architects, pipeline integrators, audit engineers, and documentation generators. |
| **Scope** | All agents discoverable through `AgentRegistry._discover_configured_agents()` across three discovery paths: filesystem (`agents_dir`), built-in factories (`_FACTORY_METADATA`), and swarm agent map (`swarm_agent_map.yaml`). Detailed source-linked 8-column inventory is available in [`canonical-agent-inventory.md`](canonical-agent-inventory.md). |
| **Source References** | `sdat/swarm/registry.py` (lines 1–970), `sdat/resources/config/agents/*/scope.yaml`, `sdat/resources/config/swarm_agent_map.yaml`, `sdat/events.py` (AgentStartEvent, AgentCompleteEvent, AgentFailureEvent). |

---

## 1. Architecture Overview

SDAT's agent system is a **two-tier swarm** executing against a canonical knowledge base:

```
AgentRegistry (sdat/swarm/registry.py)
├── Tier 1 — Foundation Agents (F-xx)
│   Always-on; evaluate cross-cutting system design concepts for every project
│   Source: swarm_agent_map.yaml → foundation section
│   Runtime: F-01 and F-10 have runtime factories (AVAILABLE); F-02..F-09, F-11..F-20, and F-99 are PENDING_IMPLEMENTATION
│
├── Tier 2 — Domain Agents (D-xx, M-xx, O-xx, P-xx, R-xx, S-xx, N-xx, C-xx)
│   Classification-driven; dispatched only when workload evidence matches
│   Source: agents_dir scope.yaml + swarm_agent_map.yaml + built_in factories
│
└── AgentRegistrySummary
    Tracks: CONFIGURED → AVAILABLE/PENDING_IMPLEMENTATION
                       → DISPATCHED → EXECUTED / FAILED
                       └→ UNSUPPORTED (workload mismatch)
```

### Agent Lifecycle States (`AgentImplementationStatus` enum)

| State | Meaning |
|:---|:---|
| `CONFIGURED` | Declared in config/map; not yet classified |
| `AVAILABLE` | Has runtime factory; ready for dispatch |
| `PENDING_IMPLEMENTATION` | Declared in config/map but no runtime factory yet |
| `UNSUPPORTED` | Has factory but ineligible for current project workload |
| `DISPATCHED` | Selected, instantiated, submitted to swarm worker pool |
| `EXECUTED` | Completed successfully, returned decisions |
| `FAILED` | Isolated runtime failure during swarm execution |

---

## 2. Complete Agent Registry (58 Agents)

### Tier 1 — Foundation Agents

Foundation agents run on **every project**, regardless of workload classification. They evaluate cross-cutting architectural patterns that apply universally.

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Definition Source |
|:---:|:---|:---:|:---:|:---|:---:|
| **F-01** | Foundation Architect | foundation | `AVAILABLE` | `foundation.caching`, `foundation.hld`, `foundation.lld`, `foundation.client-server`, `foundation.protocols`, `foundation.proxies`, `foundation.load-balancers`, `foundation.message-queues`, `foundation.db-scaling`, `foundation.connection-pooling`, `foundation.consistent-hashing`, `foundation.cap-consistency`, `foundation.latency-bandwidth`, `foundation.idempotency`, `foundation.fault-tolerance` | `built_in` + `agents_dir` |
| **F-02** | Configuration Auditor | foundation | `PENDING_IMPLEMENTATION` | `foundation.config`, `foundation.hld` | `agents_dir` |
| **F-03** | Logging Architect | foundation | `PENDING_IMPLEMENTATION` | `foundation.logging` | `agents_dir` |
| **F-04** | Error Handling Specialist | foundation | `PENDING_IMPLEMENTATION` | `foundation.error-handling` | `agents_dir` |
| **F-05** | Validation Specialist | foundation | `PENDING_IMPLEMENTATION` | `foundation.validation` | `agents_dir` |
| **F-06** | Authentication Specialist | foundation | `PENDING_IMPLEMENTATION` | `foundation.auth` | `agents_dir` |
| **F-07** | Authorization Specialist | foundation | `PENDING_IMPLEMENTATION` | `foundation.authorization` | `agents_dir` |
| **F-08** | Rate Limiting Specialist | foundation | `PENDING_IMPLEMENTATION` | `foundation.rate-limiting` | `agents_dir` |
| **F-09** | Security Auditor | security | `PENDING_IMPLEMENTATION` | `security.https`, `security.headers`, `security.sanitization`, `security.secrets-management`, `security.dependency-scan`, `security.cors` | `agents_dir` |
| **F-10** | General System Design Specialist | core | `AVAILABLE` | `core.algo-complexity`, `networking.load-balancing-algorithms` | `built_in` + `agent_map` |
| **F-11** | DB Scaling Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.db-scaling` | `agent_map` |
| **F-12** | Consistent Hashing Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.consistent-hashing` | `agent_map` |
| **F-13** | Rate Limiting Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.rate-limiting` | `agent_map` |
| **F-14** | Load Balancers Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.load-balancers` | `agent_map` |
| **F-15** | Proxies Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.proxies` | `agent_map` |
| **F-16** | Protocols Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.protocols` | `agent_map` |
| **F-17** | Client-Server Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.client-server` | `agent_map` |
| **F-18** | Latency-Bandwidth Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.latency-bandwidth` | `agent_map` |
| **F-19** | Observability Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.observability` | `agent_map` |
| **F-20** | Security Fundamentals Agent | foundation | `PENDING_IMPLEMENTATION` | `foundation.security-fundamentals` | `agent_map` |
| **F-99** | General Agent (Fallback) | foundation | `PENDING_IMPLEMENTATION` | *(any unclaimed concept)* | `agent_map` |

### Tier 2 — Domain Agents

Domain agents are dispatched **only when workload classification evidence matches**. Each agent is marked UNSUPPORTED for incompatible project types.

#### Backend & Frontend

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **D-01** | Backend Specialist | backend | `AVAILABLE` | `backend.api-architecture`, `backend.request-lifecycle`, `backend.service-boundaries`, `backend.authentication`, `backend.authorization`, `backend.input-validation`, `backend.error-handling`, `backend.timeout-management`, `backend.retry-architecture`, `backend.idempotency`, `backend.rate-limiting`, `backend.caching`, `backend.async-processing`, `backend.background-jobs`, `backend.database-interaction`, `backend.connection-pooling`, `backend.external-service-integration`, `backend.transaction-boundaries`, `backend.concurrency`, `backend.resource-lifecycle`, `backend.observability`, `backend.security`, `backend.performance`, `backend.scalability`, `backend.resilience` | `is_backend_workload` |
| **D-21** | Frontend Specialist | frontend | `AVAILABLE` | `frontend.rendering`, `frontend.routing`, `frontend.loading`, `frontend.runtime-performance`, `frontend.component-architecture`, `frontend.responsive-design`, `frontend.assets`, `frontend.state-management`, `frontend.data-fetching`, `frontend.caching`, `frontend.error-handling`, `frontend.accessibility`, `frontend.security`, `frontend.network-api`, `frontend.perceived-latency`, `frontend.web3` | `is_frontend_workload` OR `has_frontend_evidence` |

#### Database

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **D-10** | Data Architect | data | `AVAILABLE` | `data.orm` | `has_database_evidence` OR `is_backend_workload` |
| **D-11** | Migration Specialist | data | `AVAILABLE` | `data.migrations` | `has_database_evidence` OR `is_backend_workload` |
| **D-12** | Query Performance Specialist | data | `AVAILABLE` | `data.indexing` | `has_database_evidence` OR `is_backend_workload` |
| **D-13** | Backup & Recovery Specialist | data | `AVAILABLE` | `data.backup` | `has_database_evidence` OR `is_backend_workload` |

#### DevOps & Deployment

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **D-22** | Orchestration Specialist | deployment | `AVAILABLE` | `deployment.containers`, `deployment.orchestration` | `has_devops_evidence` OR `is_backend_workload` |
| **D-23** | CI/CD Specialist | deployment | `AVAILABLE` | `deployment.ci-cd` | `has_devops_evidence` OR `is_backend_workload` |
| **D-24** | IaC Specialist | deployment | `AVAILABLE` | `deployment.iaac` | `has_devops_evidence` OR `is_backend_workload` |
| **D-25** | Health Check Specialist | deployment | `AVAILABLE` | `deployment.healthchecks` | `has_devops_evidence` OR `is_backend_workload` |

#### Web3 / Blockchain

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **D-41** | Web3 Specialist | web3 | `AVAILABLE` | `web3.key-management`, `web3.rpc-retry`, `web3.transaction-lifecycle` | `has_web3_evidence` OR `primary_type` ∈ {`blockchain`, `web3`, `blockchain-web3`} |

#### ML / NLP

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **M-35** | NLP Specialist | ml-ai | `AVAILABLE` | `nlp.tensor-contracts`, `nlp.attention-masking`, `nlp.tokenization-pipeline`, `nlp.sequence-budget` | `has_ml_evidence` OR `primary_type` ∈ {`ml-pipeline`, `ml-serving`, `nlp`} |
| **M-36** | MLOps Specialist | ml-ai | `AVAILABLE` | `ml.mathematical-correctness`, `ml.optimization-hygiene`, `ml.serialization-safety` | `has_ml_evidence` OR `primary_type` ∈ {`ml-pipeline`, `ml-serving`, `nlp`} |
| **M-37** | Model Serving Specialist | ml-ai | `PENDING_IMPLEMENTATION` | `ml.model-serving` | `has_ml_evidence` |
| **M-38** | Feature Store Specialist | ml-ai | `PENDING_IMPLEMENTATION` | `ml.feature-store` | `has_ml_evidence` |

#### Networking

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **N-39** | Proxy Specialist | networking | `PENDING_IMPLEMENTATION` | `networking.proxy` | `applicable_agents` match |
| **N-40** | Load Balancer Specialist | networking | `PENDING_IMPLEMENTATION` | `networking.load-balancer` | `applicable_agents` match |
| **N-41** | Service Mesh Specialist | networking | `PENDING_IMPLEMENTATION` | `networking.service-mesh` | `applicable_agents` match |
| **N-42** | DNS Specialist | networking | `PENDING_IMPLEMENTATION` | `networking.dns` | `applicable_agents` match |

#### Observability

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **O-14** | Metrics Specialist | observability | `PENDING_IMPLEMENTATION` | `observability.metrics` | `applicable_agents` match |
| **O-15** | Tracing Specialist | observability | `PENDING_IMPLEMENTATION` | `observability.tracing` | `applicable_agents` match |
| **O-16** | Alerting Specialist | observability | `PENDING_IMPLEMENTATION` | `observability.alerting` | `applicable_agents` match |

#### Performance

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **P-26** | Connection Pool Specialist | performance | `PENDING_IMPLEMENTATION` | `performance.connection-pool` | `applicable_agents` match |
| **P-27** | Async Performance Specialist | performance | `PENDING_IMPLEMENTATION` | `performance.async` | `applicable_agents` match |
| **P-28** | Pagination Specialist | performance | `PENDING_IMPLEMENTATION` | `performance.pagination` | `applicable_agents` match |
| **P-29** | CDN & Edge Specialist | performance | `PENDING_IMPLEMENTATION` | `performance.cdn` | `applicable_agents` match |

#### Resilience

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **R-17** | Circuit Breaker Specialist | resilience | `PENDING_IMPLEMENTATION` | `resilience.circuit-breaker` | `applicable_agents` match |
| **R-18** | Retry Strategy Specialist | resilience | `PENDING_IMPLEMENTATION` | `resilience.retries` | `applicable_agents` match |
| **R-19** | Timeout Specialist | resilience | `PENDING_IMPLEMENTATION` | `resilience.timeouts` | `applicable_agents` match |
| **R-20** | DLQ Specialist | resilience | `PENDING_IMPLEMENTATION` | `resilience.dead-letter` | `applicable_agents` match |

#### Streaming

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **S-30** | Message Broker Specialist | streaming | `PENDING_IMPLEMENTATION` | `streaming.message-broker` | `applicable_agents` match |
| **S-31** | WebSocket Specialist | streaming | `PENDING_IMPLEMENTATION` | `streaming.websockets` | `applicable_agents` match |
| **S-32** | Event Streaming Specialist | streaming | `PENDING_IMPLEMENTATION` | `streaming.event-streaming` | `applicable_agents` match |
| **S-33** | WebRTC Specialist | streaming | `PENDING_IMPLEMENTATION` | `streaming.webrtc` | `applicable_agents` match |
| **S-34** | Live Streaming Specialist | streaming | `PENDING_IMPLEMENTATION` | `streaming.live-streaming` | `applicable_agents` match |

#### Compliance

| Agent ID | Name | Category | Runtime Status | Concepts Owned | Activation Condition |
|:---:|:---|:---:|:---:|:---|:---|
| **C-43** | PII Specialist | compliance | `PENDING_IMPLEMENTATION` | `compliance.pii` | `applicable_agents` match |
| **C-44** | Audit Log Specialist | compliance | `PENDING_IMPLEMENTATION` | `compliance.audit-log` | `applicable_agents` match |

---

## 3. Registry Count Summary

| Metric | Count |
|:---|:---:|
| Total configured agents | **58** |
| Agents with runtime factory (AVAILABLE) | **15** |
| Agents pending implementation | **43** |
| Foundation tier agents | **21** (F-01..F-20, F-99) |
| Domain tier agents | **37** |

> **Note:** "AVAILABLE" vs "PENDING_IMPLEMENTATION" is the runtime status at startup. During an audit, additional state transitions occur: DISPATCHED → EXECUTED or FAILED, and workload-ineligible AVAILABLE agents become UNSUPPORTED.

---

## 4. Agent Dispatch Logic

The `AgentRegistry.resolve_dispatch_plan()` method (`sdat/swarm/registry.py` lines 498–871) governs dispatch:

1. **Foundation agents** (F-xx) are dispatched for all projects when they have an `AVAILABLE` factory and are present in the configured `foundation_agents` set.
2. **Domain agents** are dispatched only if:
   - The agent has an `AVAILABLE` factory, AND
   - The `ProjectProfile` workload classification matches the agent's domain, AND
   - Direct evidence signals corroborate the classification (e.g., `has_database_evidence`, `has_frontend_evidence`).
3. Any agent with no factory is marked `PENDING_IMPLEMENTATION` — it is cataloged and reported, never silently skipped.
4. Workload-ineligible agents are marked `UNSUPPORTED` with an explicit reason string surfaced in the audit report.

---

## 5. Adding a New Agent

To add a new agent to the SDAT registry:

1. Create `sdat/resources/config/agents/<AGENT-ID>/scope.yaml` with required fields: `agent_id`, `name`, `category`, `description`, `scanner_signals`, `output.concepts_owned`.
2. Add the agent to `sdat/resources/config/swarm_agent_map.yaml` under `foundation` or `domain`.
3. Implement the runtime factory in the appropriate `sdat/swarm/agents/` module.
4. Register the factory in `AgentRegistry._load_registered_factories()`.
5. Add `_FACTORY_METADATA` entry for the new agent.
6. Update `AgentRegistry._discover_configured_agents()` dispatch conditions if needed.
7. Add tests in `tests/`.

---

## 6. Related Documentation

- [`canonical-agent-inventory.md`](canonical-agent-inventory.md) — Comprehensive 8-column canonical inventory of all 58 agents with definition sources, status, and executability.
- [`../swarm/coordination-protocol.md`](../swarm/coordination-protocol.md) — Swarm coordination and worker pool management.
- [`../swarm/merger-resolution.md`](../swarm/merger-resolution.md) — Decision deduplication and conflict resolution.
- [`../subagents/`](../subagents/) — Delegation policy specifications.
- [`../context/system-architecture.md`](../context/system-architecture.md) — End-to-end system architecture.
- `sdat/swarm/registry.py` — Source of truth for all agent lifecycle management.
