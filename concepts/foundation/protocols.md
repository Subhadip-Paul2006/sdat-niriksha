---
id: foundation.protocols
category: foundation
maturity: stable
languages: [any]
tags: [networking, http, transport]
related: [foundation.proxies, foundation.client-server]
---
# Protocols

## Definition
Communication protocols used between services and clients: HTTP/1.1, HTTP/2, gRPC, WebSocket, and their tradeoffs.

## Why It Matters
Protocol choice affects latency, throughput, multiplexing, and developer experience. Using the wrong protocol creates unnecessary overhead.

## Signals (Presence)
- HTTP/2 or gRPC configuration (ALPN, `grpc` package imports)
- WebSocket server/client code
- Protocol version negotiation logic
- Content-encoding headers (gzip, brotli)

## Signals (Misconfiguration)
- HTTP/1.1 for high-frequency microservice calls (head-of-line blocking)
- gRPC without streaming when streaming is needed
- WebSocket without TLS in production
- No protocol versioning strategy → breaking changes

## Anti-Patterns
- Using REST for real-time bidirectional communication
- gRPC without protobuf schema versioning
- Mixing protocols without a clear gateway boundary
