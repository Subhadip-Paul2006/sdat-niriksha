"""Infrastructure and Configuration Intelligence Analyzer for SDAT Project Intelligence.

Inspects infrastructure configuration formats:
- docker-compose.yml / compose.yaml
- Dockerfile
- Kubernetes YAML manifests
- .env.example / .env.template
- pyproject.toml / package.json

Invariants:
1. Secret Hygiene: Never reads actual secret-bearing .env files. Strictly parses templates (.env.example).
2. Secret Redaction: Values in environment mappings are sanitized to avoid credential leakage.
3. Safe Parsing: Uses yaml.safe_load, json.loads, and tomllib.loads. Never evaluates dynamic code.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]
import yaml


class ConfigFormat(str, Enum):
    DOCKER_COMPOSE = "docker_compose"
    DOCKERFILE = "dockerfile"
    KUBERNETES = "kubernetes"
    ENV_TEMPLATE = "env_template"
    PYPROJECT_TOML = "pyproject_toml"
    PACKAGE_JSON = "package_json"
    GENERIC_CONFIG = "generic_config"


@dataclass(frozen=True, slots=True)
class InfrastructureService:
    """A declared container service, daemon, or database."""

    name: str
    image: str | None = None
    ports: tuple[str, ...] = field(default_factory=tuple)
    environment_variables: tuple[str, ...] = field(default_factory=tuple)  # Names only!
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    source_file: Path | None = None
    inferred_technology: str | None = None  # e.g. 'PostgreSQL', 'Redis', 'Kafka'


@dataclass(frozen=True, slots=True)
class ConfigAnalysisResult:
    """The structured result of parsing infrastructure and configuration files."""

    file_path: Path
    format: ConfigFormat
    services: tuple[InfrastructureService, ...] = field(default_factory=tuple)
    environment_variables: tuple[str, ...] = field(default_factory=tuple)  # Names only
    declared_technologies: tuple[str, ...] = field(default_factory=tuple)
    errors: tuple[str, ...] = field(default_factory=tuple)


def _infer_tech_from_image(image_name: str | None) -> str | None:
    if not image_name:
        return None
    img = image_name.lower()
    if "postgres" in img:
        return "PostgreSQL"
    elif "mysql" in img or "mariadb" in img:
        return "MySQL"
    elif "redis" in img:
        return "Redis"
    elif "mongo" in img:
        return "MongoDB"
    elif "kafka" in img:
        return "Kafka"
    elif "rabbitmq" in img:
        return "RabbitMQ"
    elif "elasticsearch" in img:
        return "Elasticsearch"
    elif "nginx" in img:
        return "Nginx"
    return None


class ConfigAnalyzer:
    """Parses infrastructure and configuration manifests safely."""

    def __init__(self) -> None:
        pass

    def is_safe_config_file(self, path: Path) -> bool:
        """Enforce secret exclusion policies: reject real secret files like `.env`."""
        name = path.name.lower()
        if name in (".env", ".env.local", ".env.production", ".env.staging"):
            return False
        if any(name.endswith(ext) for ext in (".key", ".pem", ".p12", ".crt", ".id_rsa")):
            return False
        return True

    def analyze_file(self, file_path: Path | str, content: str | None = None) -> ConfigAnalysisResult:
        """Parse and extract structured infrastructure and config facts."""
        path = Path(file_path)

        if not self.is_safe_config_file(path):
            return ConfigAnalysisResult(
                file_path=path,
                format=ConfigFormat.GENERIC_CONFIG,
                errors=("Excluded by secret hygiene safety policy",),
            )

        if content is None:
            try:
                content = path.read_text(encoding="utf-8")
            except Exception as exc:
                return ConfigAnalysisResult(
                    file_path=path,
                    format=ConfigFormat.GENERIC_CONFIG,
                    errors=(f"Read error: {exc}",),
                )

        name = path.name.lower()

        # 1. Docker Compose
        if name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            return self._parse_docker_compose(path, content)

        # 2. Dockerfile
        if name.startswith("dockerfile"):
            return self._parse_dockerfile(path, content)

        # 3. Environment Template (.env.example, .env.sample)
        if name.startswith(".env.") and any(x in name for x in ("example", "sample", "template", "dist")):
            return self._parse_env_template(path, content)

        # 4. pyproject.toml
        if name == "pyproject.toml":
            return self._parse_pyproject_toml(path, content)

        # 5. package.json
        if name == "package.json":
            return self._parse_package_json(path, content)

        # 6. Kubernetes YAML
        if name.endswith((".yml", ".yaml")):
            return self._parse_kubernetes_yaml(path, content)

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.GENERIC_CONFIG,
        )

    def _parse_docker_compose(self, path: Path, content: str) -> ConfigAnalysisResult:
        try:
            data = yaml.safe_load(content)
        except Exception as exc:
            return ConfigAnalysisResult(file_path=path, format=ConfigFormat.DOCKER_COMPOSE, errors=(str(exc),))

        if not isinstance(data, dict):
            return ConfigAnalysisResult(file_path=path, format=ConfigFormat.DOCKER_COMPOSE)

        services_dict = data.get("services", {})
        services: list[InfrastructureService] = []
        techs: set[str] = set()
        env_vars: set[str] = set()

        if isinstance(services_dict, dict):
            for svc_name, svc_conf in services_dict.items():
                if not isinstance(svc_conf, dict):
                    continue
                image = str(svc_conf.get("image", ""))
                inferred_tech = _infer_tech_from_image(image)
                if inferred_tech:
                    techs.add(inferred_tech)

                ports_raw = svc_conf.get("ports", [])
                ports = tuple(str(p) for p in ports_raw) if isinstance(ports_raw, list) else ()

                depends_raw = svc_conf.get("depends_on", [])
                depends = tuple(str(d) for d in depends_raw) if isinstance(depends_raw, list) else ()

                env_conf = svc_conf.get("environment", [])
                svc_envs: list[str] = []
                if isinstance(env_conf, list):
                    for e in env_conf:
                        var_name = str(e).split("=")[0].strip()
                        if var_name:
                            svc_envs.append(var_name)
                            env_vars.add(var_name)
                elif isinstance(env_conf, dict):
                    for k in env_conf:
                        svc_envs.append(str(k))
                        env_vars.add(str(k))

                services.append(
                    InfrastructureService(
                        name=str(svc_name),
                        image=image or None,
                        ports=ports,
                        environment_variables=tuple(svc_envs),
                        depends_on=depends,
                        source_file=path,
                        inferred_technology=inferred_tech,
                    )
                )

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.DOCKER_COMPOSE,
            services=tuple(services),
            environment_variables=tuple(sorted(env_vars)),
            declared_technologies=tuple(sorted(techs)),
        )

    def _parse_dockerfile(self, path: Path, content: str) -> ConfigAnalysisResult:
        base_images: list[str] = []
        env_vars: set[str] = set()
        techs: set[str] = set()

        for line in content.splitlines():
            line_str = line.strip()
            if line_str.upper().startswith("FROM "):
                img = line_str[5:].split()[0].strip()
                base_images.append(img)
                tech = _infer_tech_from_image(img)
                if tech:
                    techs.add(tech)
            elif line_str.upper().startswith("ENV "):
                # ENV KEY=VAL or ENV KEY VAL
                rest = line_str[4:].strip()
                var_name = rest.split("=")[0].split()[0]
                if var_name:
                    env_vars.add(var_name)

        services = [
            InfrastructureService(
                name=path.name,
                image=base_images[0] if base_images else None,
                environment_variables=tuple(sorted(env_vars)),
                source_file=path,
                inferred_technology=techs.pop() if techs else None,
            )
        ]
        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.DOCKERFILE,
            services=tuple(services),
            environment_variables=tuple(sorted(env_vars)),
            declared_technologies=tuple(sorted(techs)),
        )

    def _parse_env_template(self, path: Path, content: str) -> ConfigAnalysisResult:
        vars_found: list[str] = []
        techs: set[str] = set()

        for line in content.splitlines():
            line_str = line.strip()
            if line_str and not line_str.startswith("#"):
                key = line_str.split("=")[0].strip()
                if key:
                    vars_found.append(key)
                    lower_key = key.lower()
                    if "postgres" in lower_key or "pg_" in lower_key or "database_url" in lower_key:
                        techs.add("PostgreSQL")
                    if "redis" in lower_key:
                        techs.add("Redis")
                    if "kafka" in lower_key:
                        techs.add("Kafka")

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.ENV_TEMPLATE,
            environment_variables=tuple(vars_found),
            declared_technologies=tuple(sorted(techs)),
        )

    def _parse_pyproject_toml(self, path: Path, content: str) -> ConfigAnalysisResult:
        try:
            data = tomllib.loads(content)
        except Exception as exc:
            return ConfigAnalysisResult(file_path=path, format=ConfigFormat.PYPROJECT_TOML, errors=(str(exc),))

        deps: list[str] = []
        techs: set[str] = set()

        # project.dependencies
        proj_deps = data.get("project", {}).get("dependencies", [])
        if isinstance(proj_deps, list):
            deps.extend(str(d) for d in proj_deps)

        for dep_str in deps:
            d_low = dep_str.lower()
            if "asyncpg" in d_low or "psycopg" in d_low:
                techs.add("PostgreSQL")
            elif "redis" in d_low:
                techs.add("Redis")
            elif "fastapi" in d_low:
                techs.add("FastAPI")

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.PYPROJECT_TOML,
            declared_technologies=tuple(sorted(techs)),
        )

    def _parse_package_json(self, path: Path, content: str) -> ConfigAnalysisResult:
        try:
            data = json.loads(content)
        except Exception as exc:
            return ConfigAnalysisResult(file_path=path, format=ConfigFormat.PACKAGE_JSON, errors=(str(exc),))

        techs: set[str] = set()
        deps = data.get("dependencies", {})
        if isinstance(deps, dict):
            for dep in deps:
                d_low = dep.lower()
                if "pg" in d_low or "postgres" in d_low:
                    techs.add("PostgreSQL")
                elif "redis" in d_low or "ioredis" in d_low:
                    techs.add("Redis")

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.PACKAGE_JSON,
            declared_technologies=tuple(sorted(techs)),
        )

    def _parse_kubernetes_yaml(self, path: Path, content: str) -> ConfigAnalysisResult:
        try:
            docs = list(yaml.safe_load_all(content))
        except Exception as exc:
            return ConfigAnalysisResult(file_path=path, format=ConfigFormat.KUBERNETES, errors=(str(exc),))

        services: list[InfrastructureService] = []
        techs: set[str] = set()

        for doc in docs:
            if not isinstance(doc, dict):
                continue
            kind = doc.get("kind", "")
            metadata = doc.get("metadata", {})
            name = metadata.get("name", kind)

            spec = doc.get("spec", {})
            # Look for template.spec.containers
            containers = spec.get("template", {}).get("spec", {}).get("containers", [])
            for c in containers:
                if isinstance(c, dict):
                    img = c.get("image", "")
                    inferred = _infer_tech_from_image(img)
                    if inferred:
                        techs.add(inferred)
                    services.append(
                        InfrastructureService(
                            name=str(name),
                            image=img or None,
                            source_file=path,
                            inferred_technology=inferred,
                        )
                    )

        return ConfigAnalysisResult(
            file_path=path,
            format=ConfigFormat.KUBERNETES,
            services=tuple(services),
            declared_technologies=tuple(sorted(techs)),
        )
