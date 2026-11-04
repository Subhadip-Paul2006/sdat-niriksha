<<<<<<< HEAD
> **AI Architectural Summary** (qwen/qwen3-coder:free - Offline Cached): The FastAPI project establishes a mature production baseline with distributed caching (Redis), resilience boundaries (pybreaker circuit breaker, tenacity retries), structured database connectivity (SQLAlchemy), and observability (OpenTelemetry). However, the primary architectural gap is the absence of an idempotency key protocol on state-mutating endpoints, exposing the system to duplicate processing and race-condition mutations during client retry storms.

# System Design Audit — Inventory

**Generated:** 2026-10-03T10:11:37+00:00
**Target:** D:\SDAT\tests\fixtures\fastapi_project
=======
# System Design Audit — Inventory

**Generated:** 2026-10-02T04:50:40+00:00
**Target:** D:\system-design-tool
>>>>>>> origin/main
**SDAT version:** 0.1.0

> This report lists system-design concepts that are **already implemented** in the project,
> along with evidence and confidence scores.

---

<<<<<<< HEAD
## Backend

### Authentication Middleware Enforcement
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:37`
    ```text
    class SecuritySettings(BaseModel): """Authentication and secret settings."""
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:42`
    ```text
    vault
    ```

### Backend Secret Hygiene & Transport Security
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.92/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:7`
    ```text
    from dotenv import load_dotenv
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:11`
    ```text
    load_dotenv()
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    jwt_secret_key: str = Field(default_factory=lambda: os.getenv("JWT_SECRET_KEY", "fallback_secret"))
    ```

### Parameterized Database Queries & Injection Prevention
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:15`
    ```text
    pool
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:21`
    ```text
    pool_size
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:22`
    ```text
    max_overflow
    ```

### API Route Structuring & Handler Separation
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.95/1.0
- **Evidence:**
  - `D:\SDAT\tests\fixtures\fastapi_project\main.py:75`
    ```text
    GET /health
    ```
  - `D:\SDAT\tests\fixtures\fastapi_project\main.py:75`
    ```text
    GET /health
    ```
  - `D:\SDAT\tests\fixtures\fastapi_project\main.py:75`
    ```text
    GET /health
    ```
  - `D:\SDAT\tests\fixtures\fastapi_project\main.py:76`
    ```text
    GET /healthz
    ```
  - `D:\SDAT\tests\fixtures\fastapi_project\main.py:76`
    ```text
    GET /healthz
    ```

### Authorization & Privilege Enforcement
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:107`
    ```text
    role-based
    ```

### Bounded Client & External Call Timeouts
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:23`
    ```text
    pool_timeout: int = Field(default=30)
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:38`
    ```text
    payment_circuit_breaker = pybreaker.CircuitBreaker( fail_max=5, reset_timeout=30, name="payment_gateway_breaker", )
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:53`
    ```text
    with httpx.Client(timeout=10.0) as client:
    ```

### Database Connection Pooling
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.92/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:14`
    ```text
    class DatabaseSettings(BaseModel): """Database connection and pooling parameters."""
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:21`
    ```text
    pool_size: int = Field(default=20)
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:23`
    ```text
    pool_timeout: int = Field(default=30)
    ```

### Graceful Degradation & Circuit Breaking
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:13`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:38`
    ```text
    CircuitBreaker
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:15`
    ```text
    from tenacity
    ```

### Retry Architecture with Exponential Backoff & Jitter
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:15`
    ```text
    from tenacity import retry, stop_after_attempt, wait_exponential
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:15`
    ```text
    from tenacity import retry, stop_after_attempt, wait_exponential
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:15`
    ```text
    from tenacity import retry, stop_after_attempt, wait_exponential
    ```

### Schema-Based Input Validation
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    from pydantic import BaseModel, Field
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    from pydantic import BaseModel, Field
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    from pydantic
    ```

### Backend Caching with Explicit TTL
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.95/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:80`
    ```text
    cache_set(cache_key, [r.model_dump() for r in results], ttl=60)
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:34`
    ```text
    redis_client.set(key, json.dumps(data), ex=ttl)
    ```

### Non-Blocking Execution & Serialization Efficiency
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:15`
    ```text
    pool
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:21`
    ```text
    pool_size
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:22`
    ```text
    max_overflow
    ```

### Structured Error Handling & Exception Envelopes
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:61`
    ```text
    try:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:72`
    ```text
    try:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:51`
    ```text
    try:
    ```

### Structured Logging & Correlation IDs
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.90/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:20`
    ```text
    from .observability import HTTP_REQUESTS_TOTAL, REQUEST_DURATION_SECONDS, logger
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:5`
    ```text
    import logging
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:8`
    ```text
    from opentelemetry import trace
    ```

=======
>>>>>>> origin/main
## Data

