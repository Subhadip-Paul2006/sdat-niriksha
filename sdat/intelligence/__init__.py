"""SDAT Project Intelligence Engine — Phase 1.

Provides deep multi-language semantic parsing, symbol indexing,
cross-file references, dependency graphs, and agent-accessible project context.
"""

from __future__ import annotations

from .graph.call_graph import (
    CallGraph,
    CallGraphEdge,
    CallNode,
)
from .graph.dependency_graph import (
    DependencyGraph,
    DependencyGraphEdge,
    DependencyNode,
)
from .graph.index import (
    ProjectKnowledgeGraph,
)
from .models import (
    CallEdge,
    DependencyEdge,
    ExecutionFlowPath,
    ParameterDefinition,
    ScopeType,
    SymbolDefinition,
    SymbolKind,
)
from .parser.base import ExtractionError, ParsedFileResult, SymbolExtractor
from .parser.go_extractor import GoSymbolExtractor
from .parser.python_extractor import PythonSymbolExtractor
from .resolution.call_resolver import (
    CallResolutionStatus,
    CallResolver,
    ResolvedCall,
)
from .resolution.module_resolver import (
    ModuleResolver,
    ResolvedImport,
)
from .semantic.architecture_correlator import (
    ArchitectureCorrelator,
    CorrelatedArchitectureFinding,
)
from .semantic.config_analyzer import (
    ConfigAnalysisResult,
    ConfigAnalyzer,
    ConfigFormat,
    InfrastructureService,
)
from .semantic.markdown_analyzer import (
    ArchitecturalClaim,
    ArchitecturalClaimCategory,
    ClaimVerificationStatus,
    MarkdownAnalyzer,
    redact_secrets,
)

__all__ = [
    "ArchitecturalClaim",
    "ArchitecturalClaimCategory",
    "ArchitectureCorrelator",
    "CallEdge",
    "CallGraph",
    "CallGraphEdge",
    "CallNode",
    "CallResolutionStatus",
    "CallResolver",
    "ClaimVerificationStatus",
    "ConfigAnalysisResult",
    "ConfigAnalyzer",
    "ConfigFormat",
    "CorrelatedArchitectureFinding",
    "DependencyEdge",
    "DependencyGraph",
    "DependencyGraphEdge",
    "DependencyNode",
    "ExecutionFlowPath",
    "ExtractionError",
    "GoSymbolExtractor",
    "InfrastructureService",
    "MarkdownAnalyzer",
    "ModuleResolver",
    "ParameterDefinition",
    "ParsedFileResult",
    "ProjectKnowledgeGraph",
    "PythonSymbolExtractor",
    "ResolvedCall",
    "ResolvedImport",
    "ScopeType",
    "SymbolDefinition",
    "SymbolExtractor",
    "SymbolKind",
    "redact_secrets",
]
