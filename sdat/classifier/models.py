"""Data models for intelligent project workload classification.

Conforms to:
- TRD.md §2 (Project Classifier & ProjectProfile)
- AGENTS.md §2 (Input Contract - project_profile & classification)
- AGENTS.md §5 Rule 7 (Language describes how code is written; workload describes what it does)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class WorkloadCategory(str, Enum):
    """Supported project workload categories per concepts/project-classifications.yaml."""
    BACKEND = "backend"
    FRONTEND = "frontend"
    FULLSTACK = "fullstack"
    CLI_TOOL = "cli-tool"
    DESKTOP = "desktop"
    MOBILE = "mobile"
    GAMING = "gaming"
    DATA_ENGINEERING = "data-engineering"
    ML_PIPELINE = "ml-pipeline"
    ML_SERVING = "ml-serving"
    LIBRARY_SDK = "library-sdk"
    BLOCKCHAIN = "blockchain"
    DEVOPS_PLATFORM = "devops-platform"
    CYBERSECURITY = "cybersecurity"
    STREAMING = "streaming"
    IOT = "iot"
    VOICE_AI = "voice-ai"
    VIDEO_PLATFORM = "video-platform"
    SAAS = "saas"
    ECOMMERCE = "ecommerce"
    FINTECH = "fintech"
    HEALTHTECH = "healthtech"
    EDTECH = "edtech"
    API_GATEWAY = "api-gateway"
    CHATBOT = "chatbot"
    SEARCH_ENGINE = "search-engine"
    ANALYTICS_PLATFORM = "analytics-platform"
    LOW_CODE = "low-code"
    UNKNOWN = "unknown"
    AMBIGUOUS = "ambiguous"

    @classmethod
    def normalize(cls, raw: str | None) -> str:
        """Normalize free-form or user-provided category name to canonical ID."""
        if not raw:
            return cls.UNKNOWN.value
        cleaned = raw.strip().lower().replace("_", "-")
        # Direct match
        for member in cls:
            if member.value == cleaned:
                return member.value
        # Common synonyms and shorthand mappings
        aliases: dict[str, str] = {
            "api": cls.BACKEND.value,
            "backend-web": cls.BACKEND.value,
            "backend-service": cls.BACKEND.value,
            "server": cls.BACKEND.value,
            "microservice": cls.BACKEND.value,
            "rest-api": cls.BACKEND.value,
            "web-api": cls.BACKEND.value,
            "frontend-web": cls.FRONTEND.value,
            "ui": cls.FRONTEND.value,
            "web": cls.FRONTEND.value,
            "react": cls.FRONTEND.value,
            "vue": cls.FRONTEND.value,
            "angular": cls.FRONTEND.value,
            "svelte": cls.FRONTEND.value,
            "full-stack": cls.FULLSTACK.value,
            "full_stack": cls.FULLSTACK.value,
            "nextjs": cls.FULLSTACK.value,
            "next": cls.FULLSTACK.value,
            "cli": cls.CLI_TOOL.value,
            "clitool": cls.CLI_TOOL.value,
            "cli-tools": cls.CLI_TOOL.value,
            "tool": cls.CLI_TOOL.value,
            "game": cls.GAMING.value,
            "games": cls.GAMING.value,
            "game-development": cls.GAMING.value,
            "game-dev": cls.GAMING.value,
            "ml": cls.ML_PIPELINE.value,
            "ai": cls.ML_PIPELINE.value,
            "machine-learning": cls.ML_PIPELINE.value,
            "nlp": cls.ML_PIPELINE.value,
            "data": cls.DATA_ENGINEERING.value,
            "data-eng": cls.DATA_ENGINEERING.value,
            "etl": cls.DATA_ENGINEERING.value,
            "pipeline": cls.DATA_ENGINEERING.value,
            "lib": cls.LIBRARY_SDK.value,
            "library": cls.LIBRARY_SDK.value,
            "sdk": cls.LIBRARY_SDK.value,
            "package": cls.LIBRARY_SDK.value,
            "web3": cls.BLOCKCHAIN.value,
            "blockchain-web3": cls.BLOCKCHAIN.value,
            "crypto": cls.BLOCKCHAIN.value,
            "devops": cls.DEVOPS_PLATFORM.value,
            "infra": cls.DEVOPS_PLATFORM.value,
            "platform": cls.DEVOPS_PLATFORM.value,
            "sec": cls.CYBERSECURITY.value,
            "security": cls.CYBERSECURITY.value,
            "app": cls.UNKNOWN.value,
            "mixed": cls.AMBIGUOUS.value,
        }
        return aliases.get(cleaned, cleaned)


@dataclass(frozen=True)
class LanguageEvidence:
    """Detected programming language in the target codebase."""
    name: str
    confidence: float = 1.0
    file_count: int = 0
    extensions: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "confidence": round(self.confidence, 2),
            "file_count": self.file_count,
            "extensions": list(self.extensions),
        }


@dataclass(frozen=True)
class FrameworkEvidence:
    """Detected library, framework, or runtime dependency."""
    name: str
    confidence: float = 1.0
    version_hint: str | None = None
    manifest_source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "confidence": round(self.confidence, 2),
            "version_hint": self.version_hint,
            "manifest_source": self.manifest_source,
        }


@dataclass
class ProjectProfile:
    """Synthesized repository profile defining observed technical and workload purpose.

    Implements TRD.md §2.1.1 and satisfies the AGENTS.md §2 input contract.
    """
    primary_type: str
    secondary_types: list[str] = field(default_factory=list)
    confidence: float = 0.0
    languages: list[LanguageEvidence] = field(default_factory=list)
    frameworks: list[FrameworkEvidence] = field(default_factory=list)
    supporting_evidence: list[str] = field(default_factory=list)
    conflicting_evidence: list[str] = field(default_factory=list)
    source: str = "automatic_heuristic"  # "user_override" or "automatic_heuristic"
    is_user_overridden: bool = False
    applicable_agents: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    manifest_files_analyzed: list[str] = field(default_factory=list)

    @property
    def is_frontend(self) -> bool:
        return self.primary_type in (WorkloadCategory.FRONTEND.value, WorkloadCategory.FULLSTACK.value) or (
            WorkloadCategory.FRONTEND.value in self.secondary_types
        )

    @property
    def is_backend(self) -> bool:
        return self.primary_type in (WorkloadCategory.BACKEND.value, WorkloadCategory.FULLSTACK.value) or (
            WorkloadCategory.BACKEND.value in self.secondary_types
        )

    @property
    def is_fullstack(self) -> bool:
        return self.primary_type == WorkloadCategory.FULLSTACK.value or (
            self.is_frontend and self.is_backend
        )

    @property
    def is_cli(self) -> bool:
        return self.primary_type == WorkloadCategory.CLI_TOOL.value

    @property
    def is_unknown(self) -> bool:
        return self.primary_type in (WorkloadCategory.UNKNOWN.value, WorkloadCategory.AMBIGUOUS.value)

    def to_dict(self) -> dict[str, Any]:
        """Conforms to AGENTS.md §2 project_profile contract."""
        all_types = [self.primary_type]
        for s in self.secondary_types:
            if s not in all_types:
                all_types.append(s)

        rule_packs = ["core.system-design"]
        for t in all_types:
            if t not in (WorkloadCategory.UNKNOWN.value, WorkloadCategory.AMBIGUOUS.value):
                rule_packs.append(f"domain.{t}")

        return {
            "languages": [{"name": lang.name, "confidence": lang.confidence} for lang in self.languages],
            "frameworks": [{"name": f.name, "confidence": f.confidence} for f in self.frameworks],
            "project_types": all_types,
            "primary": self.primary_type,
            "secondary": list(self.secondary_types),
            "confidence": round(self.confidence, 2),
            "source": self.source,
            "is_user_overridden": self.is_user_overridden,
            "supporting_evidence": list(self.supporting_evidence),
            "conflicting_evidence": list(self.conflicting_evidence),
            "applicable_rule_packs": rule_packs,
            "applicable_agents": list(self.applicable_agents),
            "manifest_files_analyzed": list(self.manifest_files_analyzed),
            "scores": {k: round(v, 2) for k, v in self.scores.items()},
        }

    def to_classification_dict(self) -> dict[str, Any]:
        """Conforms to AGENTS.md §2 classification contract."""
        return {
            "primary": [self.primary_type],
            "secondary": list(self.secondary_types),
            "languages_detected": [lang.name for lang in self.languages],
            "frameworks_detected": [f.name for f in self.frameworks],
            "confidence": round(self.confidence, 2),
            "source": self.source,
            "is_user_overridden": self.is_user_overridden,
        }
