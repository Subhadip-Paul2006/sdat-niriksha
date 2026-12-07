"""Cross-file module and symbol resolution engine for SDAT Project Intelligence."""

from __future__ import annotations

from .call_resolver import CallResolutionStatus, CallResolver, ResolvedCall
from .go_mod import (
    GoModInfo,
    GoModReplace,
    GoModRequire,
    parse_go_mod,
    parse_go_mod_content,
)
from .module_resolver import ModuleResolver, ResolvedImport

__all__ = [
    "CallResolutionStatus",
    "CallResolver",
    "GoModInfo",
    "GoModReplace",
    "GoModRequire",
    "ModuleResolver",
    "ResolvedCall",
    "ResolvedImport",
    "parse_go_mod",
    "parse_go_mod_content",
]
