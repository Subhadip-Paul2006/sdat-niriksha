"""Tests for Infrastructure and Configuration Analyzer."""

from pathlib import Path

from sdat.intelligence.semantic.config_analyzer import ConfigAnalyzer, ConfigFormat


def test_docker_compose_analysis(tmp_path: Path):
    f = tmp_path / "docker-compose.yml"
    content = """version: '3.8'
services:
  db:
    image: postgres:15-alpine
    ports:
      - "5432:5432"
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: secret_password_here
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  web:
    build: .
    depends_on:
      - db
      - redis
"""
    f.write_text(content, encoding="utf-8")

    analyzer = ConfigAnalyzer()
    res = analyzer.analyze_file(f)

    assert res.format == ConfigFormat.DOCKER_COMPOSE
    svc_names = {s.name for s in res.services}
    assert svc_names == {"db", "redis", "web"}
    assert "PostgreSQL" in res.declared_technologies
    assert "Redis" in res.declared_technologies
    assert "POSTGRES_PASSWORD" in res.environment_variables


def test_secret_file_exclusion(tmp_path: Path):
    analyzer = ConfigAnalyzer()
    # Real .env file must be excluded
    real_env = tmp_path / ".env"
    real_env.write_text("DATABASE_PASSWORD=supersecret", encoding="utf-8")

    res = analyzer.analyze_file(real_env)
    assert len(res.errors) == 1
    assert "secret hygiene" in res.errors[0]
    assert len(res.services) == 0


def test_env_template_parsing(tmp_path: Path):
    analyzer = ConfigAnalyzer()
    # Template .env.example is safe to inspect
    tmpl = tmp_path / ".env.example"
    tmpl.write_text("POSTGRES_HOST=localhost\nREDIS_PORT=6379\n", encoding="utf-8")

    res = analyzer.analyze_file(tmpl)
    assert res.format == ConfigFormat.ENV_TEMPLATE
    assert "POSTGRES_HOST" in res.environment_variables
    assert "REDIS_PORT" in res.environment_variables
    assert "PostgreSQL" in res.declared_technologies
    assert "Redis" in res.declared_technologies


def test_pyproject_toml_analysis(tmp_path: Path):
    analyzer = ConfigAnalyzer()
    pyproj = tmp_path / "pyproject.toml"
    pyproj.write_text(
        '[project]\nname = "demo"\ndependencies = ["fastapi>=0.110", "redis>=5.0", "asyncpg>=0.29"]\n',
        encoding="utf-8",
    )

    res = analyzer.analyze_file(pyproj)
    assert res.format == ConfigFormat.PYPROJECT_TOML
    assert res.errors == ()
    assert set(res.declared_technologies) == {"FastAPI", "PostgreSQL", "Redis"}

    bad_pyproj = tmp_path / "bad" / "pyproject.toml"
    bad_pyproj.parent.mkdir()
    bad_pyproj.write_text("[project\nbroken = ", encoding="utf-8")
    bad_res = analyzer.analyze_file(bad_pyproj)
    assert bad_res.format == ConfigFormat.PYPROJECT_TOML
    assert len(bad_res.errors) == 1
