# System Design Audit — Inventory

**Generated:** 2026-10-02T04:50:40+00:00
**Target:** D:\system-design-tool
**SDAT version:** 0.1.0

> This report lists system-design concepts that are **already implemented** in the project,
> along with evidence and confidence scores.

---

## Data

### Backup & Recovery
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:205`
    ```text
    snapshot
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:280`
    ```text
    pg_dump
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:213`
    ```text
    snapshot
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:456`
    ```text
    pg_dump
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:457`
    ```text
    snapshot
    ```
- **Recommendation:** Document and automate database backups (pg_dump, mongodump, snapshots, PITR).

### Database Migrations
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:183`
    ```text
    alembic
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:260`
    ```text
    alembic
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:90`
    ```text
    alembic
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:192`
    ```text
    alembic
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:193`
    ```text
    flyway
    ```
- **Recommendation:** Use a migration tool (Alembic, Flyway, Prisma Migrate, Django migrations) to evolve schemas safely.

### ORM / Query Builder
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\scanners\php.py:3`
    ```text
    Eloquent
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:110`
    ```text
    SQLAlchemy
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:111`
    ```text
    PrismaClient
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:112`
    ```text
    TypeORM
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:114`
    ```text
    Eloquent
    ```
- **Recommendation:** Use an ORM (SQLAlchemy, Prisma, TypeORM, Sequelize) to avoid SQL injection and gain schema tooling.

### Database Indexing Strategy
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:270`
    ```text
    unique_index
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:133`
    ```text
    unique_index
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:134`
    ```text
    createIndex
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:135`
    ```text
    UNIQUE
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:136`
    ```text
    __table_args__
    ```
- **Recommendation:** Add database indexes on high-cardinality columns used in WHERE/ORDER BY queries.

## Deployment

### CI/CD Pipeline
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:875`
    ```text
    on:
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:3`
    ```text
    agent
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:318`
    ```text
    pipeline
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1097`
    ```text
    version:
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:296`
    ```text
    docker-compose
    ```
- **Recommendation:** Set up a CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins) to automate testing and deployment.

### Containerisation
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:296`
    ```text
    docker-compose
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1097`
    ```text
    version:
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:372`
    ```text
    Dockerfile
    ```
  - `D:\system-design-tool\sdat\models.py:80`
    ```text
    version:
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:295`
    ```text
    docker-compose
    ```
- **Recommendation:** Containerise the application with Docker for reproducible builds and environment parity.

### Health Checks
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:342`
    ```text
    /health
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:443`
    ```text
    /live
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:412`
    ```text
    /health
    ```
  - `D:\system-design-tool\sdat\scanners\java.py:73`
    ```text
    /health
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:262`
    ```text
    /health
    ```
- **Recommendation:** Add /health and /ready endpoints for orchestrator health checks.

### Container Orchestration
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:307`
    ```text
    kubernetes
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:127`
    ```text
    helm
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:981`
    ```text
    Helm
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:382`
    ```text
    kubernetes
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:206`
    ```text
    helm
    ```
- **Recommendation:** Deploy using Kubernetes or a managed orchestrator (ECS, Cloud Run) for auto-scaling and self-healing.

### Infrastructure as Code
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:329`
    ```text
    terraform
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:821`
    ```text
    schema
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:848`
    ```text
    resource isolation
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1141`
    ```text
    resource limits
    ```
  - `D:\system-design-tool\sdat\cache\store.py:11`
    ```text
    schema
    ```
- **Recommendation:** Use Infrastructure as Code (Terraform, CloudFormation, Pulumi) for reproducible infrastructure.

## Foundation

### Authorization
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1126`
    ```text
    RBAC
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:130`
    ```text
    role-based
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:132`
    ```text
    rbac
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:57`
    ```text
    rbac
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:96`
    ```text
    rbac
    ```
- **Recommendation:** Add role-based or attribute-based access control (RBAC/ABAC).

### Environment Configuration
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\evidence\aggregator.py:45`
    ```text
    load_dotenv
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:41`
    ```text
    getenv
    ```
  - `D:\system-design-tool\sdat\scanners\c_cpp.py:81`
    ```text
    getenv
    ```
  - `D:\system-design-tool\sdat\scanners\php.py:69`
    ```text
    getenv
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:34`
    ```text
    load_dotenv
    ```
- **Recommendation:** Use python-dotenv or os.environ to manage configuration. Never hard-code secrets.

### Input Validation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\evidence\aggregator.py:328`
    ```text
    if not retry_facts:
    ```
  - `D:\system-design-tool\sdat\frontend\knowledge_pack.py:302`
    ```text
    if not pages:
    ```
  - `D:\system-design-tool\sdat\frontend\scoring.py:111`
    ```text
    if not evaluable_results:
    ```
  - `D:\system-design-tool\sdat\orchestrator.py:101`
    ```text
    if exclude_dirs is None
    ```
  - `D:\system-design-tool\sdat\orchestrator.py:157`
    ```text
    if not scanner_cls:
    ```
