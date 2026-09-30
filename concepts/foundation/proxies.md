---
id: foundation.proxies
category: foundation
maturity: stable
languages: [any]
tags: [gateway, routing, middleware]
related: [foundation.load-balancers, foundation.protocols]
---
# Proxies

## Definition
Intermediary servers that forward client requests to backend services, enabling routing, authentication, caching, and protocol translation.

## Why It Matters
Proxies (especially API gateways) centralize cross-cutting concerns: auth, logging, rate limiting, and request transformation.

## Signals (Presence)
- API gateway config (Kong, Envoy, AWS API Gateway)
- Reverse proxy configuration (Nginx, Caddy, Traefik)
- Sidecar proxy patterns (Istio, Linkerd)
- Forward proxy for outbound traffic control

## Signals (Misconfiguration)
- No authentication at proxy level → unprotected backend
- Proxy timeout longer than backend timeout → hanging connections
- No request/response logging at proxy → blind spots
- Proxy as a bottleneck (single instance, no HA)

## Anti-Patterns
- Using proxy for business logic (gateway as monolith)
- No circuit breaker at proxy level
- Exposing backend service ports directly (proxy bypass)
