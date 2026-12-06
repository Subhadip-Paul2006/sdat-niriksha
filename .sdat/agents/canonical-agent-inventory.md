# SDAT Canonical Agent Inventory

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा*) |
| **Authority** | Level 5 (.sdat/agents/) per SDAT_AI.md Authority Hierarchy |
| **Purpose** | Authoritative, source-linked inventory of all 58 canonical SDAT agents, distinguishing configuration, registration, executability, and pending lifecycle states. |
| **Scope** | Canonical inventory across 21 Foundation Agents and 37 Domain Agents in the SDAT AI Operating System. |
| **Authoritative Sources** | `sdat/swarm/registry.py`, `config/agents/*/scope.yaml`, `sdat/resources/config/swarm_agent_map.yaml`, `concepts/INDEX.yaml` |

---

## 1. Inventory Summary & Metrics

SDAT coordinates an explicit two-tier swarm of 58 canonical specialist auditors:

- **Total Canonical Agents:** 58
- **Tier 1 Foundation Agents:** 21 (`F-01`..`F-20`, `F-99`)
- **Tier 2 Domain Agents:** 37 across 8 functional domain prefixes (`D-`, `M-`, `N-`, `O-`, `P-`, `R-`, `S-`, `C-`)
- **Executable Agents with Active Runtime Engine (AVAILABLE):** 15
- **Configured Agents Pending Runtime Implementation (PENDING_IMPLEMENTATION):** 43
- **Silently Skipped or Unregistered Agents:** 0

### Agent Status Lifecycle Axioms
1. **No Silent Skipping:** Every configured agent is cataloged and tracked across its execution lifecycle (`CONFIGURED` → `AVAILABLE` / `PENDING_IMPLEMENTATION` → `DISPATCHED` → `EXECUTED` / `FAILED` / `UNSUPPORTED`).
2. **Workload-Driven Applicability:** Domain agents execute strictly when target repository classification matches required domain markers (`ProjectProfile`). Ineligible agents receive explicit `UNSUPPORTED` status reasons.
3. **Fallback Protection:** Unclaimed or orphaned concepts route deterministically to fallback agent `F-99`.

---

## 2. Master Canonical Inventory Table

