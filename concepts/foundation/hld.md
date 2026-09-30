---
id: foundation.hld
category: foundation
maturity: stable
languages: [any]
tags: [architecture, design, boundaries]
related: [foundation.lld, foundation.client-server]
---
# High-Level Design (HLD)

## Definition
Architectural blueprint that defines system modules, their interactions, technology choices, and deployment topology.

## Why It Matters
Without an HLD, teams build inconsistent systems. HLD ensures separation of concerns, clear module boundaries, and aligned technology choices before code is written.

## Signals (Presence)
- `docs/architecture/` or `docs/design/` directory with diagrams
- `ADR` (Architecture Decision Record) files
- `README.md` with architecture section
- `docker-compose.yml` or `k8s/` manifests showing service boundaries

## Signals (Misconfiguration)
- No documentation of module boundaries
- Mixed concerns in single service (auth + business logic + data access)
- No defined communication protocol between services

## Anti-Patterns
- Big ball of mud (no module boundaries)
- Premature microservices (splitting before understanding coupling)
- Copy-paste architecture from blog posts without adaptation
