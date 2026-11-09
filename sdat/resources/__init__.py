"""SDAT packaged resources and runtime resource resolution."""

from __future__ import annotations

from .resolver import (
    find_source_repo_root,
    get_agent_map_path,
    get_agents_dir,
    get_bundled_resources_dir,
    get_concepts_dir,
    get_config_path,
    get_rules_dir,
    get_templates_dir,
    is_source_checkout,
)

__all__ = [
    "find_source_repo_root",
    "get_agent_map_path",
    "get_agents_dir",
    "get_bundled_resources_dir",
    "get_concepts_dir",
    "get_config_path",
    "get_rules_dir",
    "get_templates_dir",
    "is_source_checkout",
]
