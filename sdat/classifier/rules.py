"""Declarative heuristics and rules for workload classification.

Evaluates evidence across:
1. Package manifests and dependency declarations (package.json, pyproject.toml, requirements.txt, Cargo.toml, go.mod)
2. Sentinel files and directory structure patterns
3. Observed scanner AST facts (frameworks, libraries, call patterns)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

from sdat.classifier.models import WorkloadCategory

# Manifest-based dependency indicator mappings
# Category -> Set of package / dependency identifiers
DEPENDENCY_INDICATORS: dict[str, dict[str, float]] = {
    WorkloadCategory.FRONTEND.value: {
        # JS/TS web frameworks & UI
        "react": 0.9,
        "react-dom": 0.9,
        "vue": 0.9,
        "svelte": 0.9,
        "@angular/core": 0.9,
        "angular": 0.85,
        "vite": 0.8,
        "webpack": 0.6,
        "tailwindcss": 0.6,
        "solid-js": 0.9,
        "preact": 0.9,
        "lit": 0.85,
        "astro": 0.85,
        "gatsby": 0.85,
    },
    WorkloadCategory.BACKEND.value: {
        # Python backend
        "fastapi": 0.95,
        "django": 0.95,
        "flask": 0.9,
        "starlette": 0.85,
        "tornado": 0.85,
        "sanic": 0.85,
        "aiohttp": 0.8,
        "uvicorn": 0.75,
        "gunicorn": 0.75,
        # Node/TS backend
        "express": 0.95,
        "fastify": 0.95,
        "koa": 0.9,
        "@nestjs/core": 0.95,
        "nestjs": 0.95,
        "hapi": 0.9,
        "apollo-server": 0.85,
        # Go backend
        "github.com/gin-gonic/gin": 0.95,
        "github.com/labstack/echo": 0.95,
        "github.com/gofiber/fiber": 0.95,
        "google.golang.org/grpc": 0.85,
        "github.com/gorilla/mux": 0.9,
        # Rust backend
        "actix-web": 0.95,
        "axum": 0.95,
        "rocket": 0.95,
        "warp": 0.9,
        "tide": 0.9,
    },
    WorkloadCategory.FULLSTACK.value: {
        # Fullstack JS/TS frameworks
        "next": 0.95,
        "nuxt": 0.95,
        "@sveltejs/kit": 0.95,
        "@remix-run/react": 0.95,
        "blitzjs": 0.95,
    },
    WorkloadCategory.CLI_TOOL.value: {
        # Python CLI
        "click": 0.9,
        "typer": 0.9,
        "argparse": 0.6,
        "rich": 0.65,
        "fire": 0.85,
        "docopt": 0.85,
        # JS CLI
        "commander": 0.9,
        "yargs": 0.9,
        "meow": 0.85,
        "cac": 0.85,
        "oclif": 0.9,
        # Rust CLI
        "clap": 0.95,
        "structopt": 0.9,
        "argh": 0.9,
        # Go CLI
        "github.com/spf13/cobra": 0.95,
        "github.com/urfave/cli": 0.9,
    },
    WorkloadCategory.DESKTOP.value: {
        "electron": 0.95,
        "@tauri-apps/api": 0.95,
        "pyqt5": 0.95,
        "pyqt6": 0.95,
        "pyside2": 0.95,
        "pyside6": 0.95,
        "tkinter": 0.85,
        "wxpython": 0.9,
        "flet": 0.9,
        "tauri": 0.95,
        "egui": 0.9,
        "iced": 0.9,
    },
    WorkloadCategory.MOBILE.value: {
        "react-native": 0.95,
        "expo": 0.95,
        "@capacitor/core": 0.95,
        "cordova": 0.9,
        "flutter": 0.95,
    },
    WorkloadCategory.GAMING.value: {
        "pygame": 0.95,
        "arcade": 0.95,
        "godot": 0.95,
        "ursina": 0.95,
        "panda3d": 0.95,
        "pyglet": 0.9,
        "bevy": 0.95,
        "macroquad": 0.95,
        "wgpu": 0.85,
        "ggez": 0.95,
    },
    WorkloadCategory.DATA_ENGINEERING.value: {
        "pyspark": 0.95,
        "apache-beam": 0.95,
        "dbt-core": 0.95,
        "airflow": 0.95,
        "apache-airflow": 0.95,
        "prefect": 0.9,
        "dagster": 0.9,
        "great_expectations": 0.85,
        "duckdb": 0.8,
        "kafka-python": 0.85,
        "confluent-kafka": 0.85,
        "delta-spark": 0.9,
    },
    WorkloadCategory.ML_PIPELINE.value: {
        "torch": 0.95,
        "torchvision": 0.9,
        "tensorflow": 0.95,
        "keras": 0.9,
        "scikit-learn": 0.85,
        "transformers": 0.95,
        "huggingface-hub": 0.85,
        "lightgbm": 0.85,
        "xgboost": 0.85,
        "spacy": 0.85,
        "diffusers": 0.9,
        "ultralytics": 0.9,
        "accelerate": 0.85,
    },
    WorkloadCategory.BLOCKCHAIN.value: {
        "web3": 0.95,
        "ethers": 0.95,
        "viem": 0.95,
        "wagmi": 0.9,
        "hardhat": 0.95,
        "solana": 0.95,
        "@solana/web3.js": 0.95,
        "eth-account": 0.9,
        "brownie": 0.95,
        "ape": 0.9,
    },
    WorkloadCategory.DEVOPS_PLATFORM.value: {
        "kubernetes": 0.85,
        "docker": 0.8,
        "ansible": 0.9,
        "terraform": 0.9,
        "pulumi": 0.9,
    },
    WorkloadCategory.CYBERSECURITY.value: {
        "scapy": 0.9,
        "cryptography": 0.7,
        "impacket": 0.95,
        "paramiko": 0.6,
        "nmap": 0.9,
    },
    WorkloadCategory.LIBRARY_SDK.value: {
        "tsup": 0.95,
        "rollup": 0.9,
        "microbundle": 0.95,
        "unbuild": 0.95,
        "pkgroll": 0.95,
        "flit-core": 0.95,
        "flit": 0.95,
        "hatchling": 0.95,
        "hatch": 0.9,
        "setuptools": 0.85,
        "poetry-core": 0.95,
        "twine": 0.9,
        "maturin": 0.95,
        "cbindgen": 0.95,
        "wasm-pack": 0.95,
        "sphinx": 0.8,
        "mkdocs": 0.75,
    },
}

# Directory and sentinel path patterns (relative to target_root)
SENTINEL_PATTERNS: list[tuple[str, str, float]] = [
    # (relative path / glob indicator, category, score boost)
    ("app/page.tsx", WorkloadCategory.FRONTEND.value, 0.9),
    ("app/page.jsx", WorkloadCategory.FRONTEND.value, 0.9),
    ("src/App.tsx", WorkloadCategory.FRONTEND.value, 0.9),
    ("src/App.jsx", WorkloadCategory.FRONTEND.value, 0.9),
    ("src/App.vue", WorkloadCategory.FRONTEND.value, 0.9),
    ("src/index.tsx", WorkloadCategory.FRONTEND.value, 0.8),
    ("src/index.jsx", WorkloadCategory.FRONTEND.value, 0.8),
    ("src/components", WorkloadCategory.FRONTEND.value, 0.8),
    ("components", WorkloadCategory.FRONTEND.value, 0.75),
    ("src/pages", WorkloadCategory.FRONTEND.value, 0.85),
    ("pages", WorkloadCategory.FRONTEND.value, 0.8),
    ("vite.config.ts", WorkloadCategory.FRONTEND.value, 0.85),
    ("vite.config.js", WorkloadCategory.FRONTEND.value, 0.85),
    ("next.config.js", WorkloadCategory.FULLSTACK.value, 0.95),
    ("next.config.mjs", WorkloadCategory.FULLSTACK.value, 0.95),
    ("next.config.ts", WorkloadCategory.FULLSTACK.value, 0.95),
    ("nuxt.config.ts", WorkloadCategory.FULLSTACK.value, 0.95),
    ("nuxt.config.js", WorkloadCategory.FULLSTACK.value, 0.95),
    ("svelte.config.js", WorkloadCategory.FRONTEND.value, 0.9),
    ("tailwind.config.js", WorkloadCategory.FRONTEND.value, 0.7),
    ("tailwind.config.ts", WorkloadCategory.FRONTEND.value, 0.7),
    # Backend sentinels
    ("app/api", WorkloadCategory.BACKEND.value, 0.95),
    ("pages/api", WorkloadCategory.BACKEND.value, 0.95),
    ("src/app/api", WorkloadCategory.BACKEND.value, 0.95),
    ("src/pages/api", WorkloadCategory.BACKEND.value, 0.95),
    ("wsgi.py", WorkloadCategory.BACKEND.value, 0.95),
    ("asgi.py", WorkloadCategory.BACKEND.value, 0.95),
    ("alembic.ini", WorkloadCategory.BACKEND.value, 0.85),
    ("prisma/schema.prisma", WorkloadCategory.BACKEND.value, 0.85),
    ("routes", WorkloadCategory.BACKEND.value, 0.8),
    ("controllers", WorkloadCategory.BACKEND.value, 0.8),
    ("api", WorkloadCategory.BACKEND.value, 0.8),
    ("endpoints", WorkloadCategory.BACKEND.value, 0.8),
    ("handlers", WorkloadCategory.BACKEND.value, 0.75),
    # CLI sentinels
    ("cmd", WorkloadCategory.CLI_TOOL.value, 0.85),
    ("cli", WorkloadCategory.CLI_TOOL.value, 0.85),
    ("cli.py", WorkloadCategory.CLI_TOOL.value, 0.9),
    # Desktop sentinels
    ("src-tauri", WorkloadCategory.DESKTOP.value, 0.95),
    ("electron", WorkloadCategory.DESKTOP.value, 0.9),
    # Mobile sentinels
    ("ios", WorkloadCategory.MOBILE.value, 0.85),
    ("android", WorkloadCategory.MOBILE.value, 0.85),
    ("AndroidManifest.xml", WorkloadCategory.MOBILE.value, 0.95),
    ("pubspec.yaml", WorkloadCategory.MOBILE.value, 0.9),
    # Game sentinels
    ("project.godot", WorkloadCategory.GAMING.value, 0.95),
    (".godot", WorkloadCategory.GAMING.value, 0.95),
    # Data engineering sentinels
    ("dbt_project.yml", WorkloadCategory.DATA_ENGINEERING.value, 0.95),
    ("airflow/dags", WorkloadCategory.DATA_ENGINEERING.value, 0.95),
    ("dags", WorkloadCategory.DATA_ENGINEERING.value, 0.9),
    # AI/ML sentinels
    ("checkpoints", WorkloadCategory.ML_PIPELINE.value, 0.85),
    ("saved_models", WorkloadCategory.ML_PIPELINE.value, 0.85),
    # Blockchain sentinels
    ("contracts", WorkloadCategory.BLOCKCHAIN.value, 0.9),
    ("hardhat.config.js", WorkloadCategory.BLOCKCHAIN.value, 0.95),
    ("hardhat.config.ts", WorkloadCategory.BLOCKCHAIN.value, 0.95),
    ("foundry.toml", WorkloadCategory.BLOCKCHAIN.value, 0.95),
    # Library / SDK sentinels
    ("src/lib.rs", WorkloadCategory.LIBRARY_SDK.value, 0.95),
    ("lib.rs", WorkloadCategory.LIBRARY_SDK.value, 0.90),
]


def extract_package_json_dependencies(package_json_path: Path) -> dict[str, str]:
    """Parse dependencies and devDependencies from package.json."""
    if not package_json_path.is_file():
        return {}
    try:
        data = json.loads(package_json_path.read_text(encoding="utf-8"))
        deps: dict[str, str] = {}
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            sec_dict = data.get(section, {})
            if isinstance(sec_dict, dict):
                for k, v in sec_dict.items():
                    deps[k.lower().strip()] = str(v)
        return deps
    except Exception:
        return {}


def extract_requirements_txt_dependencies(req_path: Path) -> list[str]:
    """Parse library names from requirements.txt."""
    if not req_path.is_file():
        return []
    libs: list[str] = []
    try:
        for line in req_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            # Match package name before any specifier (==, >=, <=, ~=, !=, [, ;)
            match = re.match(r"^([a-zA-Z0-9_\-\.]+)", line)
            if match:
                libs.append(match.group(1).lower())
    except Exception:
        pass
    return libs


def extract_pyproject_dependencies(pyproject_path: Path) -> list[str]:
    """Extract declared dependencies from pyproject.toml."""
    if not pyproject_path.is_file():
        return []
    deps: list[str] = []
    try:
        content = pyproject_path.read_text(encoding="utf-8")
        # Try standard tomllib if Python 3.11+, fallback to tomli if Python < 3.11
        if tomllib is not None:
            try:
                parsed = tomllib.loads(content)
                # 1. PEP 621 project.dependencies
                proj_deps = parsed.get("project", {}).get("dependencies", [])
                if isinstance(proj_deps, list):
                    for d in proj_deps:
                        m = re.match(r"^([a-zA-Z0-9_\-\.]+)", str(d).strip())
                        if m:
                            deps.append(m.group(1).lower())
                # 2. Poetry tool.poetry.dependencies
                poetry_deps = parsed.get("tool", {}).get("poetry", {}).get("dependencies", {})
                if isinstance(poetry_deps, dict):
                    for k in poetry_deps.keys():
                        if k.lower() != "python":
                            deps.append(k.lower())
                # 3. Flit tool.flit.metadata
                flit_reqs = parsed.get("tool", {}).get("flit", {}).get("metadata", {}).get("requires", [])
                if isinstance(flit_reqs, list):
                    for r in flit_reqs:
                        m = re.match(r"^([a-zA-Z0-9_\-\.]+)", str(r).strip())
                        if m:
                            deps.append(m.group(1).lower())
                return deps
            except Exception:
                pass

        # Fallback regex parsing
        for line in content.splitlines():
            line = line.strip()
            m = re.match(r'^"?([a-zA-Z0-9_\-\.]+)"?\s*(?:>=|==|<=|~=|\^)', line)
            if m:
                pkg = m.group(1).lower()
                if pkg not in ("python", "version", "name"):
                    deps.append(pkg)
    except Exception:
        pass
    return deps


def extract_cargo_dependencies(cargo_path: Path) -> list[str]:
    """Extract declared crates from Cargo.toml."""
    if not cargo_path.is_file():
        return []
    crates: list[str] = []
    try:
        in_deps = False
        for line in cargo_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                in_deps = "dependencies" in line.lower()
                continue
            if in_deps:
                m = re.match(r"^([a-zA-Z0-9_\-]+)\s*=", line)
                if m:
                    crates.append(m.group(1).lower())
    except Exception:
        pass
    return crates


def extract_go_mod_dependencies(gomod_path: Path) -> list[str]:
    """Extract declared modules from go.mod."""
    if not gomod_path.is_file():
        return []
    mods: list[str] = []
    try:
        in_require = False
        for line in gomod_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("require ("):
                in_require = True
                continue
            if in_require and line == ")":
                in_require = False
                continue
            if in_require or line.startswith("require "):
                parts = line.replace("require ", "").split()
                if parts:
                    mods.append(parts[0].lower())
    except Exception:
        pass
    return mods
