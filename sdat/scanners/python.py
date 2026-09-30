"""Python file scanner — emits signals from Python source files.

The scanner reads Python files and produces ``FileSignals`` objects
containing pattern-matched signals for system-design concepts.

Signal IDs follow the pattern: ``{concept_id}.{kind}.{pattern-name}``
but the emitted Signal uses the existing sdat.models.Signal format with
concept_id, kind (SignalKind), file_path, line_range, evidence, confidence.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Set

from sdat.models import FileSignals, Signal, SignalKind


# ─────────────────────────────────────────────────────────────────────────────
# Pattern definitions — each (concept_id, signal_kind, regex, language_tag)
# ─────────────────────────────────────────────────────────────────────────────

# Foundation: Environment Configuration
FOUNDATION_CONFIG_PATTERNS: List[tuple] = [
    ("foundation.config", SignalKind.PRESENCE, re.compile(r"from\s+dotenv|import\s+dotenv|load_dotenv"), "python"),
    ("foundation.config", SignalKind.PRESENCE, re.compile(r"os\.environ|os\.getenv|getenv"), "python"),
    ("foundation.config", SignalKind.PRESENCE, re.compile(r"from\s+os\s+import\s+environ"), "python"),
]

FOUNDATION_CONFIG_ABSENCE = "foundation.config"
HARDCODED_SECRET_RE = re.compile(
    r"(?:api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]{8,}['\"]",
    re.IGNORECASE,
)

# Foundation: Logging
FOUNDATION_LOGGING_PATTERNS: List[tuple] = [
    ("foundation.logging", SignalKind.PRESENCE, re.compile(r"import\s+logging|from\s+logging"), "python"),
    ("foundation.logging", SignalKind.PRESENCE, re.compile(r"from\s+loguru|import\s+loguru"), "python"),
    ("foundation.logging", SignalKind.PRESENCE, re.compile(r"from\s+structlog|import\s+structlog"), "python"),
    ("foundation.logging", SignalKind.PRESENCE, re.compile(r"class\s+\w*Logger\w*"), "python"),
]

# Foundation: Caching
FOUNDATION_CACHING_PATTERNS: List[tuple] = [
    ("foundation.caching", SignalKind.PRESENCE, re.compile(r"from\s+redis|import\s+redis|redis\.Redis|redis\.StrictRedis|redis\.from_url"), "python"),
    ("foundation.caching", SignalKind.PRESENCE, re.compile(r"from\s+memcache|import\s+memcache|pylibmc|pymemcache"), "python"),
    ("foundation.caching", SignalKind.PRESENCE, re.compile(r"lru_cache|functools\.lru_cache|@cache|@lru_cache"), "python"),
]

# Foundation: Error Handling
FOUNDATION_ERROR_HANDLING_PATTERNS: List[tuple] = [
    ("foundation.error-handling", SignalKind.PRESENCE, re.compile(r"@.*errorhandler|register_error_handler"), "python"),
    ("foundation.error-handling", SignalKind.PRESENCE, re.compile(r"try\s*:"), "python"),
    ("foundation.error-handling", SignalKind.PRESENCE, re.compile(r"middleware|Middleware"), "python"),
    ("foundation.error-handling", SignalKind.PRESENCE, re.compile(r"class\s+\w*Error\w*|class\s+\w*Exception\w*"), "python"),
]
BARE_EXCEPT_RE = re.compile(r"except\s*:")
PRINT_EXCEPTION_RE = re.compile(r"print\(.*[Ee]xception|print\(.*[Ee]rror")

# Foundation: Validation
FOUNDATION_VALIDATION_PATTERNS: List[tuple] = [
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"from\s+pydantic|import\s+pydantic|BaseModel"), "python"),
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"from\s+zod|import\s+.*zod|z\.object|z\.string"), "python"),
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"from\s+joi|import\s+joi|Joi\."), "python"),
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"from\s+validator|import\s+validator"), "python"),
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"from\s+class-validator|import\s+class_validator|@IsString"), "python"),
    ("foundation.validation", SignalKind.PRESENCE, re.compile(r"if\s+not\s+\w+\s*:|if\s+\w+\s+is\s+None"), "python"),
]

# Foundation: Auth
FOUNDATION_AUTH_PATTERNS: List[tuple] = [
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"jwt|JWT|pyjwt|create_access_token|decode_token"), "python"),
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"oauth|OAuth|authlib|requests_oauthlib"), "python"),
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"passport|passport-|Passport"), "python"),
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"session\[|Session\(|from\s+flask.*session"), "python"),
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"bcrypt|generate_password_hash|check_password_hash"), "python"),
    ("foundation.auth", SignalKind.PRESENCE, re.compile(r"argon2|phc.wrapper|argon2cffi"), "python"),
]
PLAINTEXT_PW_RE = re.compile(r"password\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE)

# Foundation: Authorization
FOUNDATION_AUTHORIZATION_PATTERNS: List[tuple] = [
    ("foundation.authorization", SignalKind.PRESENCE, re.compile(r"rbac|RBAC|role.based"), "python"),
    ("foundation.authorization", SignalKind.PRESENCE, re.compile(r"casbin|Casbin|Enforcer"), "python"),
    ("foundation.authorization", SignalKind.PRESENCE, re.compile(r"@policy|require.*policy|zanzibar"), "python"),
    ("foundation.authorization", SignalKind.PRESENCE, re.compile(r"role\s*==|has_role|is_admin|is_authorized"), "python"),
    ("foundation.authorization", SignalKind.PRESENCE, re.compile(r"@permission|@requires|@guard"), "python"),
]

# Foundation: Rate Limiting
FOUNDATION_RATE_LIMITING_PATTERNS: List[tuple] = [
    ("foundation.rate-limiting", SignalKind.PRESENCE, re.compile(r"express-rate-limit|express_rate_limit|RateLimit"), "python"),
    ("foundation.rate-limiting", SignalKind.PRESENCE, re.compile(r"slowapi|Limiter|@limiter\.limit"), "python"),
    ("foundation.rate-limiting", SignalKind.PRESENCE, re.compile(r"ratelimit|DjangoRatelimit|@ratelimit"), "python"),
    ("foundation.rate-limiting", SignalKind.PRESENCE, re.compile(r"throttle|Throttle|SimpleRateThrottle"), "python"),
]

# Data: ORM
DATA_ORM_PATTERNS: List[tuple] = [
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+sqlalchemy|import\s+sqlalchemy|SQLAlchemy|declarative_base"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+prisma|import\s+prisma|@prisma\.client|PrismaClient"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+typeorm|import\s+typeorm|TypeORM|createConnection"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+sequelize|import\s+sequelize|new\s+Sequelize"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+illuminate|import\s+illuminate|Eloquent|Schema::"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+gorm|import\s+gorm|gorm\.Open"), "python"),
    ("data.orm", SignalKind.PRESENCE, re.compile(r"from\s+django\.db|models\.Model|class\s+\w+\(models\.Model\)"), "python"),
]
RAW_SQL_CONCAT_RE = re.compile(r"execute\([^)]*\+|raw\([^)]*\+|f['\"]SELECT|f['\"]INSERT|f['\"]UPDATE|f['\"]DELETE", re.IGNORECASE)

# Data: Migrations
DATA_MIGRATIONS_PATTERNS: List[tuple] = [
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"alembic|from\s+alembic"), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"flyway|Flyway"), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"liquibase|Liquibase"), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"knex|knex migrate|\.migrate\("), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"prisma migrate|prisma\s+migrate"), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"manage\.py\s+migrate|migrate\("), "python"),
    ("data.migrations", SignalKind.PRESENCE, re.compile(r"migrations/|/migrations/"), "python"),
]

# Data: Indexing
DATA_INDEXING_PATTERNS: List[tuple] = [
    ("data.indexing", SignalKind.PRESENCE, re.compile(r"index\s*=\s*True|Index\(|unique_index|add_index"), "python"),
    ("data.indexing", SignalKind.PRESENCE, re.compile(r"CREATE\s+INDEX|createIndex|add_index"), "python"),
    ("data.indexing", SignalKind.PRESENCE, re.compile(r"unique\s*=\s*True|unique_index|UNIQUE"), "python"),
    ("data.indexing", SignalKind.PRESENCE, re.compile(r"__table_args__|@index|Index\("), "python"),
]

# Security: CORS
SECURITY_CORS_PATTERNS: List[tuple] = [
    ("security.cors", SignalKind.PRESENCE, re.compile(r"CORSMiddleware|cors\(|CORS|Access-Control-Allow-Origin"), "python"),
    ("security.cors", SignalKind.PRESENCE, re.compile(r"from\s+fastapi\.middleware|CORSMiddleware"), "python"),
    ("security.cors", SignalKind.PRESENCE, re.compile(r"cors\(\)|require\(.*cors|Access-Control-Allow-Origin"), "python"),
]
WILDCARD_CORS_RE = re.compile(r"\*\s*,\s*origin|Access-Control-Allow-Origin.*\*", re.IGNORECASE)

# Security: Headers
SECURITY_HEADERS_PATTERNS: List[tuple] = [
    ("security.headers", SignalKind.PRESENCE, re.compile(r"helmet|Helmet"), "python"),
    ("security.headers", SignalKind.PRESENCE, re.compile(r"Strict-Transport-Security|HSTS|forceSSL"), "python"),
    ("security.headers", SignalKind.PRESENCE, re.compile(r"Content-Security-Policy|CSP|helmet\.contentSecurityPolicy"), "python"),
    ("security.headers", SignalKind.PRESENCE, re.compile(r"X-Frame-Options|frame-ancestors"), "python"),
]

# Security: Dependency scan
SECURITY_DEPENDENCY_SCAN_PATTERNS: List[tuple] = [
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"snyk|\.snyk"), "python"),
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"dependabot|Dependabot"), "python"),
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"pip-audit|pip_audit"), "python"),
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"trivy|Trivy"), "python"),
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"npm\s+audit"), "python"),
    ("security.dependency-scan", SignalKind.PRESENCE, re.compile(r"safety\s+check"), "python"),
]

# Observability: Metrics
OBS_METRICS_PATTERNS: List[tuple] = [
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"prometheus|Prometheus|prometheus_client|from\s+prometheus"), "python"),
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"datadog|ddtrace|from\s+datadog"), "python"),
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"newrelic|newrelic\.agent"), "python"),
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"statsd|datadog\.statsd|from\s+statsd"), "python"),
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"opentelemetry|OTEL|from\s+opentelemetry"), "python"),
    ("observability.metrics", SignalKind.PRESENCE, re.compile(r"metrics\s*=|Counter\(|Histogram\(|Gauge\("), "python"),
]

# Observability: Tracing
OBS_TRACING_PATTERNS: List[tuple] = [
    ("observability.tracing", SignalKind.PRESENCE, re.compile(r"opentelemetry|trace\.get_tracer|TracerProvider"), "python"),
    ("observability.tracing", SignalKind.PRESENCE, re.compile(r"jaeger|Jaeger|from\s+jaeger"), "python"),
    ("observability.tracing", SignalKind.PRESENCE, re.compile(r"zipkin|Zipkin|from\s+zipkin"), "python"),
    ("observability.tracing", SignalKind.PRESENCE, re.compile(r"tracer|Tracer|start_span|trace_id"), "python"),
    ("observability.tracing", SignalKind.PRESENCE, re.compile(r"start_span|Span\(|current_span"), "python"),
]

# Observability: Alerting
OBS_ALERTING_PATTERNS: List[tuple] = [
    ("observability.alerting", SignalKind.PRESENCE, re.compile(r"alertmanager|Alertmanager"), "python"),
    ("observability.alerting", SignalKind.PRESENCE, re.compile(r"pagerduty|PagerDuty|pypagerduty"), "python"),
    ("observability.alerting", SignalKind.PRESENCE, re.compile(r"opsgenie|OpsGenie"), "python"),
    ("observability.alerting", SignalKind.PRESENCE, re.compile(r"alert\(|send_alert|raise.*alert"), "python"),
    ("observability.alerting", SignalKind.PRESENCE, re.compile(r"slo|SLI|error_budget"), "python"),
]

# Resilience: Circuit Breaker
RES_CIRCUIT_BREAKER_PATTERNS: List[tuple] = [
    ("resilience.circuit-breaker", SignalKind.PRESENCE, re.compile(r"pybreaker|CircuitBreaker|breaker\("), "python"),
    ("resilience.circuit-breaker", SignalKind.PRESENCE, re.compile(r"opossum|Opossum|Monkey"), "python"),
    ("resilience.circuit-breaker", SignalKind.PRESENCE, re.compile(r"hystrix|Hystrix"), "python"),
    ("resilience.circuit-breaker", SignalKind.PRESENCE, re.compile(r"resilience4j|CircuitBreaker"), "python"),
    ("resilience.circuit-breaker", SignalKind.PRESENCE, re.compile(r"@breaker|@circuit_breaker"), "python"),
]

# Resilience: Retries
RES_RETRIES_PATTERNS: List[tuple] = [
    ("resilience.retries", SignalKind.PRESENCE, re.compile(r"from\s+tenacity|import\s+tenacity|@retry|stop_after_attempt"), "python"),
    ("resilience.retries", SignalKind.PRESENCE, re.compile(r"backoff|@backoff|backoff\.on_exception"), "python"),
    ("resilience.retries", SignalKind.PRESENCE, re.compile(r"@retry|retrying\.retry|retry\("), "python"),
    ("resilience.retries", SignalKind.PRESENCE, re.compile(r"exponential|backoff\.expo|exp\.jitter"), "python"),
]
FIXED_RETRY_RE = re.compile(r"time\.sleep\(\d+\)", re.IGNORECASE)

# Resilience: Timeouts
RES_TIMEOUTS_PATTERNS: List[tuple] = [
    ("resilience.timeouts", SignalKind.PRESENCE, re.compile(r"timeout\s*=|Timeout\(|timeout="), "python"),
    ("resilience.timeouts", SignalKind.PRESENCE, re.compile(r"read_timeout|readTimeout"), "python"),
    ("resilience.timeouts", SignalKind.PRESENCE, re.compile(r"connect_timeout|connectTimeout"), "python"),
]

# Resilience: Dead Letter Queue
RES_DEAD_LETTER_PATTERNS: List[tuple] = [
    ("resilience.dead-letter", SignalKind.PRESENCE, re.compile(r"dlq|DLQ|dead.letter|dead_letter_queue"), "python"),
    ("resilience.dead-letter", SignalKind.PRESENCE, re.compile(r"dead.letter.queue|dead_letter"), "python"),
    ("resilience.dead-letter", SignalKind.PRESENCE, re.compile(r"dead_letter|DeadLetter"), "python"),
    ("resilience.dead-letter", SignalKind.PRESENCE, re.compile(r"requeue|re-queue|nack.*requeue"), "python"),
]

# Deployment: Containers
DEPLOY_CONTAINERS_PATTERNS: List[tuple] = [
    ("deployment.containers", SignalKind.PRESENCE, re.compile(r"Dockerfile|FROM\s+\w+"), "python"),
    ("deployment.containers", SignalKind.PRESENCE, re.compile(r"docker-compose|services:|version:"), "python"),
    ("deployment.containers", SignalKind.PRESENCE, re.compile(r"\.dockerignore"), "python"),
]

# Deployment: Orchestration
DEPLOY_ORCHESTRATION_PATTERNS: List[tuple] = [
    ("deployment.orchestration", SignalKind.PRESENCE, re.compile(r"kind:|apiVersion:|kubectl|kubernetes"), "python"),
    ("deployment.orchestration", SignalKind.PRESENCE, re.compile(r"chart:|Chart\.yaml|helm|Helm"), "python"),
    ("deployment.orchestration", SignalKind.PRESENCE, re.compile(r"argo|Argo|workflow"), "python"),
    ("deployment.orchestration", SignalKind.PRESENCE, re.compile(r"ecs|ECS|taskDefinition"), "python"),
]

# Deployment: CI/CD
DEPLOY_CI_CD_PATTERNS: List[tuple] = [
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"on:|jobs:|steps:|uses:|github/actions"), "python"),
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"stages:|image:|script:|gitlab-ci\.yml"), "python"),
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"pipeline|agent|stages|Jenkinsfile"), "python"),
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"version:|jobs:|steps:|circleci"), "python"),
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"trigger:|pool:|steps:|azure-pipelines"), "python"),
    ("deployment.ci-cd", SignalKind.PRESENCE, re.compile(r"docker-compose|services:|build:"), "python"),
]

# Deployment: IaC
DEPLOY_IAAC_PATTERNS: List[tuple] = [
    ("deployment.iaac", SignalKind.PRESENCE, re.compile(r"terraform|provider\s+\"|resource\s+\"|\.tf"), "python"),
    ("deployment.iaac", SignalKind.PRESENCE, re.compile(r"AWS::|AWSTemplateFormatVersion|Resources:|Type:"), "python"),
    ("deployment.iaac", SignalKind.PRESENCE, re.compile(r"pulumi|new\s+\w+\.\w+"), "python"),
    ("deployment.iaac", SignalKind.PRESENCE, re.compile(r"schema|contentVersion|\$schema|type:"), "python"),
    ("deployment.iaac", SignalKind.PRESENCE, re.compile(r"bicep|param\s+\w+|resource\s+\w+"), "python"),
]

# Deployment: Health Checks
DEPLOY_HEALTHCHECKS_PATTERNS: List[tuple] = [
    ("deployment.healthchecks", SignalKind.PRESENCE, re.compile(r"/health|health\(\)|def\s+health"), "python"),
    ("deployment.healthchecks", SignalKind.PRESENCE, re.compile(r"/ready|readiness\(\)|def\s+ready"), "python"),
    ("deployment.healthchecks", SignalKind.PRESENCE, re.compile(r"/live|liveness\(\)|def\s+live"), "python"),
]

# Performance: Connection Pool
PERF_CONNECTION_POOL_PATTERNS: List[tuple] = [
    ("performance.connection-pool", SignalKind.PRESENCE, re.compile(r"pool|pool_size|pooling|pool_connections|pool_maxsize"), "python"),
    ("performance.connection-pool", SignalKind.PRESENCE, re.compile(r"pool_size|poolsize|maxsize|max_overflow"), "python"),
    ("performance.connection-pool", SignalKind.PRESENCE, re.compile(r"pgbouncer|PGBouncer|pool_mode"), "python"),
    ("performance.connection-pool", SignalKind.PRESENCE, re.compile(r"connection_pool|ConnectionPool|create_engine"), "python"),
]

# Performance: Async
PERF_ASYNC_PATTERNS: List[tuple] = [
    ("performance.async", SignalKind.PRESENCE, re.compile(r"async\s+def"), "python"),
    ("performance.async", SignalKind.PRESENCE, re.compile(r"\bawait\b"), "python"),
    ("performance.async", SignalKind.PRESENCE, re.compile(r"asyncio|from\s+asyncio|import\s+asyncio"), "python"),
    ("performance.async", SignalKind.PRESENCE, re.compile(r"Promise|new\s+Promise|async\s+function"), "python"),
    ("performance.async", SignalKind.PRESENCE, re.compile(r"event.?loop|EventLoop|uvloop|trio"), "python"),
]

# Performance: Pagination
PERF_PAGINATION_PATTERNS: List[tuple] = [
    ("performance.pagination", SignalKind.PRESENCE, re.compile(r"limit\s*=|LIMIT\s+\d|\.limit\("), "python"),
    ("performance.pagination", SignalKind.PRESENCE, re.compile(r"offset\s*=|OFFSET\s+\d|\.offset\("), "python"),
    ("performance.pagination", SignalKind.PRESENCE, re.compile(r"cursor|Cursor|next_cursor|page_token"), "python"),
    ("performance.pagination", SignalKind.PRESENCE, re.compile(r"page\s*=|page_size|per_page"), "python"),
]

# Performance: CDN
PERF_CDN_PATTERNS: List[tuple] = [
    ("performance.cdn", SignalKind.PRESENCE, re.compile(r"cloudfront|CloudFront"), "python"),
    ("performance.cdn", SignalKind.PRESENCE, re.compile(r"cloudflare|Cloudflare|cf-cache-status"), "python"),
    ("performance.cdn", SignalKind.PRESENCE, re.compile(r"fastly|Fastly|fastly\.com"), "python"),
    ("performance.cdn", SignalKind.PRESENCE, re.compile(r"akamai|Akamai|akamaihd"), "python"),
]

# Streaming: Message Broker
STREAM_MSG_BROKER_PATTERNS: List[tuple] = [
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"kafka|Kafka|KafkaProducer|KafkaConsumer|confluent"), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"rabbitmq|RabbitMQ|pika|amqp\.lib|BlockingConnection"), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"nats|NATS|nats\.py|asyncio_nats"), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"pulsar|Pulsar|pulsar-client"), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"pubsub|PubSub|redis\.pubsub|xadd"), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"boto3.*sqs|SQS|sqs\."), "python"),
    ("streaming.message-broker", SignalKind.PRESENCE, re.compile(r"azure\.servicebus|ServiceBusClient"), "python"),
]

# Streaming: WebSockets
STREAM_WEBSOCKETS_PATTERNS: List[tuple] = [
    ("streaming.websockets", SignalKind.PRESENCE, re.compile(r"from\s+websockets|import\s+websockets|serve\("), "python"),
    ("streaming.websockets", SignalKind.PRESENCE, re.compile(r"socket\.io|socketio|Socket\.IO"), "python"),
    ("streaming.websockets", SignalKind.PRESENCE, re.compile(r"WebSocket|websocket|fastapi.*websocket"), "python"),
    ("streaming.websockets", SignalKind.PRESENCE, re.compile(r"new\s+WebSocket|WebSocket\(|import\s+\{\s*WebSocket"), "python"),
]

# Streaming: Event Streaming
STREAM_EVENT_STREAMING_PATTERNS: List[tuple] = [
    ("streaming.event-streaming", SignalKind.PRESENCE, re.compile(r"kafka|Kafka|consumer_group|consumer-group"), "python"),
    ("streaming.event-streaming", SignalKind.PRESENCE, re.compile(r"pulsar|Pulsar"), "python"),
    ("streaming.event-streaming", SignalKind.PRESENCE, re.compile(r"kinesis|Kinesis"), "python"),
    ("streaming.event-streaming", SignalKind.PRESENCE, re.compile(r"consumer.group|consumer_group|ConsumerGroup"), "python"),
]

# Streaming: WebRTC
STREAM_WEBRTC_PATTERNS: List[tuple] = [
    ("streaming.webrtc", SignalKind.PRESENCE, re.compile(r"RTCPeerConnection|webrtc|getUserMedia"), "python"),
    ("streaming.webrtc", SignalKind.PRESENCE, re.compile(r"mediasoup|Mediasoup|createWebRtcTransport"), "python"),
    ("streaming.webrtc", SignalKind.PRESENCE, re.compile(r"livekit|LiveKit"), "python"),
    ("streaming.webrtc", SignalKind.PRESENCE, re.compile(r"janus|Janus|janus-gateway"), "python"),
]

# Streaming: Live Streaming
STREAM_LIVE_STREAMING_PATTERNS: List[tuple] = [
    ("streaming.live-streaming", SignalKind.PRESENCE, re.compile(r"rtmp|RTMP|rtmp://"), "python"),
    ("streaming.live-streaming", SignalKind.PRESENCE, re.compile(r"\.m3u8|HLS|master\.m3u8"), "python"),
    ("streaming.live-streaming", SignalKind.PRESENCE, re.compile(r"dash|DASH|mpd"), "python"),
    ("streaming.live-streaming", SignalKind.PRESENCE, re.compile(r"ffmpeg|transcode|encode|H\.264|H\.265|hevc"), "python"),
    ("streaming.live-streaming", SignalKind.PRESENCE, re.compile(r"ffmpeg|ffprobe"), "python"),
]

# ML: NLP
ML_NLP_PATTERNS: List[tuple] = [
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"transformers|AutoModel|AutoTokenizer|from_pretrained"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"spacy|spacy\.load|nlp\s*="), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"nltk|from\s+nltk"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"openai|anthropic|gpt|claude|gemini|llm"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"bert|BERT|Roberta|DistilBert"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"embedding|Embedding|sentence.?transformer"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"langchain|LangChain|from\s+langchain"), "python"),
    ("ml.nlp", SignalKind.PRESENCE, re.compile(r"llama.?index|LlamaIndex|from\s+llama_index"), "python"),
]

# ML: Transformers Architecture
ML_TRANSFORMERS_PATTERNS: List[tuple] = [
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"class\s+Transformer|Transformer\(|nn\.Transformer"), "python"),
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"attention|Attention|scaled_dot_product|multi.head"), "python"),
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"self\.attention|self_attn|self-attention"), "python"),
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"multi.head|MultiHead|num_heads|n_head"), "python"),
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"class\s+Encoder|EncoderLayer|nn\.TransformerEncoder"), "python"),
    ("ml.transformers", SignalKind.PRESENCE, re.compile(r"class\s+Decoder|DecoderLayer|nn\.TransformerDecoder"), "python"),
]

# ML: MLOps
ML_MLOPS_PATTERNS: List[tuple] = [
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"mlops|MLOps|mlflow|kubeflow"), "python"),
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"train\(|\.fit\(|train_step|training_step"), "python"),
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"evaluate|\.eval\(|eval_step|metrics\.compute"), "python"),
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"model.registry|model_registry|register_model"), "python"),
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"drift|concept.drift|data.drift|evidently"), "python"),
    ("ml.mlops", SignalKind.PRESENCE, re.compile(r"kubeflow|Kubeflow"), "python"),
]

# ML: Model Serving
ML_MODEL_SERVING_PATTERNS: List[tuple] = [
    ("ml.model-serving", SignalKind.PRESENCE, re.compile(r"torchserve|TorchServe"), "python"),
    ("ml.model-serving", SignalKind.PRESENCE, re.compile(r"triton|Triton|tritonserver"), "python"),
    ("ml.model-serving", SignalKind.PRESENCE, re.compile(r"mlflow|MLflow"), "python"),
    ("ml.model-serving", SignalKind.PRESENCE, re.compile(r"bentoml|BentoML"), "python"),
    ("ml.model-serving", SignalKind.PRESENCE, re.compile(r"def\s+predict|\.predict\("), "python"),
]

# ML: Feature Store
ML_FEATURE_STORE_PATTERNS: List[tuple] = [
    ("ml.feature-store", SignalKind.PRESENCE, re.compile(r"feast|Feast|feature_store|FeatureStore"), "python"),
    ("ml.feature-store", SignalKind.PRESENCE, re.compile(r"tecton|Tecton"), "python"),
    ("ml.feature-store", SignalKind.PRESENCE, re.compile(r"feature.store|FeatureView"), "python"),
]

# Networking: Proxy
NET_PROXY_PATTERNS: List[tuple] = [
    ("networking.proxy", SignalKind.PRESENCE, re.compile(r"nginx|Nginx|upstream|proxy_pass"), "python"),
    ("networking.proxy", SignalKind.PRESENCE, re.compile(r"traefik|Traefik"), "python"),
    ("networking.proxy", SignalKind.PRESENCE, re.compile(r"kong|Kong"), "python"),
    ("networking.proxy", SignalKind.PRESENCE, re.compile(r"envoy|Envoy|static_resources"), "python"),
    ("networking.proxy", SignalKind.PRESENCE, re.compile(r"api.gateway|api_gateway|APIGateway"), "python"),
]

# Networking: Load Balancer
NET_LOAD_BALANCER_PATTERNS: List[tuple] = [
    ("networking.load-balancer", SignalKind.PRESENCE, re.compile(r"load.balancer|load_balancer|loadBalancer"), "python"),
    ("networking.load-balancer", SignalKind.PRESENCE, re.compile(r"\blb\b|target_group|targetGroup"), "python"),
    ("networking.load-balancer", SignalKind.PRESENCE, re.compile(r"ALB|elb\.amazonaws"), "python"),
    ("networking.load-balancer", SignalKind.PRESENCE, re.compile(r"ELB|elasticloadbalancing"), "python"),
    ("networking.load-balancer", SignalKind.PRESENCE, re.compile(r"upstream\s+\w+\s*\{|proxy_pass"), "python"),
]

# Networking: Service Mesh
NET_SERVICE_MESH_PATTERNS: List[tuple] = [
    ("networking.service-mesh", SignalKind.PRESENCE, re.compile(r"istio|Istio|VirtualService|DestinationRule"), "python"),
    ("networking.service-mesh", SignalKind.PRESENCE, re.compile(r"linkerd|Linkerd|linkerd2"), "python"),
    ("networking.service-mesh", SignalKind.PRESENCE, re.compile(r"service.mesh|service_mesh|sidecar"), "python"),
]

# Networking: DNS
NET_DNS_PATTERNS: List[tuple] = [
    ("networking.dns", SignalKind.PRESENCE, re.compile(r"dns|DNS|cname"), "python"),
    ("networking.dns", SignalKind.PRESENCE, re.compile(r"consul|Consul"), "python"),
    ("networking.dns", SignalKind.PRESENCE, re.compile(r"core-dns|coredns"), "python"),
    ("networking.dns", SignalKind.PRESENCE, re.compile(r"service.discovery"), "python"),
]

# Compliance: PII
COMPLIANCE_PII_PATTERNS: List[tuple] = [
    ("compliance.pii", SignalKind.PRESENCE, re.compile(r"pii|PII|personally.identifiable"), "python"),
    ("compliance.pii", SignalKind.PRESENCE, re.compile(r"anonymize|anonymise|pseudonymize|mask\("), "python"),
    ("compliance.pii", SignalKind.PRESENCE, re.compile(r"redact|redaction"), "python"),
]

# ─────────────────────────────────────────────────────────────────────────────
# Concept groups for absence checking
# ─────────────────────────────────────────────────────────────────────────────

CONCEPT_GROUPS: list[tuple] = [
    ("foundation.config", FOUNDATION_CONFIG_PATTERNS),
    ("foundation.logging", FOUNDATION_LOGGING_PATTERNS),
    ("foundation.caching", FOUNDATION_CACHING_PATTERNS),
    ("foundation.error-handling", FOUNDATION_ERROR_HANDLING_PATTERNS),
    ("foundation.validation", FOUNDATION_VALIDATION_PATTERNS),
    ("foundation.auth", FOUNDATION_AUTH_PATTERNS),
    ("foundation.authorization", FOUNDATION_AUTHORIZATION_PATTERNS),
    ("foundation.rate-limiting", FOUNDATION_RATE_LIMITING_PATTERNS),
    ("data.orm", DATA_ORM_PATTERNS),
    ("data.migrations", DATA_MIGRATIONS_PATTERNS),
    ("data.indexing", DATA_INDEXING_PATTERNS),
    ("security.cors", SECURITY_CORS_PATTERNS),
    ("security.headers", SECURITY_HEADERS_PATTERNS),
    ("security.dependency-scan", SECURITY_DEPENDENCY_SCAN_PATTERNS),
    ("observability.metrics", OBS_METRICS_PATTERNS),
    ("observability.tracing", OBS_TRACING_PATTERNS),
    ("observability.alerting", OBS_ALERTING_PATTERNS),
    ("resilience.circuit-breaker", RES_CIRCUIT_BREAKER_PATTERNS),
    ("resilience.retries", RES_RETRIES_PATTERNS),
    ("resilience.timeouts", RES_TIMEOUTS_PATTERNS),
    ("resilience.dead-letter", RES_DEAD_LETTER_PATTERNS),
    ("deployment.containers", DEPLOY_CONTAINERS_PATTERNS),
    ("deployment.orchestration", DEPLOY_ORCHESTRATION_PATTERNS),
    ("deployment.ci-cd", DEPLOY_CI_CD_PATTERNS),
    ("deployment.iaac", DEPLOY_IAAC_PATTERNS),
    ("deployment.healthchecks", DEPLOY_HEALTHCHECKS_PATTERNS),
    ("performance.connection-pool", PERF_CONNECTION_POOL_PATTERNS),
    ("performance.async", PERF_ASYNC_PATTERNS),
    ("performance.pagination", PERF_PAGINATION_PATTERNS),
    ("performance.cdn", PERF_CDN_PATTERNS),
    ("streaming.message-broker", STREAM_MSG_BROKER_PATTERNS),
    ("streaming.websockets", STREAM_WEBSOCKETS_PATTERNS),
    ("streaming.event-streaming", STREAM_EVENT_STREAMING_PATTERNS),
    ("streaming.webrtc", STREAM_WEBRTC_PATTERNS),
    ("streaming.live-streaming", STREAM_LIVE_STREAMING_PATTERNS),
    ("ml.nlp", ML_NLP_PATTERNS),
    ("ml.transformers", ML_TRANSFORMERS_PATTERNS),
    ("ml.mlops", ML_MLOPS_PATTERNS),
    ("ml.model-serving", ML_MODEL_SERVING_PATTERNS),
    ("ml.feature-store", ML_FEATURE_STORE_PATTERNS),
    ("networking.proxy", NET_PROXY_PATTERNS),
    ("networking.load-balancer", NET_LOAD_BALANCER_PATTERNS),
    ("networking.service-mesh", NET_SERVICE_MESH_PATTERNS),
    ("networking.dns", NET_DNS_PATTERNS),
]

# Misconfiguration patterns (global scan)
MISCONFIG_PATTERNS: List[tuple] = [
    ("foundation.error-handling", SignalKind.WEAKNESS, BARE_EXCEPT_RE, "python"),
    ("foundation.error-handling", SignalKind.WEAKNESS, PRINT_EXCEPTION_RE, "python"),
    ("data.orm", SignalKind.WEAKNESS, RAW_SQL_CONCAT_RE, "python"),
    ("security.cors", SignalKind.WEAKNESS, WILDCARD_CORS_RE, "python"),
    ("security.secrets-management", SignalKind.WEAKNESS, HARDCODED_SECRET_RE, "python"),
    ("resilience.retries", SignalKind.WEAKNESS, FIXED_RETRY_RE, "python"),
    ("foundation.auth", SignalKind.WEAKNESS, PLAINTEXT_PW_RE, "python"),
]


# ─────────────────────────────────────────────────────────────────────────────
# Scanner helpers
# ─────────────────────────────────────────────────────────────────────────────

def _emit_signal(
    file_path: Path,
    concept_id: str,
    kind: SignalKind,
    match_start: int,
    match_end: int,
    total_lines: int,
    snippet: str,
    confidence: float = 0.7,
    language: str = "python",
) -> Signal:
    """Create a Signal from a regex match position."""
    line_start = content[:match_start].count("\n") + 1 if total_lines > 0 else 1
    line_end = content[:match_end].count("\n") + 1 if total_lines > 0 else 1
    return Signal(
        concept_id=concept_id,
        kind=kind,
        file_path=file_path,
        line_range=(line_start, line_end) if line_start != line_end else (line_start, line_start),
        evidence=snippet[:300],
        confidence=confidence,
        metadata={"language": language},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Python file scanner
# ─────────────────────────────────────────────────────────────────────────────

def _scan_python_file(file_path: Path) -> List[Signal]:
    """Scan a single Python file and return all signals found."""
    try:
        content = file_path.read_text(encoding="utf-8", errors="replace")
    except (OSError, PermissionError):
        return []

    signals: List[Signal] = []
    seen_evidence: Set[str] = set()

    # Phase 1: Presence patterns
    for concept_id, patterns in CONCEPT_GROUPS:
        found_any = False
        for cid, kind, regex, lang in patterns:
            for m in regex.finditer(content):
                found_any = True
                evid = f"{cid}:{m.group(0)[:40]}"
                if evid not in seen_evidence:
                    seen_evidence.add(evid)
                    line_start = content[: m.start()].count("\n") + 1
                    line_end = content[: m.end()].count("\n") + 1
                    signals.append(Signal(
                        concept_id=cid,
                        kind=SignalKind.PRESENCE,
                        file_path=file_path,
                        line_range=(line_start, line_end),
                        evidence=m.group(0)[:300],
                        confidence=0.7,
                        metadata={"language": lang},
                    ))

        # Emit absence signal if no presence found
        if not found_any:
            signals.append(Signal(
                concept_id=concept_id,
                kind=SignalKind.ABSENCE,
                file_path=file_path,
                line_range=(1, 1),
                evidence="(not found in this file)",
                confidence=0.3,
                metadata={"language": "python"},
            ))

    # Phase 2: Misconfiguration patterns
    for concept_id, kind, regex, lang in MISCONFIG_PATTERNS:
        for m in regex.finditer(content):
            line_start = content[: m.start()].count("\n") + 1
            line_end = content[: m.end()].count("\n") + 1
            signals.append(Signal(
                concept_id=concept_id,
                kind=SignalKind.WEAKNESS,
                file_path=file_path,
                line_range=(line_start, line_end),
                evidence=f"[WEAKNESS] {m.group(0)[:250]}",
                confidence=0.6,
                metadata={"language": lang, "type": "misconfiguration"},
            ))

    return signals


# ─────────────────────────────────────────────────────────────────────────────
# File discovery
# ─────────────────────────────────────────────────────────────────────────────

def discover_python_files(target_root: str | Path, exclude_dirs: Set[str] | None = None) -> List[Path]:
    """Find all Python files under target_root."""
    if exclude_dirs is None:
        exclude_dirs = {"venv", ".venv", "__pycache__", "node_modules", ".git", "dist", "build"}
    root = Path(target_root)
    if not root.exists():
        return []
    return [
        f
        for f in root.rglob("*.py")
        if not any(part in exclude_dirs for part in f.parts)
    ]


def scan_python_project(target_root: str | Path) -> List[FileSignals]:
    """Scan a Python project and return FileSignals for all files."""
    py_files = discover_python_files(target_root)
    results: List[FileSignals] = []
    for f in py_files:
        sigs = _scan_python_file(f)
        if sigs:
            results.append(FileSignals(file=str(f), signals=sigs))
    return results
