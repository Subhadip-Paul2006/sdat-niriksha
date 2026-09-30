---
id: foundation.rate-limiting
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [protection, throttling, api]
related: [foundation.load-balancers, foundation.security-fundamentals]
---
# Rate Limiting

## Definition
Controlling the rate of requests to a service using algorithms like token bucket, sliding window, or leaky bucket.

## Why It Matters
Rate limiting prevents abuse, ensures fair resource allocation, and protects downstream services from traffic spikes.

## Signals (Presence)
- `express-rate-limit`, `flask-limiter`, `ratelimit` decorators
- API gateway rate limit rules (Kong, Envoy, Nginx)
- `token bucket` or `sliding window` algorithm implementations
- `X-RateLimit-*` response headers

## Signals (Misconfiguration)
- Rate limits too high → no effective protection
- Rate limits applied only to some endpoints → unprotected surfaces
- No per-user/per-API-key differentiation
- No graceful rejection (429 without Retry-After header)

## Anti-Patterns
- Client-side rate limiting only (bypassable)
- Rate limiting at the app level when API gateway is available
- No different tiers for different users/plans
