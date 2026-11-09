"""Runtime resource resolver for SDAT.

Handles configuration, agent map, signal rules, and template resolution
with explicit precedence rules supporting both source checkouts and installed wheels:
1. Explicit path passed by caller (errors if not found).
2. Source checkout path (if running from an active development checkout).
3. Bundled package resource (when installed into site-packages/environment).
"""

from __future__ import annotations

from pathlib import Path

# Package-bundled resources directory
_RESOURCES_DIR = Path(__file__).resolve().parent


def get_bundled_resources_dir() -> Path:
    """Return the path to the packaged bundled resources directory."""
    return _RESOURCES_DIR


def find_source_repo_root() -> Path | None:
    """Detect if running from a local development checkout.

    Returns the repository root Path if in a source checkout, otherwise None.
    """
    # From sdat/resources/resolver.py -> parent is resources -> parent is sdat -> parent is repo root
    candidate = Path(__file__).resolve().parent.parent.parent
    if candidate.name.lower() in ("site-packages", "dist-packages"):
        return None
    # Check for repository markers
    if (
        (candidate / "pyproject.toml").is_file()
        and (candidate / "sdat").is_dir()
        and (candidate / "config" / "sdat.config.yaml").is_file()
    ):
        return candidate
    return None


def is_source_checkout() -> bool:
    """Return True if executing within a valid source repository checkout."""
    return find_source_repo_root() is not None


def get_config_path(explicit_path: str | Path | None = None) -> Path:
    """Resolve the SDAT configuration file path according to strict precedence:

    1. Explicit path (must exist or FileNotFoundError is raised).
    2. Source checkout config/sdat.config.yaml (if running in source checkout).
    3. Bundled package resource sdat/resources/config/sdat.config.yaml.

    Never searches the current working directory or audited target root.
    """
    if explicit_path is not None:
        p = Path(explicit_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Configuration file not found: {explicit_path}")
        return p

    repo_root = find_source_repo_root()
    if repo_root is not None:
        src_config = repo_root / "config" / "sdat.config.yaml"
        if src_config.is_file():
            return src_config.resolve()

    bundled = _RESOURCES_DIR / "config" / "sdat.config.yaml"
    if bundled.is_file():
        return bundled.resolve()

    raise FileNotFoundError("Default SDAT configuration file could not be located in source checkout or package resources.")


def get_agent_map_path(explicit_path: str | Path | None = None, base_dir: Path | None = None) -> Path:
    """Resolve the swarm agent map according to strict precedence:

    1. Explicit path (resolved against base_dir if relative, or absolute).
    2. Source checkout config/swarm_agent_map.yaml.
    3. Bundled package resource sdat/resources/config/swarm_agent_map.yaml.
    """
    if explicit_path is not None:
        raw_p = Path(explicit_path)
        if base_dir and not raw_p.is_absolute():
            cand = (base_dir / raw_p).resolve()
            if cand.is_file():
                return cand
        resolved = raw_p.resolve()
        if resolved.is_file():
            return resolved
        bundled_cand = _RESOURCES_DIR / "config" / raw_p.name
        if bundled_cand.is_file():
            return bundled_cand.resolve()
        raise FileNotFoundError(f"Agent map file not found: {explicit_path}")

    repo_root = find_source_repo_root()
    if repo_root is not None:
        src_map = repo_root / "config" / "swarm_agent_map.yaml"
        if src_map.is_file():
            return src_map.resolve()

    bundled = _RESOURCES_DIR / "config" / "swarm_agent_map.yaml"
    if bundled.is_file():
        return bundled.resolve()

    raise FileNotFoundError("Default swarm agent map could not be located in source checkout or package resources.")


def get_agents_dir(explicit_dir: str | Path | None = None) -> Path:
    """Resolve the agent configurations directory according to strict precedence:

    1. Explicit directory (must exist or FileNotFoundError is raised).
    2. Source checkout config/agents directory.
    3. Bundled package resource sdat/resources/config/agents directory.
    """
    if explicit_dir is not None:
        p = Path(explicit_dir).resolve()
        if not p.is_dir():
            raise FileNotFoundError(f"Agents directory not found: {explicit_dir}")
        return p

    repo_root = find_source_repo_root()
    if repo_root is not None:
        src_agents = repo_root / "config" / "agents"
        if src_agents.is_dir():
            return src_agents.resolve()

    bundled = _RESOURCES_DIR / "config" / "agents"
    if bundled.is_dir():
        return bundled.resolve()

    raise FileNotFoundError("Agent configuration directory could not be located in source checkout or package resources.")


def get_rules_dir(explicit_dir: str | Path | None = None) -> Path:
    """Resolve the signal rules directory according to strict precedence:

    1. Explicit directory (must exist or FileNotFoundError is raised).
    2. Source checkout config/rules/signals.
    3. Bundled package resource sdat/resources/rules/signals.
    """
    if explicit_dir is not None:
        p = Path(explicit_dir).resolve()
        if not p.is_dir():
            raise FileNotFoundError(f"Signal rules directory not found: {explicit_dir}")
        return p

    repo_root = find_source_repo_root()
    if repo_root is not None:
        src_rules = repo_root / "config" / "rules" / "signals"
        if src_rules.is_dir():
            return src_rules.resolve()

    bundled = _RESOURCES_DIR / "rules" / "signals"
    if bundled.is_dir():
        return bundled.resolve()

    raise FileNotFoundError("Signal rules directory could not be located in source checkout or package resources.")


def get_concepts_dir(explicit_dir: str | Path | None = None) -> Path:
    """Resolve the concepts directory according to strict precedence:

    1. Explicit directory (must exist or FileNotFoundError is raised).
    2. Source checkout concepts/ directory.
    3. Bundled package resource sdat/resources/concepts.
    """
    if explicit_dir is not None:
        p = Path(explicit_dir).resolve()
        if not p.is_dir():
            raise FileNotFoundError(f"Concepts directory not found: {explicit_dir}")
        return p

    repo_root = find_source_repo_root()
    if repo_root is not None:
        src_concepts = repo_root / "concepts"
        if src_concepts.is_dir():
            return src_concepts.resolve()

    bundled = _RESOURCES_DIR / "concepts"
    if bundled.is_dir():
        return bundled.resolve()

    raise FileNotFoundError("Concepts directory could not be located in source checkout or package resources.")


def get_templates_dir() -> Path:
    """Resolve the Jinja2 templates directory inside sdat/renderer/templates."""
    templates = Path(__file__).resolve().parent.parent / "renderer" / "templates"
    if templates.is_dir():
        return templates.resolve()
    raise FileNotFoundError(f"Renderer templates directory not found at: {templates}")
