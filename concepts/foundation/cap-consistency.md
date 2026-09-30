---
id: foundation.cap-consistency
category: foundation
maturity: stable
languages: [any]
tags: [distributed, tradeoffs, consistency]
related: [foundation.message-queues, foundation.db-scaling]
---
# CAP Consistency

## Definition
The CAP theorem tradeoff: a distributed system can guarantee at most two of Consistency, Availability, and Partition Tolerance. In practice, partition tolerance is mandatory, so the choice is CP vs AP.

## Why It Matters
Every distributed system makes an implicit or explicit CP/AP choice. Understanding this tradeoff prevents data integrity bugs and unexpected availability behavior.

## Signals (Presence)
- Explicit consistency level configuration (strong, eventual, causal)
- Read-your-writes guarantees implemented
- Quorum reads/writes in distributed databases
- Conflict resolution strategies documented

## Signals (Misconfiguration)
- Assumes strong consistency across service boundaries
- No conflict resolution for concurrent writes
- Mixes CP and AP patterns without clear boundaries
- No documentation of consistency guarantees for API consumers

## Anti-Patterns
- Defaulting to strong consistency everywhere (performance killer)
- Ignoring the consistency model in distributed transactions
- Assuming network partitions won't happen
