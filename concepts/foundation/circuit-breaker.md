---
id: foundation.circuit-breaker
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [resilience, fallback, external-calls]
related: [foundation.retries, foundation.fault-tolerance]
---
# Circuit Breaker

## Definition
Pattern that prevents cascading failures by detecting when a downstream service is unhealthy and short-circuiting calls to it.

## Why It Matters
Without circuit breakers, a single failing dependency can exhaust connection pools, thread pools, and memory across an entire service mesh.

## Signals (Presence)
- Imports of `pybreaker`, `tenacity`, `opossum`, `resilience4j`, `hystrix`
- `@circuit_breaker`, `CircuitBreaker`, `HystrixCommand` decorators
- Explicit fallback functions wrapped around external calls

## Signals (Misconfiguration)
- No fallback function defined (just opens/stays open)
- Threshold too high (>50 failures before opening)
- No half-open state → slow recovery
- No monitoring/metrics on circuit state

## Anti-Patterns
- Circuit breaker around local function calls
- Using circuit breaker as a retry mechanism
- Ignoring the open state and continuing to call downstream
