"""Tests for Intelligent Project Workload Classification.

Validates:
1. Evidence-based classification across 10+ distinct workload fixtures:
   - Next.js frontend
   - React frontend
   - Django backend
   - FastAPI backend
   - Full-stack application
   - Python CLI application
   - Python game development project
   - Data engineering pipeline
   - AI / ML training project
   - Unknown / unclassified project
   - Mixed / ambiguous project
2. Confidence score calculation and supporting/conflicting evidence grounding.
3. Strict user override priority (CLI/config overrides supersede automatic classification).
4. Safe, explainable fallback for unknown projects (no silent defaulting to backend).
5. Agent applicability integration (no backend-only dispatch on frontend projects).
"""

from __future__ import annotations

from pathlib import Path

from sdat.classifier import (
    ProjectWorkloadClassifier,
    WorkloadCategory,
    get_category_agents,
)
from sdat.config import SDATConfig
from sdat.swarm.registry import AgentRegistry

# ─────────────────────────────────────────────────────────────────────────────
# 1. Classification Fixtures & Category Detection Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_classify_react_frontend_project(tmp_path: Path):
    """Verify React + Vite frontend is classified as 'frontend' with high confidence."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        """{
        "name": "my-react-app",
        "dependencies": {
            "react": "^18.2.0",
            "react-dom": "^18.2.0"
        },
        "devDependencies": {
            "vite": "^5.0.0",
            "tailwindcss": "^3.3.0"
        }
    }""",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.tsx").write_text("export default function App() { return <div>App</div>; }", encoding="utf-8")
    (tmp_path / "vite.config.ts").write_text("export default defineConfig({});", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.FRONTEND.value
    assert profile.is_frontend is True
    assert profile.is_backend is False
    assert profile.confidence >= 0.8
    assert profile.source == "automatic_heuristic"
    assert profile.is_user_overridden is False

    # Check supporting evidence cites React and Vite
    evidence_text = " ".join(profile.supporting_evidence).lower()
    assert "react" in evidence_text
    assert "vite" in evidence_text

    # Agent applicability: D-21 (Frontend) must be applicable; D-01 (Backend) must NOT be primary
    assert "D-21" in profile.applicable_agents
    assert "D-01" not in get_category_agents(profile.primary_type)


def test_classify_nextjs_frontend_project(tmp_path: Path):
    """Verify Next.js frontend UI is accurately classified with applicable frontend agents."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        """{
        "name": "nextjs-portfolio",
        "dependencies": {
            "next": "^14.0.0",
            "react": "^18.2.0",
            "react-dom": "^18.2.0"
        }
    }""",
        encoding="utf-8",
    )
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text("export default function Page() { return <h1>Hello</h1>; }", encoding="utf-8")
    (tmp_path / "next.config.js").write_text("module.exports = {};", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type in (WorkloadCategory.FRONTEND.value, WorkloadCategory.FULLSTACK.value)
    assert profile.is_frontend is True
    assert profile.confidence >= 0.8
    assert "D-21" in profile.applicable_agents


def test_classify_django_backend_project(tmp_path: Path):
    """Verify Django repository is classified as 'backend' without frontend agents."""
    req = tmp_path / "requirements.txt"
    req.write_text("django>=4.2\npsycopg2-binary>=2.9\ngunicorn>=21.0\n", encoding="utf-8")
    (tmp_path / "manage.py").write_text("#!/usr/bin/env python\nimport os\n", encoding="utf-8")
    (tmp_path / "wsgi.py").write_text("import os\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.BACKEND.value
    assert profile.is_backend is True
    assert profile.is_frontend is False
    assert profile.confidence >= 0.85
    assert "D-01" in profile.applicable_agents

    evidence_text = " ".join(profile.supporting_evidence).lower()
    assert "django" in evidence_text


def test_classify_fastapi_backend_project(tmp_path: Path):
    """Verify FastAPI service is classified as 'backend'."""
    pyproj = tmp_path / "pyproject.toml"
    pyproj.write_text(
        """