| Agent ID | Agent Name | Category | Definition Source | Configuration Status | Runtime Registration | Executability | Documentation Mapping |
|:---:|---|:---:|---|:---:|:---:|:---:|---|
| <a id="f-01"></a>**F-01** | Foundation Architect | Foundation | `config/agents/F-01/scope.yaml` | Configured | Registered | Executable | [F-01](#f-01) |
| <a id="f-02"></a>**F-02** | Configuration Auditor | Foundation | `config/agents/F-02/scope.yaml` | Configured | Registered | Non-executable | [F-02](#f-02) |
| <a id="f-03"></a>**F-03** | Logging Architect | Foundation | `config/agents/F-03/scope.yaml` | Configured | Registered | Non-executable | [F-03](#f-03) |
| <a id="f-04"></a>**F-04** | Error Handling Specialist | Foundation | `config/agents/F-04/scope.yaml` | Configured | Registered | Non-executable | [F-04](#f-04) |
| <a id="f-05"></a>**F-05** | Validation Specialist | Foundation | `config/agents/F-05/scope.yaml` | Configured | Registered | Non-executable | [F-05](#f-05) |
| <a id="f-06"></a>**F-06** | Authentication Specialist | Foundation | `config/agents/F-06/scope.yaml` | Configured | Registered | Non-executable | [F-06](#f-06) |
| <a id="f-07"></a>**F-07** | Authorization Specialist | Foundation | `config/agents/F-07/scope.yaml` | Configured | Registered | Non-executable | [F-07](#f-07) |
| <a id="f-08"></a>**F-08** | Rate Limiting Specialist | Foundation | `config/agents/F-08/scope.yaml` | Configured | Registered | Non-executable | [F-08](#f-08) |
| <a id="f-09"></a>**F-09** | Security Auditor | Foundation | `config/agents/F-09/scope.yaml` | Configured | Registered | Non-executable | [F-09](#f-09) |
| <a id="f-10"></a>**F-10** | General System Design Specialist | Foundation | `sdat/swarm/registry.py` | Configured | Registered | Executable | [F-10](#f-10) |
| <a id="f-11"></a>**F-11** | DB Scaling Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-11](#f-11) |
| <a id="f-12"></a>**F-12** | Consistent Hashing Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-12](#f-12) |
| <a id="f-13"></a>**F-13** | Rate Limiting Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-13](#f-13) |
| <a id="f-14"></a>**F-14** | Load Balancers Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-14](#f-14) |
| <a id="f-15"></a>**F-15** | Proxies Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-15](#f-15) |
| <a id="f-16"></a>**F-16** | Protocols Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-16](#f-16) |
| <a id="f-17"></a>**F-17** | Client-Server Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-17](#f-17) |
| <a id="f-18"></a>**F-18** | Latency-Bandwidth Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-18](#f-18) |
| <a id="f-19"></a>**F-19** | Observability Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-19](#f-19) |
| <a id="f-20"></a>**F-20** | Security Fundamentals Agent | Foundation | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-20](#f-20) |
| <a id="f-99"></a>**F-99** | General Agent (Fallback) | Special | `sdat/resources/config/swarm_agent_map.yaml` | Configured | Registered | Non-executable | [F-99](#f-99) |
| <a id="d-01"></a>**D-01** | Backend Specialist | Domain | `config/agents/D-01/scope.yaml` | Configured | Registered | Executable | [D-01](#d-01) |
| <a id="d-10"></a>**D-10** | Data Architect | Domain | `config/agents/D-10/scope.yaml` | Configured | Registered | Executable | [D-10](#d-10) |
| <a id="d-11"></a>**D-11** | Migration Specialist | Domain | `config/agents/D-11/scope.yaml` | Configured | Registered | Executable | [D-11](#d-11) |
| <a id="d-12"></a>**D-12** | Query Performance Specialist | Domain | `config/agents/D-12/scope.yaml` | Configured | Registered | Executable | [D-12](#d-12) |
| <a id="d-13"></a>**D-13** | Backup & Recovery Specialist | Domain | `config/agents/D-13/scope.yaml` | Configured | Registered | Executable | [D-13](#d-13) |
| <a id="d-21"></a>**D-21** | Frontend Specialist | Domain | `config/agents/D-21/scope.yaml` | Configured | Registered | Executable | [D-21](#d-21) |
| <a id="d-22"></a>**D-22** | Orchestration Specialist | Domain | `config/agents/D-22/scope.yaml` | Configured | Registered | Executable | [D-22](#d-22) |
| <a id="d-23"></a>**D-23** | CI/CD Specialist | Domain | `config/agents/D-23/scope.yaml` | Configured | Registered | Executable | [D-23](#d-23) |
| <a id="d-24"></a>**D-24** | IaC Specialist | Domain | `config/agents/D-24/scope.yaml` | Configured | Registered | Executable | [D-24](#d-24) |
| <a id="d-25"></a>**D-25** | Health Check Specialist | Domain | `config/agents/D-25/scope.yaml` | Configured | Registered | Executable | [D-25](#d-25) |
| <a id="d-41"></a>**D-41** | Web3 Specialist | Domain | `sdat/swarm/registry.py` | Configured | Registered | Executable | [D-41](#d-41) |
| <a id="m-35"></a>**M-35** | NLP Specialist | Domain | `config/agents/M-35/scope.yaml` | Configured | Registered | Executable | [M-35](#m-35) |
| <a id="m-36"></a>**M-36** | MLOps Specialist | Domain | `config/agents/M-36/scope.yaml` | Configured | Registered | Executable | [M-36](#m-36) |
| <a id="m-37"></a>**M-37** | Model Serving Specialist | Domain | `config/agents/M-37/scope.yaml` | Configured | Registered | Non-executable | [M-37](#m-37) |
| <a id="m-38"></a>**M-38** | Feature Store Specialist | Domain | `config/agents/M-38/scope.yaml` | Configured | Registered | Non-executable | [M-38](#m-38) |
| <a id="n-39"></a>**N-39** | Proxy Specialist | Domain | `config/agents/N-39/scope.yaml` | Configured | Registered | Non-executable | [N-39](#n-39) |
| <a id="n-40"></a>**N-40** | Load Balancer Specialist | Domain | `config/agents/N-40/scope.yaml` | Configured | Registered | Non-executable | [N-40](#n-40) |
| <a id="n-41"></a>**N-41** | Service Mesh Specialist | Domain | `config/agents/N-41/scope.yaml` | Configured | Registered | Non-executable | [N-41](#n-41) |
| <a id="n-42"></a>**N-42** | DNS Specialist | Domain | `config/agents/N-42/scope.yaml` | Configured | Registered | Non-executable | [N-42](#n-42) |
| <a id="o-14"></a>**O-14** | Metrics Specialist | Domain | `config/agents/O-14/scope.yaml` | Configured | Registered | Non-executable | [O-14](#o-14) |
| <a id="o-15"></a>**O-15** | Tracing Specialist | Domain | `config/agents/O-15/scope.yaml` | Configured | Registered | Non-executable | [O-15](#o-15) |
| <a id="o-16"></a>**O-16** | Alerting Specialist | Domain | `config/agents/O-16/scope.yaml` | Configured | Registered | Non-executable | [O-16](#o-16) |
| <a id="p-26"></a>**P-26** | Connection Pool Specialist | Domain | `config/agents/P-26/scope.yaml` | Configured | Registered | Non-executable | [P-26](#p-26) |
| <a id="p-27"></a>**P-27** | Async Performance Specialist | Domain | `config/agents/P-27/scope.yaml` | Configured | Registered | Non-executable | [P-27](#p-27) |
| <a id="p-28"></a>**P-28** | Pagination Specialist | Domain | `config/agents/P-28/scope.yaml` | Configured | Registered | Non-executable | [P-28](#p-28) |
| <a id="p-29"></a>**P-29** | CDN & Edge Specialist | Domain | `config/agents/P-29/scope.yaml` | Configured | Registered | Non-executable | [P-29](#p-29) |
| <a id="r-17"></a>**R-17** | Circuit Breaker Specialist | Domain | `config/agents/R-17/scope.yaml` | Configured | Registered | Non-executable | [R-17](#r-17) |
| <a id="r-18"></a>**R-18** | Retry Strategy Specialist | Domain | `config/agents/R-18/scope.yaml` | Configured | Registered | Non-executable | [R-18](#r-18) |
| <a id="r-19"></a>**R-19** | Timeout Specialist | Domain | `config/agents/R-19/scope.yaml` | Configured | Registered | Non-executable | [R-19](#r-19) |
| <a id="r-20"></a>**R-20** | DLQ Specialist | Domain | `config/agents/R-20/scope.yaml` | Configured | Registered | Non-executable | [R-20](#r-20) |
| <a id="s-30"></a>**S-30** | Message Broker Specialist | Domain | `config/agents/S-30/scope.yaml` | Configured | Registered | Non-executable | [S-30](#s-30) |
| <a id="s-31"></a>**S-31** | WebSocket Specialist | Domain | `config/agents/S-31/scope.yaml` | Configured | Registered | Non-executable | [S-31](#s-31) |
| <a id="s-32"></a>**S-32** | Event Streaming Specialist | Domain | `config/agents/S-32/scope.yaml` | Configured | Registered | Non-executable | [S-32](#s-32) |
| <a id="s-33"></a>**S-33** | WebRTC Specialist | Domain | `config/agents/S-33/scope.yaml` | Configured | Registered | Non-executable | [S-33](#s-33) |
| <a id="s-34"></a>**S-34** | Live Streaming Specialist | Domain | `config/agents/S-34/scope.yaml` | Configured | Registered | Non-executable | [S-34](#s-34) |
| <a id="c-43"></a>**C-43** | PII Specialist | Domain | `config/agents/C-43/scope.yaml` | Configured | Registered | Non-executable | [C-43](#c-43) |
| <a id="c-44"></a>**C-44** | Audit Log Specialist | Domain | `config/agents/C-44/scope.yaml` | Configured | Registered | Non-executable | [C-44](#c-44) |

---

## 3. Tier 1: Foundation Swarm Detail (21 Agents)

### Universal Coverage
Foundation agents audit universal system-design principles applicable to all software repositories regardless of programming language or business domain.

- **F-01 (Foundation Architect):** Executable runtime factory (`sdat.swarm.agents.foundation.FoundationAgent`). Evaluates 15 core concepts including `foundation.caching`, `foundation.hld`, `foundation.lld`, `foundation.client-server`, `foundation.connection-pooling`, `foundation.cap-consistency`, etc.
- **F-10 (General System Design Specialist):** Executable runtime factory (`sdat.swarm.agents.knowledge_pack.KnowledgePackAgent` with `GeneralSystemDesignKnowledgePack`). Evaluates algorithmic complexity and load-balancing algorithms.
- **F-02 through F-09:** Declaratively configured in `config/agents/` with comprehensive `scope.yaml` definitions (Configuration, Logging, Error Handling, Validation, Authentication, Authorization, Rate Limiting, Security Auditor). Tracked as `PENDING_IMPLEMENTATION`.
- **F-11 through F-20:** Declaratively mapped in `sdat/resources/config/swarm_agent_map.yaml` (DB Scaling, Consistent Hashing, Rate Limiting, Load Balancers, Proxies, Protocols, Client-Server, Latency-Bandwidth, Observability, Security Fundamentals). Tracked as `PENDING_IMPLEMENTATION`.
- **F-99 (General Agent / Fallback):** Special catch-all auditor. Evaluates orphaned concepts or timed-out evaluations. Tracked as `PENDING_IMPLEMENTATION`.

---

## 4. Tier 2: Domain Swarm Detail (37 Agents)

### Workload-Driven Activation
Domain agents are dispatched selectively based on `ProjectProfile` evidence facts.

1. **Backend & API Architecture (2 Agents):**
   - `D-01` (Backend Specialist): Executable (`sdat.backend.agent.BackendAgent`). Evaluates 25 backend concepts (`backend.api-architecture`, `backend.resilience`, `backend.request-lifecycle`, etc.).
   - `D-21` (Frontend Specialist): Executable (`sdat.frontend.agent.FrontendAgent`). Evaluates 16 frontend concepts (`frontend.rendering`, `frontend.state-management`, etc.).
2. **Database & Data Architecture (4 Agents):**
   - `D-10` (Data Architect): Executable (`DataArchitectAgent`). Concepts: `data.orm`.
   - `D-11` (Migration Specialist): Executable (`MigrationSpecialistAgent`). Concepts: `data.migrations`.
   - `D-12` (Query Performance Specialist): Executable (`QueryPerformanceSpecialistAgent`). Concepts: `data.indexing`.
   - `D-13` (Backup & Recovery Specialist): Executable (`BackupRecoverySpecialistAgent`). Concepts: `data.backup`.
3. **DevOps & Infrastructure (4 Agents):**
   - `D-22` (Orchestration Specialist): Executable (`OrchestrationSpecialistAgent`). Concepts: `deployment.containers`, `deployment.orchestration`.
   - `D-23` (CI/CD Specialist): Executable (`CICDSpecialistAgent`). Concepts: `deployment.ci-cd`.
   - `D-24` (IaC Specialist): Executable (`IaCSpecialistAgent`). Concepts: `deployment.iaac`.
   - `D-25` (Health Check Specialist): Executable (`HealthCheckSpecialistAgent`). Concepts: `deployment.healthchecks`.
4. **Web3 & Blockchain (1 Agent):**
   - `D-41` (Web3 Specialist): Executable (`Web3SpecialistAgent`). Concepts: `web3.key-management`, `web3.rpc-retry`, `web3.transaction-lifecycle`.
5. **Machine Learning & NLP (4 Agents):**
   - `M-35` (NLP Specialist): Executable (`NLPKnowledgePack`). Concepts: tensor contracts, attention masking, tokenization budget.
   - `M-36` (MLOps Specialist): Executable (`MLKnowledgePack`). Concepts: mathematical correctness, optimization hygiene, serialization safety.
   - `M-37` (Model Serving Specialist): Pending (`config/agents/M-37/scope.yaml`).
   - `M-38` (Feature Store Specialist): Pending (`config/agents/M-38/scope.yaml`).
6. **Networking & Traffic (4 Agents):**
   - `N-39` (Proxy), `N-40` (Load Balancer), `N-41` (Service Mesh), `N-42` (DNS). All pending (`config/agents/N-*/scope.yaml`).
7. **Observability & Telemetry (3 Agents):**
   - `O-14` (Metrics), `O-15` (Tracing), `O-16` (Alerting). All pending (`config/agents/O-*/scope.yaml`).
8. **Performance Optimization (4 Agents):**
   - `P-26` (Connection Pool), `P-27` (Async), `P-28` (Pagination), `P-29` (CDN & Edge). All pending (`config/agents/P-*/scope.yaml`).
9. **Resilience & Fault Tolerance (4 Agents):**
   - `R-17` (Circuit Breaker), `R-18` (Retries), `R-19` (Timeouts), `R-20` (DLQ). All pending (`config/agents/R-*/scope.yaml`).
10. **Streaming & Messaging (5 Agents):**
    - `S-30` (Message Broker), `S-31` (WebSockets), `S-32` (Event Streaming), `S-33` (WebRTC), `S-34` (Live Streaming). All pending (`config/agents/S-*/scope.yaml`).
11. **Compliance & Audit (2 Agents):**
    - `C-43` (PII Specialist), `C-44` (Audit Log Specialist). All pending (`config/agents/C-*/scope.yaml`).

---

## 5. Verification & Traceability Commands

To independently verify the canonical inventory against live runtime state:

```bash
# 1. Inspect live registry summary
python -c "from sdat.swarm.registry import get_default_agent_registry; reg = get_default_agent_registry(); print(reg.get_status_summary())"

# 2. Run Tier 1 and Tier 4 E2E verification
python tests/e2e_runner.py --milestone 4 --verbose

# 3. Verify agent registry unit & integration tests
pytest tests/swarm/test_agent_registry.py tests/swarm/test_agent_configuration_integrity.py -v
```
