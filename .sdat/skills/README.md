# SDAT Specialist Skills — `.sdat/skills/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define specialist skill specifications for auditing different project workload categories. Each skill maps a project type to the relevant agents, concepts, scanner signals, and evidence patterns that SDAT applies. These are documentation-only specifications that do not modify any runtime behavior. |
| **Primary Responsibility** | Provide a human-readable reference for how SDAT's classifier-driven agent activation works across the full range of supported workload types. |
| **Intended Consumers** | Developers, extension architects, QA engineers, documentation consumers. |
| **Scope** | `sdat/classifier/`, `sdat/knowledge/`, `sdat/resources/config/swarm_agent_map.yaml`. |
| **Source References** | `sdat/classifier/classifier.py`, `sdat/classifier/models.py` (`WorkloadCategory`), `sdat/swarm/registry.py` (`resolve_dispatch_plan`). |

> [!IMPORTANT]
> These are **read-only skill specifications**. They document how existing classifier and dispatch logic operates. No content here modifies runtime classification or agent activation.

---

## Skill SKL-01: Backend Web API Audit

**Workload Category:** `backend-web`, `backend`, `api`
**Activation:** `ProjectProfile.is_backend == True`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| F-01 — Foundation Architect | Caching, HLD, LLD, fault-tolerance, idempotency, protocols |
| D-01 — Backend Specialist | API architecture, auth, rate limiting, DB interaction, observability, resilience |
| D-10 — Data Architect | ORM patterns, schema design |
| D-11 — Migration Specialist | Migration strategy, versioning |
| D-12 — Query Performance Specialist | Index coverage, N+1 detection |
| D-22 — Orchestration Specialist | Kubernetes, containers |
| D-23 — CI/CD Specialist | Pipeline completeness |

### Critical Scanner Signals

- `backend.api-architecture` — REST/GraphQL endpoint definitions
- `backend.authentication` — JWT/OAuth/session patterns
- `backend.rate-limiting` — rate limiter middleware imports
- `backend.database-interaction` — ORM queries, raw SQL
- `backend.retry-architecture` — retry decorators, tenacity, backoff

### Key Evidence Patterns

- Python: FastAPI/Django/Flask route definitions, SQLAlchemy models, Alembic migrations
- TypeScript/JS: Express/NestJS controllers, Prisma schemas, TypeORM entities
- Java/Kotlin: Spring Boot controllers, JPA repositories
- Go: HTTP handler registrations, GORM models

### Common Missing Concepts for Backend Projects

1. `foundation.fault-tolerance` — No circuit breaker
2. `backend.rate-limiting` — API endpoints unprotected
3. `backend.retry-architecture` — Direct HTTP calls without retry
4. `backend.idempotency` — POST endpoints without idempotency keys

---

## Skill SKL-02: Frontend Web Application Audit

**Workload Category:** `frontend-web`, `frontend`, `spa`
**Activation:** `ProjectProfile.is_frontend == True` OR `has_frontend_evidence == True`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| F-01 — Foundation Architect | HLD, LLD, protocols, proxies |
| D-21 — Frontend Specialist | Rendering, routing, loading, assets, state, accessibility, security |

### Critical Scanner Signals

- `frontend.rendering` — React/Vue/Angular component definitions
- `frontend.state-management` — Redux/Zustand/Pinia stores
- `frontend.error-handling` — Error boundaries, global handlers
- `frontend.accessibility` — ARIA attributes, semantic HTML patterns
- `frontend.security` — XSS prevention, CSP headers

### Key Evidence Patterns

- `package.json` with React/Vue/Angular/Next.js dependencies
- `src/App.tsx`, `src/pages/`, `app/page.tsx` — component file structure
- `.tsx`/`.jsx`/`.vue`/`.svelte` files
- Redux store configuration, context providers

### Common Missing Concepts for Frontend Projects

1. `frontend.error-handling` — No error boundaries in React app
2. `frontend.accessibility` — Missing ARIA roles, contrast issues
3. `frontend.runtime-performance` — No code splitting, large bundle
4. `frontend.security` — Inline event handlers, no CSP

---

## Skill SKL-03: ML/AI Pipeline Audit

**Workload Category:** `ml-pipeline`, `ml-serving`, `nlp`
**Activation:** `has_ml_evidence == True` OR `primary_type ∈ {ml-pipeline, ml-serving, nlp}`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| F-01 — Foundation Architect | Caching, fault-tolerance, idempotency |
| M-35 — NLP Specialist | Tensor contracts, attention masking, tokenization |
| M-36 — MLOps Specialist | Mathematical correctness, optimization hygiene, serialization safety |
| D-01 — Backend Specialist | API architecture (serving layer) |
| D-22 — Orchestration Specialist | Container/k8s deployment of model servers |

### Critical Scanner Signals

- `ml.nlp` — transformers, tokenizers, embedding models
- `ml.mlops` — MLflow, Weights & Biases, DVC experiment tracking
- `ml.model-serving` — FastAPI/TorchServe/Triton inference endpoints
- `ml.feature-store` — Feast, Tecton feature client usage

### Key Evidence Patterns

- Python imports: `torch`, `tensorflow`, `transformers`, `sklearn`, `keras`
- `requirements.txt`/`pyproject.toml` with ML libraries
- Jupyter notebooks with model training cells
- ONNX export patterns, model serialization calls

### Common Missing Concepts for ML Projects

