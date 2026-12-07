"""Tests for Semantic Markdown Analyzer."""

from pathlib import Path

from sdat.intelligence.semantic.markdown_analyzer import (
    ArchitecturalClaimCategory,
    MarkdownAnalyzer,
    redact_secrets,
)


def test_markdown_analyzer_extracts_architecture_claims(tmp_path: Path):
    doc = tmp_path / "README.md"
    content = """# Microservices Architecture

This project is built using Clean Architecture principles and event-driven patterns.

## Tech Stack
- Database: PostgreSQL with psql connection pool
- Cache: Redis cache cluster
- Message Broker: Apache Kafka
- API: REST API and GraphQL endpoints
"""
    doc.write_text(content, encoding="utf-8")

    analyzer = MarkdownAnalyzer()
    claims = analyzer.analyze_file(doc)

    techs = {c.technology for c in claims}
    assert "Clean Architecture" in techs
    assert "Event-Driven Architecture" in techs
    assert "PostgreSQL" in techs
    assert "Redis" in techs
    assert "Kafka" in techs
    assert "REST" in techs
    assert "GraphQL" in techs

    pg_claim = [c for c in claims if c.technology == "PostgreSQL"][0]
    assert pg_claim.category == ArchitecturalClaimCategory.DATABASE
    assert pg_claim.line_range[0] > 0


def test_secret_redaction_in_snippets():
    raw = "CONNECT_STRING = postgresql://user:my_secret_password_123@localhost/db?api_key=sk-1234567890abcdef"
    redacted = redact_secrets(raw)
    assert "my_secret_password_123" not in redacted
    assert "sk-1234567890abcdef" not in redacted
    assert "[REDACTED]" in redacted
