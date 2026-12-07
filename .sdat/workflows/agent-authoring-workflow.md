# Swarm Agent Authoring Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Comprehensive step-by-step developer guide for designing, implementing, configuring, registering, and validating new Foundation and Domain specialist agents within the SDAT two-tier swarm architecture. |
| **Scope** | `sdat/swarm/registry.py::AgentRegistry`, `sdat/swarm/models.py`, `AGENTS.md`, and agent directory layout. |
| **Intended Consumers** | Swarm agent authors, system design researchers, domain specialists, and SDAT core contributors. |
| **Source References** | `sdat/swarm/registry.py` (lines 1–620), `AGENTS.md` (Version 2.0.0), `sdat/models.py`, `.sdat/agents/README.md`. |
| **Relationships** | Coordinates with [`../agents/README.md`](../agents/README.md), [`concept-authoring-workflow.md`](concept-authoring-workflow.md), and [`../templates/agent-output-contract.json`](../templates/agent-output-contract.json). |

---

## 1. Executive Summary & Architectural Contract

SDAT uses a two-tier swarm architecture of specialist agents to evaluate repository codebases against system design concepts. Agents receive structured project context (languages, frameworks, Common Evidence Model facts) and evaluate only concepts they explicitly own.

The agent ecosystem consists of two operational tiers:
- **Tier 1 (Foundation Agents):** Identifiers `F-01` through `F-20` (plus general fallback `F-99`). Always active regardless of repository classification.
- **Tier 2 (Domain Agents):** Identifiers `D-01` through `D-37`. Activated conditionally based on deterministic workload classification (e.g. `backend-web`, `blockchain-web3`, `ml-pipeline`, `distributed-systems`).

Every agent operates under an immutable contract defined in `AGENTS.md`:
1. **Concept Ownership:** An agent audits only concepts assigned to it in its metadata and KnowledgePack binding.
2. **Behavioral Evidence Requirement:** Decisions marked `implemented` or `misconfigured` must cite concrete structural facts (file, line range, snippet).
3. **No Hallucinations:** Paths cited must exist in the target repository.
4. **Authoritative Determinism:** AI-enhanced commentary can explain findings but never modifies or invents factual evidence.

---

## 2. Step-by-Step Agent Authoring Workflow

```mermaid
flowchart TD
    STEP1["Step 1: Determine Tier, Agent ID & Owned Concepts"] --> STEP2["Step 2: Initialize Agent Directory Structure"]
    STEP2 --> STEP3["Step 3: Author Agent Metadata (agent.yaml)"]
    STEP3 --> STEP4["Step 4: Author Agent Prompt (agent.md)"]
    STEP4 --> STEP5["Step 5: Register in AgentRegistry (sdat/swarm/registry.py)"]
    STEP5 --> STEP6["Step 6: Construct Test Fixtures & Unit Tests"]
    STEP6 --> STEP7["Step 7: Run Regression Verification & Pytest Suite"]
```

### Step 1: Determine Tier, Agent ID, and Owned Concepts

1. Review existing agent allocations in `.sdat/agents/README.md` and `sdat/swarm/registry.py` to prevent identifier collisions.
2. Select appropriate tier:
   - Use `F-XX` if the concept represents a universal architectural principle (caching, circuit breaker, rate limiting, authentication, logging).
   - Use `D-XX` if the concept applies to specific workloads (e.g. consensus algorithms, GPU memory allocation, GraphQL schema federation).
3. Verify that the concepts owned by the new agent are formally declared in the Knowledge Base (`concepts/` or `sdat/resources/concepts/`).

### Step 2: Initialize Agent Directory Structure

Each agent resides in a self-contained directory named after its canonical convention (`<tier><id>_<name>_agent`):

```
sdat/resources/config/agents/d38_event_streaming_agent/
├── agent.yaml           # Structured metadata and activation criteria
├── agent.md             # System prompt and evaluation instructions
├── README.md            # Architectural scope, philosophy, and concept inventory
└── tests/
    ├── test_agent.py    # Unit tests verifying decision outputs
    └── test_fixtures/   # Minimal code fixtures (positive, negative, misconfigured)
```

### Step 3: Author Agent Metadata (`agent.yaml`)

The `agent.yaml` file defines the declarative metadata loaded by SDAT at startup:

```yaml
id: D-38
name: event_streaming_agent
tier: 2                          # 1 = foundation (always-on), 2 = domain (classification-driven)
concept_category: streaming
concepts_owned:
  - streaming.kafka-partitioning
  - streaming.consumer-group-rebalance
  - streaming.idempotent-producer
description: Audits distributed event streaming architectures, partition keys, consumer groups, and backpressure.
languages:
  - python
  - typescript
  - java
  - go
frameworks:
  - kafka
  - pulsar
  - rabbitmq
always_on: false
```

