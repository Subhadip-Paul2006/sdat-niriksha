"""Synchronize canonical repository resources into sdat/resources/.

This module establishes a deterministic, reproducible source-of-truth bridge:
- Canonical Authoritative Sources:
    config/sdat.config.yaml
    config/swarm_agent_map.yaml
    config/agents/*/scope.yaml
    config/rules/signals/*.yaml
    concepts/INDEX.yaml
    concepts/VERSION
    concepts/project-classifications.yaml
- Bundled Distribution Targets:
    sdat/resources/config/
    sdat/resources/config/agents/
    sdat/resources/rules/signals/
    sdat/resources/concepts/

Regression tests enforce byte-identical synchronization between canonical source
and bundled distribution targets to prevent accidental drift.
"""

from __future__ import annotations

import shutil
from pathlib import Path


def sync_resources(clean_stale: bool = True) -> dict[str, int]:
    """Copy canonical repository assets into sdat/resources/ and clean stale files."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    target_res = Path(__file__).resolve().parent

    # Strict isolation check: ensure target_res is inside sdat/resources
    if target_res.name != "resources" or target_res.parent.name != "sdat":
        raise RuntimeError(f"Unsafe destination directory for resource synchronization: {target_res}")

    copied_counts = {
        "config": 0,
        "agents": 0,
        "rules": 0,
        "concepts": 0,
        "cleaned": 0,
    }

    # 1. Config files
    src_config_dir = repo_root / "config"
    dest_config_dir = target_res / "config"
    dest_config_dir.mkdir(parents=True, exist_ok=True)

    expected_configs = {"sdat.config.yaml", "swarm_agent_map.yaml"}
    for cfg_name in expected_configs:
        src_file = src_config_dir / cfg_name
        if src_file.is_file():
            shutil.copy2(src_file, dest_config_dir / cfg_name)
            copied_counts["config"] += 1

    if clean_stale:
        for f in dest_config_dir.iterdir():
            if f.is_file() and f.name not in expected_configs:
                f.unlink()
                copied_counts["cleaned"] += 1
            elif f.is_dir() and f.name != "agents":
                shutil.rmtree(f)
                copied_counts["cleaned"] += 1

    # 2. Agent definitions (config/agents/*/scope.yaml and companion files)
    src_agents_dir = repo_root / "config" / "agents"
    dest_agents_dir = target_res / "config" / "agents"
    dest_agents_dir.mkdir(parents=True, exist_ok=True)

    if src_agents_dir.is_dir():
        canonical_agent_names = set()
        for agent_dir in sorted(src_agents_dir.iterdir()):
            if not agent_dir.is_dir():
                continue
            canonical_agent_names.add(agent_dir.name)
            dest_agent_sub = dest_agents_dir / agent_dir.name
            dest_agent_sub.mkdir(parents=True, exist_ok=True)

            canonical_files = set()
            for f in sorted(agent_dir.iterdir()):
                if f.is_file():
                    canonical_files.add(f.name)
                    shutil.copy2(f, dest_agent_sub / f.name)
                    copied_counts["agents"] += 1

            if clean_stale and dest_agent_sub.is_dir():
                for df in dest_agent_sub.iterdir():
                    if df.is_file() and df.name not in canonical_files:
                        df.unlink()
                        copied_counts["cleaned"] += 1
                    elif df.is_dir():
                        shutil.rmtree(df)
                        copied_counts["cleaned"] += 1

        if clean_stale:
            for dest_sub in dest_agents_dir.iterdir():
                if dest_sub.is_dir() and dest_sub.name not in canonical_agent_names:
                    shutil.rmtree(dest_sub)
                    copied_counts["cleaned"] += 1
                elif dest_sub.is_file():
                    dest_sub.unlink()
                    copied_counts["cleaned"] += 1

    # 3. Rules / signals
    src_signals_dir = repo_root / "config" / "rules" / "signals"
    dest_signals_dir = target_res / "rules" / "signals"
    dest_signals_dir.mkdir(parents=True, exist_ok=True)

    if src_signals_dir.is_dir():
        canonical_rule_names = set()
        for yml_file in src_signals_dir.glob("*.yaml"):
            canonical_rule_names.add(yml_file.name)
            shutil.copy2(yml_file, dest_signals_dir / yml_file.name)
            copied_counts["rules"] += 1

        if clean_stale:
            for df in dest_signals_dir.iterdir():
                if df.is_file() and df.name not in canonical_rule_names:
                    df.unlink()
                    copied_counts["cleaned"] += 1
                elif df.is_dir():
                    shutil.rmtree(df)
                    copied_counts["cleaned"] += 1

    # 4. Concepts metadata
    src_concepts_dir = repo_root / "concepts"
    dest_concepts_dir = target_res / "concepts"
    dest_concepts_dir.mkdir(parents=True, exist_ok=True)

    expected_concepts = {"INDEX.yaml", "VERSION", "project-classifications.yaml"}
    for c_file in expected_concepts:
        src_file = src_concepts_dir / c_file
        if src_file.is_file():
            shutil.copy2(src_file, dest_concepts_dir / c_file)
            copied_counts["concepts"] += 1

    if clean_stale:
        for df in dest_concepts_dir.iterdir():
            if df.is_file() and df.name not in expected_concepts:
                df.unlink()
                copied_counts["cleaned"] += 1
            elif df.is_dir():
                shutil.rmtree(df)
                copied_counts["cleaned"] += 1

    return copied_counts


if __name__ == "__main__":
    counts = sync_resources()
    print(f"Synchronized resources into sdat/resources: {counts}")
