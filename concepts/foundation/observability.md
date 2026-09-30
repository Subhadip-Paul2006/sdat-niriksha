---
id: foundation.observability
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin, ruby]
tags: [logging, metrics, tracing, slo]
related: [foundation.fault-tolerance, foundation.latency-bandwidth]
---
# Observability

## Definition
The ability to understand a system's internal state from external outputs: structured logging, metrics, distributed tracing, and alerting.

## Why It Matters
You cannot fix what you cannot see. Observability enables debugging, capacity planning, SLA compliance, and proactive incident response.

## Signals (Presence)
- Structured logging (`json` format, log levels, correlation IDs)
- Metrics endpoint (`/metrics` with Prometheus format)
- Distributed tracing (OpenTelemetry, Jaeger, Zipkin)
- Alerting rules (PagerDuty, OpsGenie, Alertmanager)

## Signals (Misconfiguration)
- Console logging only → no aggregation/search
- No correlation IDs → can't trace a request across services
- Metrics without labels/tags → no dimension for analysis
- No alerting → only discover incidents when users report

## Anti-Patterns
- Logging everything at DEBUG level (noise + cost)
- Metrics without action thresholds (data without insight)
- Tracing only happy paths (misses the failures)
