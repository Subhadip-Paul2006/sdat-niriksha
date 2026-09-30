---
id: foundation.fault-tolerance
category: foundation
maturity: stable
languages: [any]
tags: [resilience, degradation, timeouts]
related: [foundation.circuit-breaker, foundation.retries]
---
# Fault Tolerance

## Definition
Design patterns that keep a system operational despite component failures: timeouts, bulkhead isolation, graceful degradation, and failover.

## Why It Matters
In distributed systems, failures are inevitable. Fault tolerance ensures partial failures don't cascade into total outages.

## Signals (Presence)
- Timeout configurations on all external calls
- Fallback responses when services are unavailable
- Health check endpoints (`/health`, `/ready`, `/live`)
- Graceful shutdown hooks (SIGTERM handling)

## Signals (Misconfiguration)
- No timeout on external calls → hangs indefinitely
- No fallback → users see 500 errors
- No health checks → load balancer sends traffic to dead instances
- No graceful shutdown → in-flight requests dropped

## Anti-Patterns
- Catch-all exception handlers that swallow errors
- Assuming networks are reliable
- No monitoring of timeout events
