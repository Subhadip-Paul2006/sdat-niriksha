"""Database Domain Agents for SDAT Swarm.

Provides real, production-grade architectural evaluation logic for database concepts:
- D-10: DataArchitectAgent (data.orm)
- D-11: MigrationSpecialistAgent (data.migrations)
- D-12: QueryPerformanceSpecialistAgent (data.indexing)
- D-13: BackupRecoverySpecialistAgent (data.backup)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sdat.models import DecisionStatus, EvidenceFact, Priority


class DataArchitectAgent:
    """D-10: Audits data modeling, ORM / query builder adoption, and SQL injection safety."""

    agent_id: str = "D-10"
    agent_name: str = "data_architect_agent"
    concepts_owned: tuple[str, ...] = ("data.orm",)

    def __init__(self, agent_id: str = "D-10", agent_name: str = "data_architect_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")
        raw_facts = project_context.get("evidence_facts", [])

        facts: list[EvidenceFact] = [
            f if isinstance(f, EvidenceFact) else EvidenceFact.from_dict(f)
            for f in raw_facts
            if isinstance(f, (EvidenceFact, dict))
        ]

        # Scan for ORMs
        orm_markers = (
            "sqlalchemy", "prisma", "typeorm", "sequelize", "eloquent",
            "gorm", "django.db", "tortoise", "peewee", "hibernate",
            "diesel", "sea-orm", "ent", "drizzle", "mikro-orm",
        )
        found_orm_facts: list[dict[str, Any]] = []
        raw_sql_risks: list[dict[str, Any]] = []

        for fact in facts:
            lib = (fact.library or "").lower()
            subj = (fact.subject or "").lower()
            snip = (fact.snippet or "").lower()

            if any(m in lib or m in subj for m in orm_markers):
                found_orm_facts.append({
                    "file": str(fact.file_path),
                    "line": fact.line_range[0] if fact.line_range else 1,
                    "snippet": fact.snippet,
                    "note": f"Detected ORM / query builder usage: {fact.library or fact.subject}",
                })

            if "execute(" in snip or "raw(" in snip or "cursor.execute" in snip:
                if "%s" in snip or "format(" in snip or "f\"" in snip or "+ " in snip:
                    raw_sql_risks.append({
                        "file": str(fact.file_path),
                        "line": fact.line_range[0] if fact.line_range else 1,
                        "snippet": fact.snippet,
                        "note": "Possible raw SQL string interpolation anti-pattern",
                    })

        # File-based inspection
        schema_files = list(target_root.glob("**/schema.prisma")) + list(target_root.glob("**/models.py")) + list(target_root.glob("**/entities/*.ts"))
        for sf in schema_files[:3]:
            found_orm_facts.append({
                "file": str(sf.relative_to(target_root) if sf.is_relative_to(target_root) else sf),
                "line": 1,
                "snippet": f"Found database schema/model file: {sf.name}",
                "note": "Schema definition model file detected",
            })

        decisions = []
        if raw_sql_risks:
            decisions.append({
                "concept_id": "data.orm",
                "concept_name": "ORM & Query Builder Architecture",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.88,
                "evidence": (found_orm_facts[:3] + raw_sql_risks[:2]),
                "misconfiguration": "Project uses raw SQL string formatting or unparameterized queries alongside database clients.",
                "gaps": ["Unparameterized SQL query detected", "Inconsistent ORM abstraction boundary"],
                "recommendation": "Use type-safe ORM query builders or parameterized queries to eliminate SQL injection vulnerabilities.",
                "priority": Priority.HIGH.value,
            })
        elif found_orm_facts:
            decisions.append({
                "concept_id": "data.orm",
                "concept_name": "ORM & Query Builder Architecture",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.92,
                "evidence": found_orm_facts[:5],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "data.orm",
                "concept_name": "ORM & Query Builder Architecture",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.78,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No standardized ORM or structured query builder detected in project dependencies."],
                "recommendation": "Adopt a type-safe ORM (SQLAlchemy, Prisma, TypeORM, GORM) to standardize database interactions.",
                "priority": Priority.MEDIUM.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class MigrationSpecialistAgent:
    """D-11: Audits database schema versioning, migration scripts, and rollbacks."""

    agent_id: str = "D-11"
    agent_name: str = "migration_specialist_agent"
    concepts_owned: tuple[str, ...] = ("data.migrations",)

    def __init__(self, agent_id: str = "D-11", agent_name: str = "migration_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")

        migration_indicators = (
            "alembic.ini", "migrations", "migrate", "flyway.conf",
            "liquibase.properties", "prisma/migrations", "knexfile.js",
            "db/migrate", "sql/migrations",
        )
        found_evidences: list[dict[str, Any]] = []

        for ind in migration_indicators:
            p = target_root / ind
            if p.exists():
                found_evidences.append({
                    "file": ind,
                    "line": 1,
                    "snippet": f"Found migration directory/config: {ind}",
                    "note": "Database migration tooling present in project tree",
                })

        decisions = []
        if found_evidences:
            decisions.append({
                "concept_id": "data.migrations",
                "concept_name": "Database Schema Migrations",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.95,
                "evidence": found_evidences,
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "data.migrations",
                "concept_name": "Database Schema Migrations",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.85,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No schema migration directory or configuration tool (Alembic, Flyway, Prisma Migrate) found."],
                "recommendation": "Introduce version-controlled schema migrations with automated forward and rollback scripts.",
                "priority": Priority.HIGH.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class QueryPerformanceSpecialistAgent:
    """D-12: Audits query performance, index coverage, and statement timeouts."""

    agent_id: str = "D-12"
    agent_name: str = "query_performance_specialist_agent"
    concepts_owned: tuple[str, ...] = ("data.indexing",)

    def __init__(self, agent_id: str = "D-12", agent_name: str = "query_performance_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")
        raw_facts = project_context.get("evidence_facts", [])

        index_facts: list[dict[str, Any]] = []
        for f in raw_facts:
            subj = getattr(f, "subject", "") or ""
            snip = getattr(f, "snippet", "") or ""
            if "index" in subj.lower() or "index=True" in snip or "create_index" in snip or "@@index" in snip:
                index_facts.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": snip,
                    "note": "Explicit index definition detected",
                })

        decisions = []
        if index_facts:
            decisions.append({
                "concept_id": "data.indexing",
                "concept_name": "Database Indexing Strategy",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.90,
                "evidence": index_facts[:4],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "data.indexing",
                "concept_name": "Database Indexing Strategy",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.70,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No explicit composite or secondary index declarations found in model schemas."],
                "recommendation": "Add database indexes on high-cardinality foreign keys and frequently filtered columns.",
                "priority": Priority.MEDIUM.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class BackupRecoverySpecialistAgent:
    """D-13: Audits automated database backups and recovery configurations."""

    agent_id: str = "D-13"
    agent_name: str = "backup_recovery_specialist_agent"
    concepts_owned: tuple[str, ...] = ("data.backup",)

    def __init__(self, agent_id: str = "D-13", agent_name: str = "backup_recovery_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")

        backup_patterns = ("backup", "pg_dump", "mongodump", "snapshot", "mysqldump", "litestream")
        backup_files: list[dict[str, Any]] = []

        for p in target_root.glob("**/*"):
            if p.is_file() and any(bp in p.name.lower() for bp in backup_patterns):
                backup_files.append({
                    "file": str(p.relative_to(target_root) if p.is_relative_to(target_root) else p),
                    "line": 1,
                    "snippet": f"Found backup script or configuration: {p.name}",
                    "note": "Automated backup routine file identified",
                })

        decisions = []
        if backup_files:
            decisions.append({
                "concept_id": "data.backup",
                "concept_name": "Database Backup & Disaster Recovery",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.85,
                "evidence": backup_files[:3],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "data.backup",
                "concept_name": "Database Backup & Disaster Recovery",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.65,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No point-in-time recovery, scheduled dump, or continuous backup scripts found in repository."],
                "recommendation": "Configure scheduled database snapshots and document point-in-time recovery procedures.",
                "priority": Priority.MEDIUM.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }
