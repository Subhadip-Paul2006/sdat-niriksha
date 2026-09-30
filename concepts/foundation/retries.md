---
id: foundation.retries
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [resilience, backoff, transient-errors]
related: [foundation.circuit-breaker, foundation.idempotency]
---
# Retries with Backoff

## Definition
Repeating failed operations with increasing delays between attempts to handle transient failures.

## Why It Matters
Network calls fail transiently. Retries make services resilient without manual intervention. Without backoff, retries amplify load on an already struggling downstream.

## Signals (Presence)
- `tenacity`, `backoff`, `retrying`, `@retry` decorators
- Manual retry loops with `time.sleep`
- HTTP clients with retry middleware (`urllib3.Retry`, `axios-retry`)

## Signals (Misconfiguration)
- Fixed delay retries (no backoff) → thundering herd
- No max retry limit → infinite loops
- No jitter → synchronized retries across instances
- Retrying non-idempotent operations (POST without idempotency key)

## Anti-Patterns
- Retrying without exponential backoff
- Retrying 4xx errors (client errors that won't fix themselves)
- No timeout on retry attempts