### Step 4: Author Agent Prompt (`agent.md`)

The `agent.md` file contains the complete system prompt governing agent evaluation. The prompt must:
1. Declare role, scope, and owned concepts.
2. Instruct the agent to process `evidence_facts` structurally (call targets, AST scopes, config values).
3. Specify positive presence signals, negative absence indicators, and architectural smells.
4. Enforce strict JSON output matching the `Decision` contract schema:

```json
{
  "agent_id": "D-38",
  "agent_name": "event_streaming_agent",
  "run_id": "audit-run-example",
  "target_root": "/path/to/project",
  "concepts_evaluated": 1,
  "decisions": [
    {
      "concept_id": "streaming.idempotent-producer",
      "concept_name": "idempotent-producer",
      "status": "implemented",
      "confidence": 0.95,
      "priority": "info",
      "evidence": [
        {
          "file": "src/producer.py",
          "line": 42,
          "snippet": "KafkaProducer(enable_idempotence=True, acks='all')",
          "note": "Idempotent producer enabled with full cluster acknowledgment"
        }
      ],
      "misconfiguration": null,
      "gaps": [],
      "recommendation": null
    }
  ]
}
```

### Step 5: Register Agent in Swarm Registry

Every agent must be formally registered in `sdat/swarm/registry.py` within `get_default_agent_registry()`. This ensures the orchestrator recognizes the agent, resolves its lifecycle state, and includes it in dispatch planning.

Add the agent descriptor:

```python
# In sdat/swarm/registry.py:
registry.register(
    AgentDescriptor(
        agent_id="D-38",
        name="event_streaming_agent",
        tier="domain",
        category="streaming",
        concepts_owned=(
            "streaming.kafka-partitioning",
            "streaming.consumer-group-rebalance",
            "streaming.idempotent-producer",
        ),
        languages=("python", "typescript", "java", "go"),
        always_on=False,
        lifecycle_status=AgentLifecycleStatus.AVAILABLE,
    )
)
```

Update the corresponding mapping in `sdat/resources/config/swarm_agent_map.yaml` and catalog documentation in `.sdat/agents/README.md`.

### Step 6: Construct Test Fixtures & Unit Tests

Create three deterministic test fixture scenarios under `tests/test_fixtures/`:
1. `implemented/`: Codebase implementing the concept correctly with all required configurations.
2. `missing/`: Codebase completely lacking the pattern or library.
3. `misconfigured/`: Codebase containing the library but omitting critical parameters (e.g. producer without idempotence or partition key).

Write assertions in `test_agent.py`:
- Assert `status == "implemented"` yields `len(evidence) >= 1`.
- Assert `status == "missing"` yields non-null `recommendation` and non-empty `gaps`.
- Assert `status == "misconfigured"` yields non-null `misconfiguration`.
- Assert `0.0 <= confidence <= 1.0`.

### Step 7: Run Regression Verification

Verify that the new agent conforms to repository testing standards and does not disrupt isolation:

```bash
# 1. Run unit test for the specific agent
pytest sdat/resources/config/agents/d38_event_streaming_agent/tests/test_agent.py -v

# 2. Verify that pytest collection baseline remains intact
python -m pytest --collect-only -q

# 3. Verify E2E swarm registry integrity tests
python tests/e2e_runner.py --tier 3 --verbose
```

---

## 3. Decision Contract Enforcement Matrix

| Decision Status | Evidence Requirement | Gaps Requirement | Recommendation | Misconfiguration |
|:---|:---:|:---:|:---:|:---:|
| `implemented` | Mandatory ($\ge 1$ item) | Empty list (`[]`) | `null` | `null` |
| `missing` | Empty list (`[]`) | Mandatory ($\ge 1$ item) | Mandatory string | `null` |
| `misconfigured` | Mandatory ($\ge 1$ item) | Optional list | Mandatory string | Mandatory string |
| `unknown` | Optional | Optional | Optional | `null` |

---

## 4. Quality Checklist for Agent Acceptance

- [ ] Agent ID matches canonical naming format (`F-XX` or `D-XX`).
- [ ] Agent registered in `sdat/swarm/registry.py` `AgentRegistry`.
- [ ] Registered descriptor matches `agent.yaml` metadata.
- [ ] All owned concepts exist in the Knowledge Base.
- [ ] Agent prompt in `agent.md` enforces JSON schema output.
- [ ] Test fixtures cover implemented, missing, and misconfigured states.
- [ ] Pytest baseline collection preserves exact count without unwanted test discovery.
