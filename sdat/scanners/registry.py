"""Scanner registry — maps file extensions to scanner modules."""

from __future__ import annotations

from pathlib import Path

# Phase 0 stub registry — all scanners are no-ops that produce empty signal lists.
# Phase 2+ replaces each entry with a real scanner implementation.

REGISTRY: dict[str, dict[str, Any]] = {
    "python": {
        "extensions": [".py"],
        "module": "sdat.scanners.python_scanner",
        "enabled": True,
    },
    "typescript": {
        "extensions": [".ts", ".tsx", ".js", ".jsx"],
        "module": "sdat.scanners.typescript_scanner",
        "enabled": False,  # Phase 3
    },
    "go": {
        "extensions": [".go"],
        "module": "sdat.scanners.go_scanner",
        "enabled": False,  # Phase 4
    },
    "php": {
        "extensions": [".php"],
        "module": "sdat.scanners.php_scanner",
        "enabled": False,  # Phase 4
    },
    "java": {
        "extensions": [".java", ".kt"],
        "module": "sdat.scanners.java_scanner",
        "enabled": False,  # Phase 4
    },
    "ruby": {
        "extensions": [".rb"],
        "module": "sdat.scanners.ruby_scanner",
        "enabled": False,  # Phase 4
    },
    "react": {
        "extends": "typescript",
        "markers": ["react", "next", "jsx"],
        "module": "sdat.scanners.react_scanner",
        "enabled": False,  # Phase 5
    },
    "vue": {
        "extends": "typescript",
        "markers": ["vue", "nuxt"],
        "module": "sdat.scanners.vue_scanner",
        "enabled": False,  # Phase 5
    },
    "svelte": {
        "extends": "typescript",
        "markers": ["svelte"],
        "module": "sdat.scanners.svelte_scanner",
        "enabled": False,  # Phase 5
    },
    "angular": {
        "extends": "typescript",
        "markers": ["angular"],
        "module": "sdat.scanners.angular_scanner",
        "enabled": False,  # Phase 5
    },
}


def get_scanner(name: str) -> dict[str, Any] | None:
    """Return scanner config by name, or None if not registered."""
    return REGISTRY.get(name)


def get_enabled_scanners() -> list[dict[str, Any]]:
    """Return list of enabled scanner configs."""
    return [s for s in REGISTRY.values() if s.get("enabled", False)]


def extension_to_scanner(ext: str) -> str | None:
    """Map a file extension to its scanner name."""
    ext_lower = ext.lower()
    for name, config in REGISTRY.items():
        if ext_lower in [e.lower() for e in config.get("extensions", [])]:
            return name
    return None
