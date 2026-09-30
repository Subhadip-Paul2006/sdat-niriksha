# System Design Audit — Inventory

**Generated:** 2026-09-30T02:44:56+00:00
**Target:** D:\system-design-tool
**SDAT version:** 0.1.0

> This report lists system-design concepts that are **already implemented** in the project,
> along with evidence and confidence scores.

---

## Data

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
  - `D:\system-design-tool\sdat\concepts\__init__.py:259`
    ```text
    alembic
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:259`
    ```text
    flyway
    ```
- **Recommendation:** Use a migration tool (Alembic, Flyway, Prisma Migrate, Django migrations) to evolve schemas safely.

### ORM / Query Builder
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\scanners\python.py:102`
    ```text
    SQLAlchemy
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:102`
    ```text
    declarative_base
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:103`
    ```text
    PrismaClient
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:104`
    ```text
    TypeORM
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:104`
    ```text
    createConnection
    ```
- **Recommendation:** Use an ORM (SQLAlchemy, Prisma, TypeORM, Sequelize) to avoid SQL injection and gain schema tooling.

### Database Indexing Strategy
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:269`
    ```text
    unique_index
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:269`
    ```text
    CREATE INDEX
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:269`
    ```text
    @index
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:125`
    ```text
    unique_index
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:125`
    ```text
    add_index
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:371`
    ```text
    Dockerfile
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:371`
    ```text
    docker-compose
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:411`
    ```text
    /health
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:411`
    ```text
    /ready
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:254`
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:121`
    ```text
    jwt
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:121`
    ```text
    oauth
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:121`
    ```text
    passport
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:121`
    ```text
    bcrypt
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:121`
    ```text
    argon2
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
  - `D:\system-design-tool\sdat\rules\architecture.py:96`
    ```text
    rbac
    ```
- **Recommendation:** Add role-based or attribute-based access control (RBAC/ABAC).

### Environment Configuration
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\sdat\rules\architecture.py:41`
    ```text
    getenv
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:26`
    ```text
    load_dotenv
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:27`
    ```text
    getenv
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
  - `D:\system-design-tool\sdat\rules\engine.py:54`
    ```text
    if not concept:
    ```
  - `D:\system-design-tool\sdat\rules\signals.py:79`
    ```text
    if not required:
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:64`
    ```text
    BaseModel
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:68`
    ```text
    @IsString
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
  - `D:\system-design-tool\sdat\scanners\python.py:48`
    ```text
    pylibmc
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:48`
    ```text
    pymemcache
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:49`
    ```text
    lru_cache
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:49`
    ```text
    @cache
    ```
- **Recommendation:** Add a caching layer (Redis, Memcached, or functools.lru_cache) to reduce latency and DB load.

### Centralised Error Handling
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.75/1.0
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    middleware
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    Middleware
    ```
  - `D:\system-design-tool\sdat\cli.py:39`
    ```text
    try:
    ```
  - `D:\system-design-tool\sdat\kb.py:27`
    ```text
    try:
    ```
  - `D:\system-design-tool\sdat\orchestrator.py:117`
    ```text
    try:
    ```
- **Recommendation:** Add a central error handler. Avoid bare except: and print(e); use proper error handlers.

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
  - `D:\system-design-tool\sdat\concepts\__init__.py:293`
    ```text
    prometheus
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:293`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:301`
    ```text
    Jaeger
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:346`
    ```text
    pool
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:425`
    ```text
    pool_size
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:425`
    ```text
    pgbouncer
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:435`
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:440`
    ```text
    Cursor
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:445`
    ```text
    cursor
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:358`
    ```text
    cursor
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:280`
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
  - `D:\system-design-tool\sdat\scanners\python.py:206`
    ```text
    read_timeout
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:206`
    ```text
    readTimeout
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:515`
    ```text
    Kafka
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
  - `D:\system-design-tool\sdat\concepts\__init__.py:557`
    ```text
    socket.io
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:551`
    ```text
    websocket
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:552`
    ```text
    WebSocket
    ```
- **Recommendation:** Add WebSocket support (ws, Socket.IO, FastAPI WebSocket) for real-time bidirectional communication.


---
*Generated by SDAT — System Design Audit Tool*