### Backup & Recovery
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:86`
    ```text
    database_backup
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:89`
    ```text
    pg_dump
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:87`
=======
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
>>>>>>> origin/main
    ```text
    snapshot
    ```
- **Recommendation:** Document and automate database backups (pg_dump, mongodump, snapshots, PITR).

### Database Migrations
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:80`
    ```text
    from alembic
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:82`
    ```text
    alembic
    ```
=======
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
>>>>>>> origin/main
- **Recommendation:** Use a migration tool (Alembic, Flyway, Prisma Migrate, Django migrations) to evolve schemas safely.

### ORM / Query Builder
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:8`
    ```text
    from sqlalchemy
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:18`
    ```text
    declarative_base
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:22`
    ```text
    SQLAlchemy
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:9`
    ```text
    from sqlalchemy
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Use an ORM (SQLAlchemy, Prisma, TypeORM, Sequelize) to avoid SQL injection and gain schema tooling.

### Database Indexing Strategy
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:38`
    ```text
    index=True
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:48`
    ```text
    Index(
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:39`
    ```text
    unique=True
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:47`
=======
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
>>>>>>> origin/main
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
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:66`
    ```text
    on:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:93`
    ```text
    on:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:64`
    ```text
    on:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:87`
    ```text
    on:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:1`
    ```text
    services:
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Set up a CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins) to automate testing and deployment.

### Containerisation
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:1`
    ```text
    services:
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Containerise the application with Docker for reproducible builds and environment parity.

### Health Checks
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:75`
    ```text
    /health
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:77`
    ```text
    def health
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:82`
    ```text
    /ready
    ```
- **Recommendation:** Add /health and /ready endpoints for orchestrator health checks.

=======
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

>>>>>>> origin/main
### Infrastructure as Code
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:62`
    ```text
    type:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:1`
    ```text
    schema
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:53`
    ```text
    type:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:69`
    ```text
    type:
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Use Infrastructure as Code (Terraform, CloudFormation, Pulumi) for reproducible infrastructure.

## Foundation

<<<<<<< HEAD
### Authentication
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:11`
    ```text
    jwt
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:87`
    ```text
    JWT
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:88`
    ```text
    create_access_token
    ```
- **Recommendation:** Implement authentication using JWT, OAuth, sessions, or a dedicated auth library.

=======
>>>>>>> origin/main
### Authorization
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:107`
    ```text
    role-based
    ```
=======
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
>>>>>>> origin/main
- **Recommendation:** Add role-based or attribute-based access control (RBAC/ABAC).

### Environment Configuration
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:7`
    ```text
    from dotenv
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:39`
    ```text
    os.getenv
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Use python-dotenv or os.environ to manage configuration. Never hard-code secrets.

### Input Validation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:8`
    ```text
    from pydantic
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:8`
    ```text
    from pydantic
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:91`
    ```text
    if not order:
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Add input validation using Pydantic, Zod, Joi, or a validation library.

### Caching
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:14`
    ```text
    import redis
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:21`
    ```text
    redis.from_url
    ```
- **Recommendation:** Add a caching layer (Redis, Memcached, or functools.lru_cache) to reduce latency and DB load.

### Centralised Error Handling
=======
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
>>>>>>> origin/main
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:61`
    ```text
    try:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:72`
    ```text
    try:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:51`
    ```text
    try:
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:5`
    ```text
    middleware
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:16`
    ```text
    Middleware
    ```
- **Recommendation:** Add a central error handler. Avoid bare except: and print(e); use proper error handlers.
=======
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
>>>>>>> origin/main

### Structured Logging
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:5`
    ```text
    import logging
    ```
<<<<<<< HEAD
- **Recommendation:** Add structured logging (loguru, structlog, or stdlib logging with JSON formatter).

=======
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

>>>>>>> origin/main
## Observability

### Metrics & Monitoring
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:1`
    ```text
    Prometheus
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:11`
    ```text
    from prometheus
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:8`
    ```text
    from opentelemetry
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:22`
    ```text
    Counter(
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:28`
    ```text
    Histogram(
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Add metrics (Prometheus, OpenTelemetry, Datadog) using RED (Rate, Errors, Duration) or USE (Utilization, Saturation, Errors) method.

### Distributed Tracing
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:8`
    ```text
    opentelemetry
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:9`
    ```text
    TracerProvider
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:47`
    ```text
    trace.get_tracer
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:45`
    ```text
    tracer
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:18`
    ```text
    tracer
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Add distributed tracing (OpenTelemetry, Jaeger, Zipkin) to trace requests across services.

## Performance

### Database Connection Pooling
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:15`
    ```text
    pool
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:21`
    ```text
    pool_size
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:22`
    ```text
    max_overflow
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:1`
    ```text
    pool
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\database.py:25`
    ```text
    pool_size
    ```
=======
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
>>>>>>> origin/main
- **Recommendation:** Use a connection pool (SQLAlchemy pool, PgBouncer, HikariCP) for database connections.

### Async / Non-blocking I/O
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:45`
    ```text
    async def
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:52`
    ```text
    await
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:31`
    ```text
    async def
    ```
=======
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
>>>>>>> origin/main
- **Recommendation:** Consider async I/O (asyncio, promises) for I/O-bound workloads to improve throughput.

### Cursor / Offset Pagination
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:70`
    ```text
    .limit(
    ```
- **Recommendation:** Paginate all list endpoints (limit/offset or cursor-based) to avoid memory blow-ups.

=======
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

>>>>>>> origin/main
## Resilience

### Circuit Breaker
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:13`
    ```text
    pybreaker
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:38`
    ```text
    CircuitBreaker
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Add a circuit breaker (pybreaker, opossum, resilience4j) for external service calls.

### Request Timeouts
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:40`
    ```text
    timeout=
    ```
- **Recommendation:** Set explicit connect, read, and write timeouts on all HTTP clients and DB connections.

### Retry with Backoff
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:15`
    ```text
    from tenacity
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:46`
    ```text
    @retry
    ```
- **Recommendation:** Use exponential backoff with jitter (tenacity, Polly, or resilience4j). Avoid fixed-interval retries.
=======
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
>>>>>>> origin/main

## Security

### HTTPS / TLS Enforcement
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:42`
    ```text
    https://
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:36`
    ```text
    https://
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\observability.py:55`
    ```text
    https://
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:54`
    ```text
    https://
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Enforce HTTPS/TLS in production via redirects and managed certs (Let's Encrypt, ACM).

### Input Sanitisation
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\routes.py:12`
    ```text
    sanitize
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:115`
    ```text
    html.escape
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:113`
    ```text
    sanitize
    ```
- **Recommendation:** Use parameterised queries (ORM, prepared statements) to prevent SQL injection. Never concatenate user input into SQL.

### Secrets Management
- **Status:** implemented
- **Priority:** critical
- **Confidence:** 0.85/1.0
- **Evidence:**
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:42`
    ```text
    vault
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\config.py:62`
    ```text
    hvac
    ```
- **Recommendation:** Use a secrets manager (Vault, AWS Secrets Manager, Azure KeyVault) instead of .env files in production.

### CORS Policy
=======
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
>>>>>>> origin/main
- **Status:** implemented
- **Priority:** high
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:5`
    ```text
    CORS
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:16`
    ```text
    CORSMiddleware
    ```
- **Recommendation:** Configure CORS with an explicit allowlist of origins. Avoid Access-Control-Allow-Origin: *.
=======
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
>>>>>>> origin/main

## Streaming

### Message Broker
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:12`
    ```text
    pika
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:68`
    ```text
    RabbitMQ
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\services.py:72`
    ```text
    BlockingConnection
=======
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
>>>>>>> origin/main
    ```
- **Recommendation:** Use a message broker (Kafka, RabbitMQ, NATS, Redis Streams) to decouple producers and consumers.

### WebSocket Support
- **Status:** implemented
- **Priority:** medium
- **Confidence:** 0.85/1.0
- **Evidence:**
<<<<<<< HEAD
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:54`
    ```text
    serve(
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:8`
    ```text
    WebSocket
    ```
  - `D:\system-design-tool\tests\fixtures\fastapi_project\main.py:94`
    ```text
    websocket
    ```
=======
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
>>>>>>> origin/main
- **Recommendation:** Add WebSocket support (ws, Socket.IO, FastAPI WebSocket) for real-time bidirectional communication.


---
*Generated by SDAT — System Design Audit Tool*


---

## SDAT Internal Observability & Telemetry

<<<<<<< HEAD
- **Audit Total Duration:** 588.42 ms
- **Peak Memory Usage:** 1.53 MB
- **Scanner Processing:** 0.00 ms across 0 scanners
- **Evidence Pipeline:** 387 raw facts $\rightarrow$ 387 correlated $\rightarrow$ 45 concept bundles (376.50 ms)
- **Agent Swarm Duration:** 0.00 ms across 0 evaluated agents
- **Agent Health & Failures:** 0 failures, 0 retries
- **Cache Performance:** 8 hits, 0 misses (100.0% hit rate)
=======
- **Audit Total Duration:** 24103.93 ms
- **Peak Memory Usage:** 17.90 MB
- **Scanner Processing:** 0.00 ms across 0 scanners
- **Evidence Pipeline:** 6607 raw facts $\rightarrow$ 6556 correlated $\rightarrow$ 79 concept bundles (9199.88 ms)
- **Agent Swarm Duration:** 856.93 ms across 2 evaluated agents
- **Agent Health & Failures:** 0 failures, 0 retries
- **Cache Performance:** 121 hits, 2 misses (98.4% hit rate)
>>>>>>> origin/main
- **AI Resilience:** 0 AI failures, 0 research failures
- **Report Generation:** 0.00 ms
