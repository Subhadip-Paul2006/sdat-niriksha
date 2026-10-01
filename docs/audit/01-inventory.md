# System Design Audit — Inventory

**Generated:** 2026-10-01T02:38:53+00:00
**Target:** D:\system-design-tool
**SDAT version:** 0.1.0

> This report lists system-design concepts that are **already implemented** in the project,
> along with evidence and confidence scores.

---

## Data

### Backup & Recovery
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:205`
    ```text
    snapshot
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:84`
    ```text
    database_backup
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:87`
    ```text
    pg_dump
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:85`
    ```text
    snapshot
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:279`
    ```text
    pg_dump
    ```
- **Recommendation:** Document and automate database backups (pg_dump, mongodump, snapshots, PITR).

### Database Migrations
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:183`
    ```text
    alembic
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:183`
    ```text
    flyway
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:183`
    ```text
    liquibase
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:180`
    ```text
    from alembic
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:189`
    ```text
    alembic
    ```
- **Recommendation:** Use a migration tool (Alembic, Flyway, Prisma Migrate, Django migrations) to evolve schemas safely.

### ORM / Query Builder
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:164`
    ```text
    from sqlalchemy
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:165`
    ```text
    declarative_base
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:181`
    ```text
    import sqlalchemy
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:7`
    ```text
    from sqlalchemy
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:17`
    ```text
    declarative_base
    ```
- **Recommendation:** Use an ORM (SQLAlchemy, Prisma, TypeORM, Sequelize) to avoid SQL injection and gain schema tooling.

### Database Indexing Strategy
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:36`
    ```text
    index=True
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:46`
    ```text
    Index(
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:37`
    ```text
    unique=True
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:45`
    ```text
    __table_args__
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:269`
    ```text
    unique_index
    ```
- **Recommendation:** Add database indexes on high-cardinality columns used in WHERE/ORDER BY queries.

## Deployment

### CI/CD Pipeline
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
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
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:296`
    ```text
    docker-compose
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1097`
    ```text
    version:
    ```
  - `D:\system-design-tool\sdat\models.py:81`
    ```text
    version:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:1`
    ```text
    services:
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:371`
    ```text
    Dockerfile
    ```
- **Recommendation:** Containerise the application with Docker for reproducible builds and environment parity.

### Health Checks
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:342`
    ```text
    /health
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:443`
    ```text
    /live
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:328`
    ```text
    /health
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:329`
    ```text
    def health
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:74`
    ```text
    /health
    ```
- **Recommendation:** Add /health and /ready endpoints for orchestrator health checks.

### Container Orchestration
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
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
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:307`
    ```text
    argo
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:307`
    ```text
    ecs
    ```
- **Recommendation:** Deploy using Kubernetes or a managed orchestrator (ECS, Cloud Run) for auto-scaling and self-healing.

### Infrastructure as Code
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:329`
    ```text
    terraform
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:329`
    ```text
    pulumi
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:821`
    ```text
    schema
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:329`
    ```text
    bicep
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:848`
    ```text
    resource isolation
    ```
- **Recommendation:** Use Infrastructure as Code (Terraform, CloudFormation, Pulumi) for reproducible infrastructure.

## Foundation

### Authentication
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:274`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    JWT
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:10`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:86`
    ```text
    JWT
    ```
- **Recommendation:** Implement authentication using JWT, OAuth, sessions, or a dedicated auth library.

### Authorization
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1126`
    ```text
    RBAC
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:106`
    ```text
    role-based
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:129`
    ```text
    role-based
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:131`
    ```text
    rbac
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:131`
    ```text
    casbin
    ```
- **Recommendation:** Add role-based or attribute-based access control (RBAC/ABAC).

### Environment Configuration
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:287`
    ```text
    from dotenv
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:287`
    ```text
    load_dotenv
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:290`
    ```text
    os.getenv
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:7`
    ```text
    from dotenv
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:7`
    ```text
    load_dotenv
    ```
- **Recommendation:** Use python-dotenv or os.environ to manage configuration. Never hard-code secrets.

### Input Validation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\orchestrator.py:74`
    ```text
    if exclude_dirs is None
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    from pydantic
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    BaseModel
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:7`
    ```text
    from pydantic
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:7`
    ```text
    BaseModel
    ```
- **Recommendation:** Add input validation using Pydantic, Zod, Joi, or a validation library.

### Caching
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\orchestrator\test_orchestrator.py:56`
    ```text
    import redis
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:148`
    ```text
    import redis
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:150`
    ```text
    redis.from_url
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:149`
    ```text
    lru_cache
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:151`
    ```text
    @lru_cache
    ```
- **Recommendation:** Add a caching layer (Redis, Memcached, or functools.lru_cache) to reduce latency and DB load.

### Rate Limiting
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:141`
    ```text
    express-rate-limit
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:141`
    ```text
    slowapi
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:141`
    ```text
    ratelimit
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:141`
    ```text
    throttle
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:105`
    ```text
    express-rate-limit
    ```
- **Recommendation:** Add rate limiting (express-rate-limit, SlowAPI, Django Ratelimit) to prevent abuse.

### Structured Logging
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:206`
    ```text
    import logging
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:5`
    ```text
    import logging
    ```
- **Recommendation:** Add structured logging (loguru, structlog, or stdlib logging with JSON formatter).

## Networking

### Reverse Proxy / API Gateway
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:509`
    ```text
    nginx
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:879`
    ```text
    Nginx
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:509`
    ```text
    traefik
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:509`
    ```text
    kong
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:509`
    ```text
    envoy
    ```
