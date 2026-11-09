"""Loader for project-classifications.yaml catalog.

Resolves project classifications and agent applicability mappings
via the resource resolver established in Phase A.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

_CLASSIFICATIONS_CACHE: dict[str, dict[str, Any]] | None = None


def get_project_classifications_path() -> Path:
    """Resolve project-classifications.yaml via standard precedence."""
    from sdat.resources.resolver import get_concepts_dir

    concepts_dir = get_concepts_dir()
    candidate = concepts_dir / "project-classifications.yaml"
    if candidate.is_file():
        return candidate.resolve()

    from sdat.resources.resolver import get_bundled_resources_dir
    bundled = get_bundled_resources_dir() / "concepts" / "project-classifications.yaml"
    if bundled.is_file():
        return bundled.resolve()

    raise FileNotFoundError("project-classifications.yaml could not be resolved from concepts directory or package resources.")


def load_project_classifications() -> dict[str, dict[str, Any]]:
    """Load and cache the dictionary of category definitions keyed by category id."""
    global _CLASSIFICATIONS_CACHE
    if _CLASSIFICATIONS_CACHE is not None:
        return _CLASSIFICATIONS_CACHE

    try:
        path = get_project_classifications_path()
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        categories = raw.get("categories", [])
        result: dict[str, dict[str, Any]] = {}
        for cat in categories:
            if isinstance(cat, dict) and "id" in cat:
                cid = str(cat["id"]).strip().lower()
                result[cid] = {
                    "id": cid,
                    "name": str(cat.get("name", cid)),
                    "agents": [str(a) for a in cat.get("agents", [])],
                }
        _CLASSIFICATIONS_CACHE = result
        return result
    except Exception as exc:
        logger.warning("Failed loading project-classifications.yaml: %s", exc)
        return {}


def get_category_agents(category_id: str) -> list[str]:
    """Return the list of recommended agent IDs for a category from project-classifications.yaml."""
    cats = load_project_classifications()
    cid = category_id.lower().replace("_", "-")
    if cid in cats:
        return list(cats[cid].get("agents", []))
    return []


def reset_classifications_cache() -> None:
    """Reset the module-level classification cache (useful for testing)."""
    global _CLASSIFICATIONS_CACHE
    _CLASSIFICATIONS_CACHE = None
