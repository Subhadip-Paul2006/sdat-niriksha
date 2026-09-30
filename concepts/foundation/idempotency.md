---
id: foundation.idempotency
category: foundation
maturity: stable
languages: [any]
tags: [safety, deduplication, repeatability]
related: [foundation.retries, foundation.message-queues]
---
# Idempotency

## Definition
The property that applying the same operation multiple times produces the same result as applying it once.

## Why It Matters
Retries, message queue redeliveries, and webhook callbacks all cause duplicate operations. Idempotency prevents double-charges, duplicate records, and inconsistent state.

## Signals (Presence)
- Idempotency keys in API requests (`Idempotency-Key` header)
- Database unique constraints on business keys
- `INSERT ... ON CONFLICT DO NOTHING` patterns
- Deduplication logic in message consumers

## Signals (Misconfiguration)
- No idempotency key on POST endpoints → double charges on retry
- No unique constraint → duplicate records on retry
- `GET` requests that mutate state (should be idempotent but aren't)

## Anti-Patterns
- Relying on client-provided UUIDs without server-side validation
- Using auto-increment IDs as idempotency keys
- Ignoring idempotency in webhook handlers
