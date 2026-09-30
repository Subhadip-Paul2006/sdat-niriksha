---
id: foundation.connection-pooling
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [resources, database, http]
related: [foundation.caching, foundation.fault-tolerance]
---
# Connection Pooling

## Definition
Reusing a fixed set of pre-established connections to databases, services, or APIs instead of creating a new connection per request.

## Why It Matters
Connection establishment is expensive (TCP handshake + TLS + auth). Pooling reduces latency and prevents resource exhaustion.

## Signals (Presence)
- `sqlalchemy.create_engine(pool_size=...)`, `ConnectionPool`
- `httpx.Client(limits=...)`, `requests.Session()`
- Database driver pool configs (`max_connections`, `pool_size`)

## Signals (Misconfiguration)
- Pool size too small (default=5 on a 100-request/sec service)
- No connection timeout → hangs on pool exhaustion
- No health check on pooled connections → stale connections
- Unbounded pool growth → memory leak

## Anti-Patterns
- Creating a new connection per request
- Sharing a single connection across threads without synchronization
- Never closing connections in short-lived scripts
