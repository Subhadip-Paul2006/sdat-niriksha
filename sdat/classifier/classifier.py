"""Intelligent Project Workload Classifier.

Determines the observed technical and workload profile of a repository
from multiple sources of structural evidence, rejecting one-language-to-one-purpose mappings.

Conforms to:
- TRD.md §2.1–2.5 (Deterministic Classification Heuristics)
- AGENTS.md §5 Rule 7 (Names are clues; behavior is evidence)
- SDAT-DEF-05 Remediation Requirements
"""

from __future__ import annotations

import logging
from collections import defaultdict
from pathlib import Path

from sdat.classifier.loader import get_category_agents
from sdat.classifier.models import (
    FrameworkEvidence,
    LanguageEvidence,
    ProjectProfile,
    WorkloadCategory,
)
from sdat.classifier.rules import (
    DEPENDENCY_INDICATORS,
    SENTINEL_PATTERNS,
    extract_cargo_dependencies,
    extract_go_mod_dependencies,
    extract_package_json_dependencies,
    extract_pyproject_dependencies,
    extract_requirements_txt_dependencies,
)
from sdat.fs import safe_walk
from sdat.models import EvidenceFact, EvidenceKind

logger = logging.getLogger(__name__)


class ProjectWorkloadClassifier:
    """Classifies repository workload category based on structural evidence."""

    LANGUAGE_EXTENSIONS: dict[str, tuple[str, ...]] = {
        "python": (".py", ".pyi"),
        "typescript": (".ts", ".tsx"),
        "javascript": (".js", ".jsx", ".mjs", ".cjs"),
        "go": (".go",),
        "rust": (".rs",),
        "c_cpp": (".c", ".cpp", ".cc", ".cxx", ".h", ".hpp"),
        "php": (".php",),
        "java": (".java", ".kt"),
    }

    def __init__(self, target_root: Path | str) -> None:
        self.target_root = Path(target_root).resolve()

    def classify(
        self,
        correlated_facts: list[EvidenceFact] | None = None,
        user_project_type: str | None = None,
    ) -> ProjectProfile:
        """Synthesize a complete ProjectProfile for the target repository."""
        correlated_facts = correlated_facts or []

        # 1. USER OVERRIDE PRIORITY
        # An explicit CLI or configuration override strictly supersedes automatic classification
        if user_project_type and user_project_type.strip().lower() != "auto":
            normalized_primary = WorkloadCategory.normalize(user_project_type)
            applicable_agents = get_category_agents(normalized_primary)
            languages = self._detect_languages()
            frameworks = self._extract_frameworks(correlated_facts)

            return ProjectProfile(
                primary_type=normalized_primary,
                secondary_types=[],
                confidence=1.0,
                languages=languages,
                frameworks=frameworks,
                supporting_evidence=[f"Explicit user override provided: '{user_project_type}' -> '{normalized_primary}'"],
                conflicting_evidence=[],
                source="user_override",
                is_user_overridden=True,
                applicable_agents=applicable_agents,
                scores={normalized_primary: 1.0},
                manifest_files_analyzed=[],
            )

        # 2. AUTOMATIC EVIDENCE-BASED CLASSIFICATION
        manifest_files: list[str] = []
        category_scores: dict[str, float] = defaultdict(float)
        supporting: dict[str, list[str]] = defaultdict(list)
        detected_frameworks_map: dict[str, FrameworkEvidence] = {}

        # A. Manifest & Dependency Analysis
        # package.json
        pkg_json = self.target_root / "package.json"
        if pkg_json.is_file():
            manifest_files.append("package.json")
            pkg_deps = extract_package_json_dependencies(pkg_json)
            for dep_name, version in pkg_deps.items():
                self._match_dependency(
                    dep_name=dep_name,
                    version=version,
                    source="package.json",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )
            # Check for JS/TS library signatures
            try:
                import json
                pkg_data = json.loads(pkg_json.read_text(encoding="utf-8"))
                has_lib_fields = any(field in pkg_data for field in ("types", "typings", "exports", "main", "module"))
                has_app_framework = any(
                    k in pkg_deps for k in ("react", "next", "vue", "express", "fastify", "@nestjs/core", "electron")
                )
                if has_lib_fields and not has_app_framework:
                    category_scores[WorkloadCategory.LIBRARY_SDK.value] += 0.85
                    supporting[WorkloadCategory.LIBRARY_SDK.value].append(
                        "Package manifest defines library exports/types without web application frameworks."
                    )
            except Exception:
                pass

        # pyproject.toml
        pyproj = self.target_root / "pyproject.toml"
        if pyproj.is_file():
            manifest_files.append("pyproject.toml")
            py_deps = extract_pyproject_dependencies(pyproj)
            for dep_name in py_deps:
                self._match_dependency(
                    dep_name=dep_name,
                    version=None,
                    source="pyproject.toml",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )
            # Check for Python library/package signature
            try:
                content = pyproj.read_text(encoding="utf-8")
                has_build = (
                    "[build-system]" in content
                    or "tool.flit" in content
                    or "tool.poetry" in content
                    or "tool.hatch" in content
                    or "tool.setuptools" in content
                )
                has_app = any(
                    k in py_deps for k in ("fastapi", "django", "flask", "click", "pygame", "pyspark", "torch", "transformers")
                )
                if has_build and not has_app:
                    category_scores[WorkloadCategory.LIBRARY_SDK.value] += 0.85
                    supporting[WorkloadCategory.LIBRARY_SDK.value].append(
                        "pyproject.toml defines build system/packaging metadata without application frameworks."
                    )
            except Exception:
                pass

        # requirements.txt
        req_txt = self.target_root / "requirements.txt"
        if req_txt.is_file():
            manifest_files.append("requirements.txt")
            req_deps = extract_requirements_txt_dependencies(req_txt)
            for dep_name in req_deps:
                self._match_dependency(
                    dep_name=dep_name,
                    version=None,
                    source="requirements.txt",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )

        # Cargo.toml
        cargo = self.target_root / "Cargo.toml"
        if cargo.is_file():
            manifest_files.append("Cargo.toml")
            cargo_deps = extract_cargo_dependencies(cargo)
            for dep_name in cargo_deps:
                self._match_dependency(
                    dep_name=dep_name,
                    version=None,
                    source="Cargo.toml",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )
            # Check for Rust crate library signatures
            try:
                content = cargo.read_text(encoding="utf-8")
                has_lib_section = "[lib]" in content or (self.target_root / "src" / "lib.rs").is_file()
                has_bin_section = "[[bin]]" in content or (self.target_root / "src" / "main.rs").is_file()
                if has_lib_section and not has_bin_section:
                    category_scores[WorkloadCategory.LIBRARY_SDK.value] += 0.90
                    supporting[WorkloadCategory.LIBRARY_SDK.value].append(
                        "Cargo manifest defines library target (src/lib.rs) without application binary entry point."
                    )
            except Exception:
                pass

        # go.mod
        gomod = self.target_root / "go.mod"
        if gomod.is_file():
            manifest_files.append("go.mod")
            go_deps = extract_go_mod_dependencies(gomod)
            for dep_name in go_deps:
                self._match_dependency(
                    dep_name=dep_name,
                    version=None,
                    source="go.mod",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )

        # B. Directory & Sentinel Pattern Analysis
        for rel_pattern, category, boost in SENTINEL_PATTERNS:
            candidate_path = self.target_root / rel_pattern
            if candidate_path.exists():
                category_scores[category] += boost
                supporting[category].append(f"Found sentinel structure: '{rel_pattern}' (+{boost:.2f})")

        # C. Scanner AST Facts Correlation
        for fact in correlated_facts:
            # Check fact framework and library
            for token in (fact.framework, fact.library):
                if token:
                    self._match_dependency(
                        dep_name=token.lower().strip(),
                        version=None,
                        source=f"ast_fact:{fact.language}",
                        category_scores=category_scores,
                        supporting=supporting,
                        detected_frameworks=detected_frameworks_map,
                    )

            # Check calls or imports with strong indicators
            if fact.kind == EvidenceKind.IMPORT:
                subj = fact.subject.lower().strip()
                self._match_dependency(
                    dep_name=subj,
                    version=None,
                    source=f"import:{fact.language}",
                    category_scores=category_scores,
                    supporting=supporting,
                    detected_frameworks=detected_frameworks_map,
                )

        # D. Detect Languages
        languages = self._detect_languages()

        # E. Synthesize Primary and Secondary Workloads
        # Normalize fullstack dynamics:
        # If project has Next.js or both frontend and backend scores, evaluate fullstack
        has_frontend_score = category_scores.get(WorkloadCategory.FRONTEND.value, 0.0) >= 0.8
        has_backend_score = category_scores.get(WorkloadCategory.BACKEND.value, 0.0) >= 0.8
        has_fullstack_marker = category_scores.get(WorkloadCategory.FULLSTACK.value, 0.0) >= 0.8

        if has_fullstack_marker or (has_frontend_score and has_backend_score):
            synthesized_score = (
                category_scores.get(WorkloadCategory.FRONTEND.value, 0.0)
                + category_scores.get(WorkloadCategory.BACKEND.value, 0.0)
                + category_scores.get(WorkloadCategory.FULLSTACK.value, 0.0)
            )
            category_scores[WorkloadCategory.FULLSTACK.value] = max(
                category_scores.get(WorkloadCategory.FULLSTACK.value, 0.0),
                synthesized_score,
            )
            supporting[WorkloadCategory.FULLSTACK.value].append(
                "Simultaneous presence of frontend UI and backend services indicates a Full-Stack architecture."
            )

        # Sort categories by score descending
        ranked_categories = sorted(
            category_scores.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        conflicting_evidence: list[str] = []
        if not ranked_categories or ranked_categories[0][1] < 0.5:
            # Safe, explainable fallback for unclassified projects
            primary_type = WorkloadCategory.UNKNOWN.value
            confidence = 0.0
            supporting_list = ["Insufficient structural or manifest markers to determine project purpose with confidence."]
            secondary_types: list[str] = []
        elif (
            len(ranked_categories) >= 2
            and abs(ranked_categories[0][1] - ranked_categories[1][1]) <= 0.15
            and ranked_categories[1][1] >= 0.7
            and {ranked_categories[0][0], ranked_categories[1][0]} != {WorkloadCategory.FRONTEND.value, WorkloadCategory.BACKEND.value}
            and WorkloadCategory.FULLSTACK.value not in (ranked_categories[0][0], ranked_categories[1][0])
        ):
            # Ambiguous project: two competing, disparate workload signatures of nearly equal strength
            cat1, sc1 = ranked_categories[0]
            cat2, sc2 = ranked_categories[1]
            primary_type = WorkloadCategory.AMBIGUOUS.value
            confidence = 0.50
            supporting_list = [
                f"Conflicting, balanced indicators detected for both '{cat1}' ({sc1:.2f}) and '{cat2}' ({sc2:.2f}); marked ambiguous for safe fallback."
            ]
            secondary_types = [cat1, cat2]
            conflicting_evidence = [
                f"Competing signature '{cat1}' (+{sc1:.2f}) vs '{cat2}' (+{sc2:.2f}): cannot deterministically select single primary workload."
            ]
        else:
            primary_type = ranked_categories[0][0]
            top_score = ranked_categories[0][1]
            # Normalize confidence between 0.65 and 0.98; a strong manifest indicator (~0.95) yields ~0.86
            confidence = min(0.98, max(0.65, round(top_score / (top_score + 0.15), 2)))
            supporting_list = supporting.get(primary_type, [])

            # Identify secondary categories with score >= 0.7
            secondary_types = []
            for cat, sc in ranked_categories[1:]:
                if sc >= 0.7 and cat != primary_type:
                    secondary_types.append(cat)
                    conflicting_evidence.append(
                        f"Secondary signals detected for '{cat}' (score: {sc:.2f}): {', '.join(supporting.get(cat, [])[:2])}"
                    )

        applicable_agents = get_category_agents(primary_type)
        for sec in secondary_types:
            for ag in get_category_agents(sec):
                if ag not in applicable_agents:
                    applicable_agents.append(ag)

        return ProjectProfile(
            primary_type=primary_type,
            secondary_types=secondary_types,
            confidence=confidence,
            languages=languages,
            frameworks=list(detected_frameworks_map.values()),
            supporting_evidence=supporting_list,
            conflicting_evidence=conflicting_evidence,
            source="automatic_heuristic",
            is_user_overridden=False,
            applicable_agents=applicable_agents,
            scores=dict(category_scores),
            manifest_files_analyzed=manifest_files,
        )

    def _match_dependency(
        self,
        dep_name: str,
        version: str | None,
        source: str,
        category_scores: dict[str, float],
        supporting: dict[str, list[str]],
        detected_frameworks: dict[str, FrameworkEvidence],
    ) -> None:
        """Score dependency indicators against workload categories."""
        dep_clean = dep_name.lower().strip()
        matched = False

        for category, indicators in DEPENDENCY_INDICATORS.items():
            for indicator_name, weight in indicators.items():
                if dep_clean == indicator_name or dep_clean.startswith(f"{indicator_name}/"):
                    category_scores[category] += weight
                    supporting[category].append(
                        f"Found dependency '{dep_clean}' from {source} (+{weight:.2f})"
                    )
                    matched = True

        if matched and dep_clean not in detected_frameworks:
            detected_frameworks[dep_clean] = FrameworkEvidence(
                name=dep_clean,
                confidence=0.95,
                version_hint=version,
                manifest_source=source,
            )

    def _detect_languages(self) -> list[LanguageEvidence]:
        """Detect programming languages present in the target repository."""
        counts: dict[str, int] = defaultdict(int)
        extensions_found: dict[str, set[str]] = defaultdict(set)
        total_files = 0

        # Fast shallow safe traversal pruning ignored directories
        for _root_dir, _dirs, files in safe_walk(self.target_root, exclude_dirs={"target"}):
            for file_name in files:
                ext = Path(file_name).suffix.lower()
                for lang, lang_exts in self.LANGUAGE_EXTENSIONS.items():
                    if ext in lang_exts:
                        counts[lang] += 1
                        extensions_found[lang].add(ext)
                        total_files += 1

        results: list[LanguageEvidence] = []
        for lang, count in sorted(counts.items(), key=lambda x: x[1], reverse=True):
            confidence = min(1.0, round(count / max(1, total_files) * 2.0, 2)) if total_files > 0 else 1.0
            results.append(
                LanguageEvidence(
                    name=lang,
                    confidence=max(0.5, confidence),
                    file_count=count,
                    extensions=tuple(sorted(extensions_found[lang])),
                )
            )

        return results

    def _extract_frameworks(self, correlated_facts: list[EvidenceFact]) -> list[FrameworkEvidence]:
        """Extract observed frameworks from evidence facts."""
        seen: dict[str, FrameworkEvidence] = {}
        for fact in correlated_facts:
            for token in (fact.framework, fact.library):
                if token:
                    tok_clean = token.lower().strip()
                    if tok_clean not in seen:
                        seen[tok_clean] = FrameworkEvidence(
                            name=tok_clean,
                            confidence=0.95,
                            manifest_source=f"ast_fact:{fact.language}",
                        )
        return list(seen.values())
