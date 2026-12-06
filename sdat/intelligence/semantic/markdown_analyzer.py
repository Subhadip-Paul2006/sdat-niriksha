"""Semantic Markdown and Architecture Documentation Analyzer for SDAT Project Intelligence.

Parses README.md and documentation files to extract structured architectural claims
(e.g., claimed architecture patterns, databases, cache layers, message brokers, and API styles).

Invariants:
1. Claims != Facts: Documented claims are explicitly categorized as claims, never as proven implementation facts.
2. Read-only safety: Strictly parses text without executing scripts, code blocks, or links.
3. Secret Redaction: Strips API keys, passwords, and tokens from code snippets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class ArchitecturalClaimCategory(str, Enum):
    """Categorization of documented architectural claims."""

    ARCHITECTURE_STYLE = "architecture_style"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_BROKER = "message_broker"
    API_PROTOCOL = "api_protocol"
    AUTHENTICATION = "authentication"
    DEPLOYMENT = "deployment"
    EXTERNAL_SERVICE = "external_service"


class ClaimVerificationStatus(str, Enum):
    """Status resulting from comparing a claim against code/config evidence."""

    VERIFIED = "verified"
    PARTIALLY_VERIFIED = "partially_verified"
    UNVERIFIED = "unverified"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


@dataclass(frozen=True, slots=True)
class ArchitecturalClaim:
    """A structured architectural claim extracted from Markdown documentation."""

    category: ArchitecturalClaimCategory
    technology: str                    # E.g. 'PostgreSQL', 'Redis', 'Event-Driven'
    description: str
    source_file: Path
    line_range: tuple[int, int]
    confidence: float
    raw_snippet: str
    evidence_terms: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category.value,
            "technology": self.technology,
            "description": self.description,
            "source_file": str(self.source_file),
            "line_range": list(self.line_range),
            "confidence": self.confidence,
            "raw_snippet": self.raw_snippet,
            "evidence_terms": list(self.evidence_terms),
        }


# Known architectural terms and technology patterns
TECH_PATTERNS: dict[ArchitecturalClaimCategory, dict[str, list[str]]] = {
    ArchitecturalClaimCategory.ARCHITECTURE_STYLE: {
        "Clean Architecture": ["clean architecture", "onion architecture"],
        "Hexagonal Architecture": ["hexagonal architecture", "ports and adapters", "ports & adapters"],
        "Event-Driven Architecture": ["event-driven", "event driven", "eda", "event sourcing", "cqrs"],
        "Microservices": ["microservice", "microservices"],
        "Monolith": ["monolith", "modular monolith"],
        "Serverless": ["serverless", "lambda", "cloud functions"],
    },
    ArchitecturalClaimCategory.DATABASE: {
        "PostgreSQL": ["postgresql", "postgres", "psql"],
        "MySQL": ["mysql", "mariadb"],
        "MongoDB": ["mongodb", "mongo"],
        "SQLite": ["sqlite", "sqlite3"],
        "Redis": ["redis"],
        "DynamoDB": ["dynamodb"],
        "Cassandra": ["cassandra", "scylladb"],
        "Elasticsearch": ["elasticsearch", "opensearch"],
    },
    ArchitecturalClaimCategory.CACHE: {
        "Redis": ["redis cache", "redis"],
        "Memcached": ["memcached"],
    },
    ArchitecturalClaimCategory.MESSAGE_BROKER: {
        "Kafka": ["kafka", "confluent"],
        "RabbitMQ": ["rabbitmq", "amqp"],
        "NATS": ["nats", "nats.io"],
        "AWS SQS": ["sqs", "amazon sqs"],
        "Google Pub/Sub": ["pubsub", "pub/sub", "cloud pubsub"],
    },
    ArchitecturalClaimCategory.API_PROTOCOL: {
        "REST": ["rest api", "restful", "rest endpoints"],
        "GraphQL": ["graphql", "apollo"],
        "gRPC": ["grpc", "protobuf"],
        "WebSocket": ["websocket", "websockets", "ws://", "wss://"],
    },
}

SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|secret|password|token|bearer)\s*[:=]\s*['\"]?([a-zA-Z0-9_\-\.]{4,})['\"]?"
)
URI_PASSWORD_PATTERN = re.compile(
    r"://([^:]+):([^@]+)@"
)


def redact_secrets(text: str) -> str:
    """Mask secret tokens, keys, and passwords within extracted snippets."""
    t1 = SECRET_PATTERN.sub(r"\1: [REDACTED]", text)
    return URI_PASSWORD_PATTERN.sub(r"://\1:[REDACTED]@", t1)


class MarkdownAnalyzer:
    """Extracts structured architectural claims from Markdown documentation."""

    def __init__(self) -> None:
        pass

    def analyze_file(self, file_path: Path | str, content: str | None = None) -> list[ArchitecturalClaim]:
        """Analyze a Markdown document and extract structured architectural claims."""
        path = Path(file_path)
        if content is None:
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                try:
                    content = path.read_text(encoding="latin-1")
                except Exception:
                    return []
            except OSError:
                return []

        claims: list[ArchitecturalClaim] = []
        lines = content.splitlines()

        for idx, line in enumerate(lines):
            line_no = idx + 1
            lower_line = line.lower()

            for category, tech_dict in TECH_PATTERNS.items():
                for tech_name, terms in tech_dict.items():
                    for term in terms:
                        # Match word boundaries
                        if re.search(rf"\b{re.escape(term)}\b", lower_line):
                            snippet = redact_secrets(line.strip())
                            claim = ArchitecturalClaim(
                                category=category,
                                technology=tech_name,
                                description=f"Documented use of {tech_name}",
                                source_file=path,
                                line_range=(line_no, line_no),
                                confidence=0.85 if any(h in lower_line for h in ("architecture", "database", "stack")) else 0.70,
                                raw_snippet=snippet[:200],
                                evidence_terms=(term,),
                            )
                            claims.append(claim)
                            break  # Avoid multiple matches for same tech on same line

        return claims
