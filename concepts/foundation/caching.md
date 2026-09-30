---
id: foundation.caching
category: foundation
maturity: stable
languages: [python, typescript, go, php, java, kotlin, ruby]
tags: [key-value, distributed, in-memory]
related: [foundation.connection-pooling]
---
# Caching

## Definition
Storing frequently accessed data in a fast-access layer (memory) to reduce latency and load on primary data stores.

## Why It Matters
Caching is the single most impactful performance optimization. Without it, every request hits the database. With it, repeated reads cost microseconds instead of milliseconds.

## Signals (Presence)
- Imports of `redis`, `ioredis`, `go-redis`, `predis`, `jedis`, `@redis/client`
- `GET`/`SET`/`EXPIRE` calls in request path
- `@cache` decorators (Flask-Caching, Django cache_page)
- In-memory stores: `lru_cache`, `functools.cache`

## Signals (Misconfiguration)
- No TTL on cached values → stale data risk
- No eviction policy → unbounded memory growth
- Cache keys without namespace prefix → collision risk
- Single-instance Redis → SPOF

## Anti-Patterns
- Caching user-specific data without namespace isolation
- Cache stampede on key expiry
- Using Redis as primary data store
