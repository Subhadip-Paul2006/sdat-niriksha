---
id: foundation.db-scaling
category: foundation
maturity: stable
languages: [any]
tags: [database, sharding, replication]
related: [foundation.connection-pooling, foundation.consistent-hashing]
---
# Database Scaling

## Definition
Strategies for scaling database capacity: read replicas, sharding/partitioning, connection pooling, and indexing.

## Why It Matters
A database that can't handle traffic is the single most common bottleneck. Scaling strategies extend a database's useful life from millions to billions of rows.

## Signals (Presence)
- Replica configuration (`read_replicas`, `replication.slots`)
- Sharding key or partition column in schema
- Connection pool configuration
- Index definitions (CREATE INDEX, @index decorator)

## Signals (Misconfiguration)
- No read replicas for read-heavy workloads
- Sharding on a non-uniform key → hot partitions
- No connection pool → connection exhaustion under load
- Missing indexes on frequently queried columns

## Anti-Patterns
- Sharding before the data actually needs it (premature optimization)
- Using auto-increment IDs as sharding keys
- Ignoring index bloat and fragmentation
