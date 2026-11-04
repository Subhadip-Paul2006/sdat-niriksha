## Description

Provide a clear and concise summary of the changes proposed in this Pull Request.
Explain the architectural rationale and link any related GitHub issue(s).

Closes #

## Type of Change

- [ ] Bug fix (non-breaking change fixing an issue or false positive/negative)
- [ ] New system-design concept or rule pack (`config/rules/signals/`)
- [ ] Language scanner enhancement (`sdat/scanners/`)
- [ ] Swarm agent or knowledge pack enhancement (`sdat/swarm/`)
- [ ] Core audit engine or reporting improvement
- [ ] Documentation or tutorial addition

## Safety & Invariant Checklist

- [ ] **Contract Immutability:** Core contracts in `sdat/models.py` and `AGENTS.md` remain backward-compatible.
- [ ] **Deterministic Audit Core:** The core audit path functions 100% deterministically without external AI models or network connectivity.
- [ ] **Zero False-PASS:** Static code patterns alone do not mark runtime-dependent properties (P99 latency, connection pool exhaustion, partition balance) as `IMPLEMENTED` without live telemetry.
- [ ] **No Secret Leaks:** No API keys, credentials, or private target tokens are logged, stored, or committed.
- [ ] **Testing:** All new and existing unit/integration tests pass (`pytest`).
- [ ] **Linting:** Code passes formatting and static checks (`ruff check sdat/ tests/`).
