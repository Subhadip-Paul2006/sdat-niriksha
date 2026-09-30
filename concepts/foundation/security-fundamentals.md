---
id: foundation.security-fundamentals
category: foundation
maturity: stable
languages: [any]
tags: [owasp, auth, input-validation, defense]
related: [foundation.rate-limiting, foundation.idempotency]
---
# Security Fundamentals

## Definition
Core security practices: OWASP Top 10 defense, least privilege, input validation, authentication/authorization patterns, and secure defaults.

## Why It Matters
Security failures are the most expensive mistakes. A single vulnerability can lead to data breaches, regulatory fines, and irreparable reputational damage.

## Signals (Presence)
- Authentication framework (OAuth2, OIDC, JWT, session-based)
- Input validation/sanitization (schema validation, parameterized queries)
- CORS configuration (explicit allowed origins, not `*`)
- Security headers (CSP, HSTS, X-Frame-Options)

## Signals (Misconfiguration)
- JWT without audience/issuer validation → token forgery
- CORS set to `*` in production
- SQL queries built with string concatenation → SQL injection
- Secrets in environment variables without rotation policy

## Anti-Patterns
- Rolling your own crypto (use libs)
- Trusting client-side validation alone
- Storing passwords with unsalted hashing
- No security testing in CI pipeline