[project]
name = "orders-api"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn>=0.22.0",
    "sqlalchemy>=2.0.0"
]
""",
        encoding="utf-8",
    )
    (tmp_path / "routes").mkdir()
    (tmp_path / "routes" / "orders.py").write_text("from fastapi import APIRouter\nrouter = APIRouter()\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.BACKEND.value
    assert profile.is_backend is True
    assert profile.confidence >= 0.85
    assert "D-01" in profile.applicable_agents


def test_classify_fullstack_project(tmp_path: Path):
    """Verify repository combining React frontend and Express backend is classified as 'fullstack'."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        """{
        "name": "ecommerce-platform",
        "dependencies": {
            "react": "^18.2.0",
            "react-dom": "^18.2.0",
            "express": "^4.18.2"
        }
    }""",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.tsx").write_text("export default function App() {}", encoding="utf-8")
    (tmp_path / "routes").mkdir()
    (tmp_path / "routes" / "api.js").write_text("const express = require('express');", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.FULLSTACK.value
    assert profile.is_fullstack is True
    assert profile.is_frontend is True
    assert profile.is_backend is True
    # Both Backend (D-01) and Frontend (D-21) should be applicable
    assert "D-01" in profile.applicable_agents
    assert "D-21" in profile.applicable_agents


def test_classify_python_cli_project(tmp_path: Path):
    """Verify Click/Typer CLI project is classified as 'cli-tool'."""
    pyproj = tmp_path / "pyproject.toml"
    pyproj.write_text(
        """
[project]
name = "dev-toolbox"
dependencies = [
    "click>=8.1.0",
    "rich>=13.0.0"
]
[project.scripts]
dev-toolbox = "dev_toolbox.cli:main"
""",
        encoding="utf-8",
    )
    (tmp_path / "cli.py").write_text("import click\n@click.command()\ndef main(): pass\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.CLI_TOOL.value
    assert profile.is_cli is True
    assert profile.is_backend is False
    assert profile.is_frontend is False
    assert profile.confidence >= 0.8


def test_classify_game_project(tmp_path: Path):
    """Verify Pygame project is classified as 'gaming'."""
    req = tmp_path / "requirements.txt"
    req.write_text("pygame>=2.5.0\n", encoding="utf-8")
    (tmp_path / "main.py").write_text("import pygame\npygame.init()\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.GAMING.value
    assert profile.is_backend is False
    assert profile.is_frontend is False
    assert profile.confidence >= 0.8


def test_classify_data_engineering_project(tmp_path: Path):
    """Verify PySpark and dbt repository is classified as 'data-engineering'."""
    req = tmp_path / "requirements.txt"
    req.write_text("pyspark>=3.5.0\ndbt-core>=1.7.0\n", encoding="utf-8")
    (tmp_path / "dbt_project.yml").write_text("name: 'analytics'\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.DATA_ENGINEERING.value
    assert profile.is_backend is False
    assert profile.confidence >= 0.85
    assert "D-10" in profile.applicable_agents


def test_classify_ai_ml_project(tmp_path: Path):
    """Verify PyTorch and Transformers repository is classified as 'ml-pipeline'."""
    pyproj = tmp_path / "pyproject.toml"
    pyproj.write_text(
        """
