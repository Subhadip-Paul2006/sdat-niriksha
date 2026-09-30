---
id: foundation.client-server
category: foundation
maturity: stable
languages: [any]
tags: [architecture, communication, patterns]
related: [foundation.protocols, foundation.latency-bandwidth]
---
# Client-Server Architecture

## Definition
The fundamental pattern where clients request services from servers, with clear separation between request initiators and service providers.

## Why It Matters
Understanding client-server patterns determines API design, state management, scaling strategy, and error handling approaches.

## Signals (Presence)
- Clear API server / client separation in codebase
- RESTful endpoint design (resource-based URLs, HTTP verbs)
- Request-response patterns with proper status codes
- Server-sent events or long-polling for server push

## Signals (Misconfiguration)
- Clients holding server state (no stateless design)
- Chatty protocols (many small requests for one logical operation)
- No request timeout handling on client side
- Polling instead of push/websocket for real-time needs

## Anti-Patterns
- Client directly accessing database (bypasses API)
- Server holding per-client state in memory (prevents scaling)
- No pagination on list endpoints