- **Recommendation:** Add input validation using Pydantic, Zod, Joi, or a validation library.

### Caching
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\evidence\aggregator.py:28`
    ```text
    pylibmc
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:56`
    ```text
    pylibmc
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:57`
    ```text
    lru_cache
    ```
  - `D:\system-design-tool\tests\cache\test_cache.py:43`
    ```text
    import redis
    ```
  - `D:\system-design-tool\tests\evidence\test_aggregator.py:24`
    ```text
    import redis
    ```
- **Recommendation:** Add a caching layer (Redis, Memcached, or functools.lru_cache) to reduce latency and DB load.

### Rate Limiting
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:142`
    ```text
    express-rate-limit
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:61`
    ```text
    express-rate-limit
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:105`
    ```text
    express-rate-limit
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:106`
    ```text
    slowapi
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:107`
    ```text
    ratelimit
    ```
- **Recommendation:** Add rate limiting (express-rate-limit, SlowAPI, Django Ratelimit) to prevent abuse.

### Structured Logging
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:5`
    ```text
    import logging
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:205`
    ```text
    import logging
    ```
  - `D:\system-design-tool\tests\fixtures\node_ts_project\src\config.ts:34`
    ```text
    console.error(
    ```
  - `D:\system-design-tool\tests\fixtures\node_ts_project\src\observability\telemetry.ts:5`
    ```text
    from "winston"
    ```
  - `D:\system-design-tool\tests\fixtures\node_ts_project\src\observability\telemetry.ts:9`
    ```text
    winston.createLogger
    ```
- **Recommendation:** Add structured logging (loguru, structlog, or stdlib logging with JSON formatter).

## Frontend

### XSS Prevention & HTML Sanitization
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.95/1.0

### Client/Server Boundary Isolation
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.80/1.0

### Dynamic Imports for Heavy Components
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.80/1.0

### Main Thread Protection & Memoization
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\frontend\knowledge_pack.py:103`
    ```text
    FrontendRule( id="FE-PERF-01", dimension="runtime_performance", name="Main Thread Protection & Memoization", description="Expensive computations or render trees utilize memoization (useMemo, useCallba
    ```
  - `D:\system-design-tool\sdat\frontend\knowledge_pack.py:434`
    ```text
    memo_facts = [f for f in facts if any(m in f.snippet for m in ("useMemo", "useCallback", "React.memo", "computed("))]
    ```

### Request Deduplication & Caching Layer
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.80/1.0

### Appropriate State Partitioning
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.80/1.0

### Client Storage & Invalidation Strategy
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.80/1.0

### List Virtualization for Large Datasets
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.80/1.0

### Request Timeouts & AbortController
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.80/1.0

### Non-Blocking Script & Font Loading
- **Status:** implemented
- **Priority:** low
- **Confidence:** 0.80/1.0

### Optimistic Updates & Instant Feedback
- **Status:** implemented
- **Priority:** low
- **Confidence:** 0.80/1.0

## Networking

### Reverse Proxy / API Gateway
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:509`
    ```text
    nginx
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:879`
    ```text
    Nginx
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:880`
    ```text
    Envoy
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:596`
    ```text
    api-gateway
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:626`
    ```text
    nginx
    ```
- **Recommendation:** Deploy a reverse proxy (Nginx, Traefik, Envoy) or API gateway (Kong, AWS API Gateway) in front of your services.

## Observability

### Metrics & Monitoring
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:217`
    ```text
    prometheus
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:294`
    ```text
    prometheus
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:79`
    ```text
    prometheus
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:224`
    ```text
    prometheus
    ```
- **Recommendation:** Add metrics (Prometheus, OpenTelemetry, Datadog) using RED (Rate, Errors, Duration) or USE (Utilization, Saturation, Errors) method.

### Distributed Tracing
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:294`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:302`
    ```text
    Jaeger
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:304`
    ```text
    jaeger
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:79`
    ```text
    opentelemetry
    ```
- **Recommendation:** Add distributed tracing (OpenTelemetry, Jaeger, Zipkin) to trace requests across services.

## Performance

### Database Connection Pooling
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:62`
    ```text
    pool
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:352`
    ```text
    pgbouncer
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:347`
    ```text
    pool
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:426`
    ```text
    pool_size
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:68`
    ```text
    pool
    ```
- **Recommendation:** Use a connection pool (SQLAlchemy pool, PgBouncer, HikariCP) for database connections.

### Async / Non-blocking I/O
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:363`
    ```text
    await
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1146`
    ```text
    event loop
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:436`
    ```text
    async def
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:434`
    ```text
    asyncio
    ```
  - `D:\system-design-tool\sdat\frontend\knowledge_pack.py:189`
    ```text
    Promise
    ```
- **Recommendation:** Consider async I/O (asyncio, promises) for I/O-bound workloads to improve throughput.

### Cursor / Offset Pagination
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:374`
    ```text
    cursor
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:441`
    ```text
    Cursor
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:446`
    ```text
    cursor
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:358`
    ```text
    cursor
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:288`
    ```text
    cursor
    ```
- **Recommendation:** Paginate all list endpoints (limit/offset or cursor-based) to avoid memory blow-ups.

### CDN / Edge Caching
- **Status:** implemented
- **Priority:** low
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:385`
    ```text
    cloudfront
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:456`
    ```text
    cloudfront
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:364`
    ```text
    cloudfront
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:365`
    ```text
    cloudflare
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:366`
    ```text
    fastly
    ```
- **Recommendation:** Use a CDN (CloudFront, Cloudflare, Fastly) to reduce origin load and global latency.

## Resilience

### Circuit Breaker
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:251`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:328`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:33`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:256`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:257`
    ```text
    opossum
    ```
- **Recommendation:** Add a circuit breaker (pybreaker, opossum, resilience4j) for external service calls.

### Request Timeouts
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:348`
    ```text
    readTimeout
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:305`
    ```text
    timeout =
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:103`
    ```text
    read_timeout
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:213`
    ```text
    timeout=
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:214`
    ```text
    read_timeout
    ```
- **Recommendation:** Set explicit connect, read, and write timeouts on all HTTP clients and DB connections.

### Dead-Letter Queue
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:54`
    ```text
    dead-letter
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:284`
    ```text
    dlq
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:673`
    ```text
    DLQ
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1139`
    ```text
    dead letter
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:352`
    ```text
    dead-letter
    ```
- **Recommendation:** Add a dead-letter queue to capture poison messages without blocking the main processing pipeline.

## Security

### HTTPS / TLS Enforcement
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:924`
    ```text
    https://
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    HTTPSRedirectMiddleware
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:442`
    ```text
    SSLContext
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:443`
    ```text
    ssl_certfile
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:444`
    ```text
    HTTPSRedirectMiddleware
    ```
- **Recommendation:** Enforce HTTPS/TLS in production via redirects and managed certs (Let's Encrypt, ACM).

### Input Sanitisation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:138`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\sdat\cache\store.py:72`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:112`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:145`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\sdat\frontend\knowledge_pack.py:218`
    ```text
    Markup
    ```
- **Recommendation:** Use parameterised queries (ORM, prepared statements) to prevent SQL injection. Never concatenate user input into SQL.

### Dependency Vulnerability Scanning
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:160`
    ```text
    snyk
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:236`
    ```text
    snyk
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:165`
    ```text
    .snyk
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:166`
    ```text
    dependabot
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:167`
    ```text
    pip-audit
    ```
- **Recommendation:** Add dependency scanning (Snyk, Dependabot, pip-audit, trivy) to your CI pipeline.

### Security Headers
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:127`
    ```text
    helmet
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:981`
    ```text
    Helmet
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:206`
    ```text
    helmet
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:214`
    ```text
    HSTS
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:145`
    ```text
    helmet
    ```
- **Recommendation:** Set security headers using Helmet (Express) or a custom middleware (HSTS, CSP, X-Frame-Options).

## Streaming

### Message Broker
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:397`
    ```text
    kafka
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:516`
    ```text
    Kafka
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:518`
    ```text
    kafka
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:523`
    ```text
    Pulsar
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:99`
    ```text
    kafka
    ```
- **Recommendation:** Use a message broker (Kafka, RabbitMQ, NATS, Redis Streams) to decouple producers and consumers.

### WebSocket Support
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:68`
    ```text
    websocket
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:404`
    ```text
    WebSocket
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:558`
    ```text
    socket.io
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:552`
    ```text
    websocket
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:553`
    ```text
    WebSocket
    ```
- **Recommendation:** Add WebSocket support (ws, Socket.IO, FastAPI WebSocket) for real-time bidirectional communication.


---
*Generated by SDAT — System Design Audit Tool*


---

## SDAT Internal Observability & Telemetry

- **Audit Total Duration:** 24103.93 ms
- **Peak Memory Usage:** 17.90 MB
- **Scanner Processing:** 0.00 ms across 0 scanners
- **Evidence Pipeline:** 6607 raw facts $\rightarrow$ 6556 correlated $\rightarrow$ 79 concept bundles (9199.88 ms)
- **Agent Swarm Duration:** 856.93 ms across 2 evaluated agents
- **Agent Health & Failures:** 0 failures, 0 retries
- **Cache Performance:** 121 hits, 2 misses (98.4% hit rate)
- **AI Resilience:** 0 AI failures, 0 research failures
- **Report Generation:** 0.00 ms
