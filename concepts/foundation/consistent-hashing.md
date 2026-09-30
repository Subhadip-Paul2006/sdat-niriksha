---
id: foundation.consistent-hashing
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin]
tags: [distributed, hashing, load-distribution]
related: [foundation.load-balancers, foundation.db-scaling]
---
# Consistent Hashing

## Definition
A distributed hashing scheme where adding/removing nodes only redistributes a fraction of keys, minimizing data movement during scaling events.

## Why It Matters
Standard modulo hashing redistributes ALL keys when a node is added or removed. Consistent hashing limits redistribution to 1/N of keys, enabling smooth scaling.

## Signals (Presence)
- Hash ring implementations (virtual nodes, ring topology)
- `ketama`, `rendezvous` hash usage
- Consistent hash libraries imported
- Node distribution across ring with virtual nodes

## Signals (Misconfiguration)
- No virtual nodes → load skew across ring
- Hash function not collision-resistant
- No rebalancing strategy when adding nodes
- Ring topology not persisted → ring rebuild on every restart

## Anti-Patterns
- Using modulo hashing and calling it "consistent"
- Too few virtual nodes (<100) → load imbalance
- Ignoring hotspot keys that always map to the same node