[project]
name = "llm-fine-tuner"
dependencies = [
    "torch>=2.1.0",
    "transformers>=4.35.0",
    "accelerate>=0.24.0"
]
""",
        encoding="utf-8",
    )
    (tmp_path / "checkpoints").mkdir()

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.ML_PIPELINE.value
    assert profile.is_backend is False
    assert profile.confidence >= 0.85


def test_classify_unknown_project(tmp_path: Path):
    """Verify empty/generic repository safely defaults to 'unknown' rather than backend."""
    (tmp_path / "notes.txt").write_text("Project notes\n", encoding="utf-8")
    (tmp_path / "script.py").write_text("print('hello world')\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.UNKNOWN.value
    assert profile.is_unknown is True
    assert profile.confidence == 0.0
    assert "insufficient" in profile.supporting_evidence[0].lower()


def test_classify_library_sdk_project(tmp_path: Path):
    """Verify reusable Python/Rust library packaging is classified as 'library-sdk'."""
    pyproj = tmp_path / "pyproject.toml"
    pyproj.write_text(
        """
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "json-stream-parser"
version = "0.1.0"
dependencies = []
""",
        encoding="utf-8",
    )
    src_dir = tmp_path / "src" / "json_stream_parser"
    src_dir.mkdir(parents=True)
    (src_dir / "__init__.py").write_text('"""Stream parser library."""\n', encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.LIBRARY_SDK.value
    assert profile.is_backend is False
    assert profile.confidence >= 0.8
    assert "F-01" in profile.applicable_agents
    assert "D-01" not in profile.applicable_agents
    assert "D-21" not in profile.applicable_agents


def test_classify_fullstack_nextjs_with_api_routes(tmp_path: Path):
    """Verify Next.js app with frontend pages and backend API routes is classified as fullstack."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        """{
        "name": "saas-app",
        "dependencies": {
            "next": "^14.2.0",
            "react": "^18.3.0",
            "react-dom": "^18.3.0"
        }
    }""",
        encoding="utf-8",
    )
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text("export default function Page() { return <div>Home</div>; }", encoding="utf-8")
    (tmp_path / "app" / "api" / "users").mkdir(parents=True)
    (tmp_path / "app" / "api" / "users" / "route.ts").write_text("export async function GET() { return Response.json({}); }", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.FULLSTACK.value
    assert profile.is_fullstack is True
    assert profile.is_frontend is True
    assert profile.is_backend is True
    assert profile.confidence >= 0.85
    assert "D-01" in profile.applicable_agents
    assert "D-21" in profile.applicable_agents


def test_classify_mixed_or_ambiguous_project(tmp_path: Path):
    """Verify repository with competing disparate domain indicators falls back to 'ambiguous'."""
    req = tmp_path / "requirements.txt"
    # Pygame (Gaming: 0.95) and PySpark (Data Engineering: 0.95) in same repo
    req.write_text("pygame>=2.5.0\npyspark>=3.5.0\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    assert profile.primary_type == WorkloadCategory.AMBIGUOUS.value
    assert profile.is_unknown is True
    assert profile.confidence <= 0.6
    assert len(profile.conflicting_evidence) > 0
    # Competing categories are captured in secondaries
    assert "gaming" in profile.secondary_types
    assert "data-engineering" in profile.secondary_types


# ─────────────────────────────────────────────────────────────────────────────
# 2. User Override Priority Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_explicit_user_override_supersedes_automatic_classification(tmp_path: Path):
    """Verify that user-supplied project_type takes strict precedence over filesystem evidence."""
    # Create Django backend files on disk
    req = tmp_path / "requirements.txt"
    req.write_text("django>=4.2\n", encoding="utf-8")
    (tmp_path / "wsgi.py").write_text("import os\n", encoding="utf-8")

    # User explicitly overrides to frontend
    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify(user_project_type="frontend")

    assert profile.primary_type == WorkloadCategory.FRONTEND.value
    assert profile.is_user_overridden is True
    assert profile.source == "user_override"
    assert profile.confidence == 1.0
    assert "D-21" in profile.applicable_agents


def test_user_override_auto_runs_automatic_classification(tmp_path: Path):
    """Verify that user_project_type='auto' does NOT override automatic classification."""
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi>=0.100.0\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify(user_project_type="auto")

    assert profile.primary_type == WorkloadCategory.BACKEND.value
    assert profile.is_user_overridden is False
    assert profile.source == "automatic_heuristic"


# ─────────────────────────────────────────────────────────────────────────────
# 3. Agent Applicability & Dispatch Integration Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_frontend_project_does_not_dispatch_backend_only_agents(tmp_path: Path):
    """Verify that a frontend project classifies BackendAgent (D-01) as UNSUPPORTED."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        """{
        "dependencies": {
            "react": "^18.2.0",
            "react-dom": "^18.2.0"
        }
    }""",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.tsx").write_text("export default function App() {}", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()
    assert profile.primary_type == WorkloadCategory.FRONTEND.value

    registry = AgentRegistry()
    cfg = SDATConfig(
        source_path=tmp_path,
        project_type="frontend",
        scanners=("typescript",),
        foundation_agents=("F-01",),
        domain_agents=("D-01", "D-21"),
    )

    context = {
        "target_root": str(tmp_path),
        "project_type": profile.primary_type,
        "project_profile": profile,
        "evidence_facts": [],
    }

    swarm_agents, summary = registry.resolve_dispatch_plan(
        config=cfg,
        project_context=context,
        correlated_facts=[],
        project_profile=profile,
    )

    dispatched_ids = {getattr(a, "agent_id", "") for a in swarm_agents}
    # D-21 (Frontend) must be dispatched
    assert "D-21" in dispatched_ids
    # D-01 (Backend) must NOT be dispatched
    assert "D-01" not in dispatched_ids

    # D-01 must be tracked as UNSUPPORTED with workload mismatch explanation
    unsupported_ids = {a.agent_id: a.reason for a in summary.unsupported_agents}
    assert "D-01" in unsupported_ids
    assert "workload mismatch" in unsupported_ids["D-01"].lower()


def test_backend_project_does_not_dispatch_frontend_agent(tmp_path: Path):
    """Verify that a backend project classifies FrontendAgent (D-21) as UNSUPPORTED."""
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi>=0.100.0\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()
    assert profile.primary_type == WorkloadCategory.BACKEND.value

    registry = AgentRegistry()
    cfg = SDATConfig(
        source_path=tmp_path,
        project_type="backend",
        scanners=("python",),
        foundation_agents=("F-01",),
        domain_agents=("D-01", "D-21"),
    )

    context = {
        "target_root": str(tmp_path),
        "project_type": profile.primary_type,
        "project_profile": profile,
        "evidence_facts": [],
    }

    swarm_agents, summary = registry.resolve_dispatch_plan(
        config=cfg,
        project_context=context,
        correlated_facts=[],
        project_profile=profile,
    )

    dispatched_ids = {getattr(a, "agent_id", "") for a in swarm_agents}
    assert "D-01" in dispatched_ids
    assert "D-21" not in dispatched_ids

    unsupported_ids = {a.agent_id: a.reason for a in summary.unsupported_agents}
    assert "D-21" in unsupported_ids
    assert "workload mismatch" in unsupported_ids["D-21"].lower()


def test_unknown_project_dispatches_only_foundation_agents(tmp_path: Path):
    """Verify unclassified projects dispatch only foundation agents and skip domain agents."""
    (tmp_path / "README.md").write_text("# Generic project\n", encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()
    assert profile.primary_type == WorkloadCategory.UNKNOWN.value

    registry = AgentRegistry()
    cfg = SDATConfig(
        source_path=tmp_path,
        project_type="unknown",
        scanners=("python",),
        foundation_agents=("F-01", "F-10"),
        domain_agents=("D-01", "D-21"),
    )

    context = {
        "target_root": str(tmp_path),
        "project_type": profile.primary_type,
        "project_profile": profile,
        "evidence_facts": [],
    }

    swarm_agents, summary = registry.resolve_dispatch_plan(
        config=cfg,
        project_context=context,
        correlated_facts=[],
        project_profile=profile,
    )

    dispatched_ids = {getattr(a, "agent_id", "") for a in swarm_agents}
    # Foundation agents F-01 and F-10 should execute
    assert "F-01" in dispatched_ids
    assert "F-10" in dispatched_ids
    # Neither D-01 nor D-21 should execute on unclassified target
    assert "D-01" not in dispatched_ids
    assert "D-21" not in dispatched_ids


def test_project_profile_serialization_matches_agents_md_contract(tmp_path: Path):
    """Verify ProjectProfile to_dict() and to_classification_dict() match AGENTS.md §2."""
    pkg = tmp_path / "package.json"
    pkg.write_text('{"dependencies": {"react": "^18.2.0"}}', encoding="utf-8")

    classifier = ProjectWorkloadClassifier(tmp_path)
    profile = classifier.classify()

    profile_dict = profile.to_dict()
    assert "languages" in profile_dict
    assert "frameworks" in profile_dict
    assert "project_types" in profile_dict
    assert "primary" in profile_dict
    assert "applicable_rule_packs" in profile_dict
    assert "applicable_agents" in profile_dict

    class_dict = profile.to_classification_dict()
    assert "primary" in class_dict
    assert "secondary" in class_dict
    assert "languages_detected" in class_dict
    assert "frameworks_detected" in class_dict
    assert "confidence" in class_dict
    assert "source" in class_dict