- **Recommendation:** Deploy a reverse proxy (Nginx, Traefik, Envoy) or API gateway (Kong, AWS API Gateway) in front of your services.

## Observability

### Metrics & Monitoring
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:217`
    ```text
    prometheus
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:217`
    ```text
    datadog
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:217`
    ```text
    statsd
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:219`
    ```text
    from prometheus
    ```
- **Recommendation:** Add metrics (Prometheus, OpenTelemetry, Datadog) using RED (Rate, Errors, Duration) or USE (Utilization, Saturation, Errors) method.

### Distributed Tracing
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    jaeger
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:228`
    ```text
    zipkin
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:232`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:233`
    ```text
    trace.get_tracer
    ```
- **Recommendation:** Add distributed tracing (OpenTelemetry, Jaeger, Zipkin) to trace requests across services.

## Performance

### Database Connection Pooling
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:62`
    ```text
    pool
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:352`
    ```text
    pgbouncer
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:191`
    ```text
    pool
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:151`
    ```text
    maxsize
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:195`
    ```text
    pool_size
    ```
- **Recommendation:** Use a connection pool (SQLAlchemy pool, PgBouncer, HikariCP) for database connections.

### Async / Non-blocking I/O
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:363`
    ```text
    await
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:363`
    ```text
    asyncio
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:363`
    ```text
    event-loop
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1146`
    ```text
    event loop
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:92`
    ```text
    async def
    ```
- **Recommendation:** Consider async I/O (asyncio, promises) for I/O-bound workloads to improve throughput.

### Cursor / Offset Pagination
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:374`
    ```text
    cursor
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:69`
    ```text
    .limit(
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:69`
    ```text
    .offset(
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:440`
    ```text
    Cursor
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:445`
    ```text
    cursor
    ```
- **Recommendation:** Paginate all list endpoints (limit/offset or cursor-based) to avoid memory blow-ups.

### CDN / Edge Caching
- **Status:** implemented
- **Priority:** low
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:385`
    ```text
    cloudfront
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:385`
    ```text
    cloudflare
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:385`
    ```text
    fastly
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:455`
    ```text
    cloudfront
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:455`
    ```text
    cloudflare
    ```
- **Recommendation:** Use a CDN (CloudFront, Cloudflare, Fastly) to reduce origin load and global latency.

## Resilience

### Circuit Breaker
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:251`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:251`
    ```text
    opossum
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:251`
    ```text
    hystrix
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:251`
    ```text
    resilience4j
    ```
  - `D:\system-design-tool\tests\orchestrator\test_orchestrator.py:72`
    ```text
    pybreaker
    ```
- **Recommendation:** Add a circuit breaker (pybreaker, opossum, resilience4j) for external service calls.

### Request Timeouts
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:120`
    ```text
    timeout=
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:39`
    ```text
    timeout=
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:347`
    ```text
    readTimeout
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:347`
    ```text
    connectTimeout
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:205`
    ```text
    timeout=
    ```
- **Recommendation:** Set explicit connect, read, and write timeouts on all HTTP clients and DB connections.

### Dead-Letter Queue
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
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
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1139`
    ```text
    dead letter queue
    ```
- **Recommendation:** Add a dead-letter queue to capture poison messages without blocking the main processing pipeline.

## Security

### HTTPS / TLS Enforcement
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:924`
    ```text
    https://
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    HTTPSRedirectMiddleware
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:94`
    ```text
    https://
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:42`
    ```text
    https://
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:35`
    ```text
    https://
    ```
- **Recommendation:** Enforce HTTPS/TLS in production via redirects and managed certs (Let's Encrypt, ACM).

### Input Sanitisation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:138`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:11`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:114`
    ```text
    html.escape
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:112`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:111`
    ```text
    sanitize
    ```
- **Recommendation:** Use parameterised queries (ORM, prepared statements) to prevent SQL injection. Never concatenate user input into SQL.

### Dependency Vulnerability Scanning
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:160`
    ```text
    snyk
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:160`
    ```text
    dependabot
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:160`
    ```text
    pip-audit
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:160`
    ```text
    trivy
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:235`
    ```text
    snyk
    ```
- **Recommendation:** Add dependency scanning (Snyk, Dependabot, pip-audit, trivy) to your CI pipeline.

### Security Headers
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:127`
    ```text
    helmet
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:981`
    ```text
    Helmet
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:981`
    ```text
    HSTS
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:981`
    ```text
    CSP
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:205`
    ```text
    helmet
    ```
- **Recommendation:** Set security headers using Helmet (Express) or a custom middleware (HSTS, CSP, X-Frame-Options).

## Streaming

### Message Broker
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:397`
    ```text
    kafka
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:397`
    ```text
    rabbitmq
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:397`
    ```text
    nats
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:397`
    ```text
    pulsar
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:246`
    ```text
    pika
    ```
- **Recommendation:** Use a message broker (Kafka, RabbitMQ, NATS, Redis Streams) to decouple producers and consumers.

### WebSocket Support
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:68`
    ```text
    websocket
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:404`
    ```text
    WebSocket
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:258`
    ```text
    websocket
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:261`
    ```text
    WebSocket
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:53`
    ```text
    serve(
    ```
- **Recommendation:** Add WebSocket support (ws, Socket.IO, FastAPI WebSocket) for real-time bidirectional communication.


---
*Generated by SDAT — System Design Audit Tool*
