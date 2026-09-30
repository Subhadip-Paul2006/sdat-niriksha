---
id: foundation.message-queues
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [async, decoupling, events]
related: [foundation.retries, foundation.idempotency]
---
# Message Queues

## Definition
Asynchronous communication pattern using queues to decouple producers from consumers, enabling reliable event-driven architectures.

## Why It Matters
Message queues decouple services, provide buffering during traffic spikes, and enable eventual consistency without tight coupling.

## Signals (Presence)
- Imports of `kafka-python`, `confluent-kafka`, `amqp`, `pika`, `@google-cloud/pubsub`
- `producer.send()`, `consumer.poll()`, `channel.basic_publish`
- Queue configuration in infrastructure-as-code files

## Signals (Misconfiguration)
- No dead-letter queue → failed messages silently lost
- No consumer group coordination → duplicate processing
- No message acknowledgment → at-most-once when at-least-once is needed
- No message TTL → unbounded queue growth

## Anti-Patterns
- Using message queue as a database (replaying from queue instead of persisting)
- Synchronous processing after queue consumption (defeats the purpose)
- Ignoring poison messages (always crash the consumer)