1. `ml.mathematical-correctness` — Loss function shape errors undetected
2. `nlp.tensor-contracts` — Batch dimension mismatches
3. `ml.serialization-safety` — Pickle vs. safe serialization not evaluated
4. `ml.optimization-hygiene` — Learning rate schedules not validated

---

## Skill SKL-04: Web3 / Blockchain Project Audit

**Workload Category:** `blockchain`, `web3`, `blockchain-web3`
**Activation:** `has_web3_evidence == True` OR `primary_type ∈ {blockchain, web3, blockchain-web3}`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| F-01 — Foundation Architect | HLD, protocols, fault-tolerance |
| D-01 — Backend Specialist | API architecture (backend DApp layer) |
| D-21 — Frontend Specialist | Frontend web3 patterns (wallet connection, signing) |
| D-41 — Web3 Specialist | Key management, RPC retry, transaction lifecycle |

### Critical Scanner Signals

- `web3.key-management` — Private key handling, wallet integration
- `web3.rpc-retry` — RPC call retry strategies for unreliable nodes
- `web3.transaction-lifecycle` — Transaction signing, nonce management, gas estimation

### Key Evidence Patterns

- Python/JS imports: `web3`, `ethers`, `viem`, `wagmi`, `solana`
- `contracts/` or `hardhat.config.js`/`foundry.toml` present
- Alchemy/Infura API client usage
- `*.sol` Solidity source files

### Common Missing Concepts for Web3 Projects

1. `web3.key-management` — Private keys in environment without proper vault
2. `web3.rpc-retry` — No RPC fallback for node failures
3. `web3.transaction-lifecycle` — Race conditions on nonce management
4. `foundation.fault-tolerance` — No circuit breaker for RPC calls

---

## Skill SKL-05: DevOps / Infrastructure Audit

**Workload Category:** `devops`, `infrastructure`
**Activation:** `has_devops_evidence == True` OR `is_backend_workload == True`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| D-22 — Orchestration Specialist | Kubernetes HPA, resource limits, pod disruption budgets |
| D-23 — CI/CD Specialist | Pipeline quality gates, deployment automation |
| D-24 — IaC Specialist | Terraform/Pulumi drift detection, version control |
| D-25 — Health Check Specialist | Readiness/liveness probe design |

### Critical Scanner Signals

- `deployment.orchestration` — Kubernetes manifests, Helm charts
- `deployment.ci-cd` — GitHub Actions, GitLab CI, Jenkins, CircleCI
- `deployment.iaac` — Terraform `.tf` files, Pulumi programs
- `deployment.healthchecks` — `/health`, `/ready` endpoint definitions

### Key Evidence Patterns

- `Dockerfile`, `docker-compose.yml`, `compose.yaml`
- `.github/workflows/*.yml` CI pipeline definitions
- `k8s/`, `helm/`, `terraform/` directories
- `*.tf` Terraform resource files

### Common Missing Concepts for DevOps Projects

1. `deployment.healthchecks` — No readiness probe; pods killed during startup
2. `deployment.iaac` — Manual infra changes undocumented
3. `deployment.ci-cd` — Missing quality gates (lint, test, security scan)
4. `deployment.orchestration` — No resource limits causing OOM kills

---

## Skill SKL-06: Data / Database-Heavy Project Audit

**Workload Category:** Any backend project with database evidence
**Activation:** `has_database_evidence == True`

### Key Agents Activated

| Agent | Concepts Covered |
|:---|:---|
| D-10 — Data Architect | ORM usage, schema design, query patterns |
| D-11 — Migration Specialist | Migration strategy, versioning, rollback |
| D-12 — Query Performance Specialist | Index coverage, N+1 detection |
| D-13 — Backup & Recovery Specialist | Backup strategy, disaster recovery |

### Critical Scanner Signals

- `data.orm` — SQLAlchemy, Django ORM, Prisma, TypeORM, Hibernate
- `data.migrations` — Alembic, Django migrations, Flyway, Liquibase
- `data.indexing` — Index creation patterns, query plan hints
- `data.backup` — Backup scripts, pg_dump, DB replication configs

### Key Evidence Patterns

- `alembic.ini`, `alembic/versions/` migration files
- `prisma/schema.prisma` or `db/migrations/`
- ORM model class definitions with field declarations
- Connection string configurations

---

## Skill SKL-07: Foundation-Only Audit (Unknown Workload)

**Workload Category:** `unknown`
**Activation:** Classifier confidence below threshold; no dominant pattern detected

### Behavior

When `ProjectProfile.is_unknown == True`, SDAT restricts dispatch to:
- Foundation agents with `AVAILABLE` factories (F-01, F-10)
- Domain agents only if they have **direct evidence signals** (e.g., D-21 dispatched if `has_frontend_evidence`, D-41 if `has_web3_evidence`)

### Rationale

Unknown workload projects may be CLI tools, game engines, embedded firmware, or academic code. Applying backend REST rules to such projects generates false positives. Foundation agents provide universal architecture coverage.

---

## Related Documentation

- [`../agents/README.md`](../agents/README.md) — Full agent catalog with activation conditions.
- [`../workflows/README.md`](../workflows/README.md) — End-to-end audit workflow blueprints.
- [`../commands/README.md`](../commands/README.md) — CLI command reference.
- `sdat/classifier/models.py` — `WorkloadCategory` enum and `ProjectProfile` model.
- `sdat/swarm/registry.py` — Runtime dispatch logic source.
