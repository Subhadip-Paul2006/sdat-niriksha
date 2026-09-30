---
id: foundation.load-balancers
category: foundation
maturity: stable
languages: [any]
tags: [distribution, availability, traffic]
related: [foundation.rate-limiting, foundation.proxies]
---
# Load Balancers

## Definition
Distributing incoming traffic across multiple backend servers using strategies like round-robin, least-connections, or weighted distribution.

## Why It Matters
Load balancers prevent any single server from becoming a bottleneck, enable zero-downtime deployments, and provide health-check-driven traffic routing.

## Signals (Presence)
- Load balancer config (Nginx upstream, AWS ALB, GCP LB)
- Health check endpoints (`/health`, `/ready`)
- Multiple instance / replica configurations
- Session affinity / sticky session configuration

## Signals (Misconfiguration)
- No health checks → traffic routed to dead instances
- Round-robin with stateful sessions → session loss
- No graceful draining → connections dropped on deploy
- Load balancer as a single point of failure

## Anti-Patterns
- Load balancing at L7 when L4 is sufficient (overhead)
- No session affinity for stateful services
- Ignoring load balancer timeouts while app has longer timeouts
