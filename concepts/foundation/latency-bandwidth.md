---
id: foundation.latency-bandwidth
category: foundation
maturity: stable
languages: [any]
tags: [performance, p99, cdn]
related: [foundation.caching, foundation.load-balancers]
---
# Latency & Bandwidth

## Definition
Measuring and optimizing system response times (latency) and data transfer capacity (bandwidth), including p50/p95/p99 latency distributions.

## Why It Matters
Average latency hides tail latency. A service with 50ms average but 5s p99 is broken for real users. Bandwidth limits determine throughput ceilings.

## Signals (Presence)
- Latency metrics exported (p50, p95, p99 histograms)
- CDN configuration for static assets
- Response compression (gzip, brotli)
- Payload size limits and validation

## Signals (Misconfiguration)
- Monitoring only average latency → tail latency invisible
- No CDN for static assets → unnecessary origin load
- No response compression → wasted bandwidth
- No payload size limits → memory exhaustion

## Anti-Patterns
- Optimizing for average instead of p99
- CDN for dynamic content without cache-control headers
- Ignoring bandwidth costs in data-heavy applications
