"""Rule engine — converts scan signals into audited decisions.

The rule engine:
1. Loads all signal rules from config/rules/signals/*.yaml
2. Groups signals by concept_id
3. Applies each rule to produce a Decision.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

<<<<<<< HEAD
from sdat.concepts import CONCEPTS_BY_ID, get_concept_aliases, resolve_concept_id
from sdat.models import (
    Decision,
    DecisionStatus,
    Evidence,
    EvidenceSourceType,
    FileSignals,
    Signal,
    SignalKind,
)
from sdat.rules.signals import load_rules


def get_default_rules_dir() -> Path:
    """Return the canonical path to signal rules, resolving via package resources."""
    from sdat.resources import get_rules_dir

    return get_rules_dir()


def build_decisions(
    file_signals: List[FileSignals],
    project_type: str = "backend",
    rules_dir: Path | str | None = None,
) -> List[Decision]:
=======
from sdat.concepts import CONCEPTS_BY_ID
from sdat.models import Decision, DecisionStatus, Evidence, FileSignals, Signal, SignalKind
from sdat.rules.signals import load_rules


def build_decisions(file_signals: List[FileSignals], project_type: str = "backend") -> List[Decision]:
>>>>>>> origin/main
    """Run the rule engine over collected signals.

    Args:
        file_signals: All signals collected by the scanner phase.
        project_type: Project category (backend, frontend, ml, etc.) — future: filter concepts.
<<<<<<< HEAD
        rules_dir: Optional custom rules directory. If None, resolves to package config.
=======
>>>>>>> origin/main

    Returns:
        List of Decision objects, one per evaluated concept.
    """
<<<<<<< HEAD
    # Load signal rules from canonical package directory
    rules_path = Path(rules_dir) if rules_dir else get_default_rules_dir()
    rules = load_rules(rules_path)

    # Index signals by concept_id (both emitted ID and resolved canonical ID)
=======
    # Load signal rules
    rules = load_rules(Path("config/rules/signals"))

    # Index signals by concept_id, kind
>>>>>>> origin/main
    presence_by_concept: dict[str, List[Signal]] = {}
    absence_by_concept: dict[str, List[Signal]] = {}
    weakness_by_concept: dict[str, List[Signal]] = {}

    for fs in file_signals:
        for sig in fs.signals:
<<<<<<< HEAD
            canon_id = resolve_concept_id(sig.concept_id)
            target_ids = {sig.concept_id, canon_id}
            for tid in target_ids:
                if sig.kind == SignalKind.PRESENCE:
                    presence_by_concept.setdefault(tid, []).append(sig)
                elif sig.kind == SignalKind.ABSENCE:
                    absence_by_concept.setdefault(tid, []).append(sig)
                elif sig.kind == SignalKind.WEAKNESS:
                    weakness_by_concept.setdefault(tid, []).append(sig)
                elif sig.kind == SignalKind.CONFIG:
                    # Treat config signals as presence for now
                    presence_by_concept.setdefault(tid, []).append(sig)
=======
            if sig.kind == SignalKind.PRESENCE:
                presence_by_concept.setdefault(sig.concept_id, []).append(sig)
            elif sig.kind == SignalKind.ABSENCE:
                absence_by_concept.setdefault(sig.concept_id, []).append(sig)
            elif sig.kind == SignalKind.WEAKNESS:
                weakness_by_concept.setdefault(sig.concept_id, []).append(sig)
            elif sig.kind == SignalKind.CONFIG:
                # Treat config signals as presence for now
                presence_by_concept.setdefault(sig.concept_id, []).append(sig)
>>>>>>> origin/main

    decisions: List[Decision] = []

    for rule in rules:
<<<<<<< HEAD
        canon_id = resolve_concept_id(rule.concept_id)
        concept = CONCEPTS_BY_ID.get(rule.concept_id) or CONCEPTS_BY_ID.get(canon_id)
        if not concept:
            continue

        # Look up signals matching rule.concept_id, canonical ID, or any known aliases
        matching_ids = (
            {rule.concept_id, canon_id}
            | get_concept_aliases(canon_id)
            | get_concept_aliases(rule.concept_id)
        )

        presence_sigs: List[Signal] = []
        absence_sigs: List[Signal] = []
        weakness_sigs: List[Signal] = []

        seen_presence: set = set()
        seen_absence: set = set()
        seen_weakness: set = set()

        for mid in matching_ids:
            for s in presence_by_concept.get(mid, []):
                key = (str(s.file_path), tuple(s.line_range) if s.line_range else (), s.evidence)
                if key not in seen_presence:
                    seen_presence.add(key)
                    presence_sigs.append(s)
            for s in absence_by_concept.get(mid, []):
                key = (str(s.file_path), tuple(s.line_range) if s.line_range else (), s.evidence)
                if key not in seen_absence:
                    seen_absence.add(key)
                    absence_sigs.append(s)
            for s in weakness_by_concept.get(mid, []):
                key = (str(s.file_path), tuple(s.line_range) if s.line_range else (), s.evidence)
                if key not in seen_weakness:
                    seen_weakness.add(key)
                    weakness_sigs.append(s)
=======
        concept = CONCEPTS_BY_ID.get(rule.concept_id)
        if not concept:
            continue

        presence_sigs = presence_by_concept.get(rule.concept_id, [])
        absence_sigs = absence_by_concept.get(rule.concept_id, [])
        weakness_sigs = weakness_by_concept.get(rule.concept_id, [])
>>>>>>> origin/main

        has_presence = bool(presence_sigs)
        has_absence = bool(absence_sigs)
        has_weakness = bool(weakness_sigs)

<<<<<<< HEAD
        # ─────────────────────────────────────────────────────────────────────
        # Evidence Source Separation (Static Code vs Runtime Telemetry)
        # ─────────────────────────────────────────────────────────────────────
        from sdat.concepts import get_required_evidence_sources
        required_sources = get_required_evidence_sources(concept.id)
        needs_runtime = EvidenceSourceType.RUNTIME_TELEMETRY in required_sources

        observed_sources: set[EvidenceSourceType] = set()
        for s in presence_sigs + weakness_sigs:
            ek = getattr(s, "metadata", {}).get("evidence_kind", "")
            if ek in ("runtime_telemetry", "metric_observation", "load_test_result"):
                observed_sources.add(EvidenceSourceType.RUNTIME_TELEMETRY)
            elif ek in ("config_key", "env_var"):
                observed_sources.add(EvidenceSourceType.CONFIGURATION)
            elif ek in ("framework_marker", "architecture_pattern", "dependency"):
                observed_sources.add(EvidenceSourceType.DECLARED_ARCHITECTURE)
            else:
                observed_sources.add(EvidenceSourceType.STATIC_CODE)

        has_runtime_telemetry = EvidenceSourceType.RUNTIME_TELEMETRY in observed_sources

        # Status priority: MISCONFIGURED > REQUIRES_EXTERNAL_EVIDENCE > MISSING > IMPLEMENTED > UNKNOWN
        rec = rule.recommendation
=======
        # Status priority: MISCONFIGURED > MISSING > IMPLEMENTED > UNKNOWN
>>>>>>> origin/main
        if has_weakness and has_presence:
            status = DecisionStatus.MISCONFIGURED
            confidence = 0.8
            misconfig_str = "; ".join(s.evidence for s in weakness_sigs[:3])
        elif has_weakness and not has_presence:
            status = DecisionStatus.MISCONFIGURED
            confidence = 0.7
            misconfig_str = "; ".join(s.evidence for s in weakness_sigs[:3])
<<<<<<< HEAD
        elif needs_runtime and not has_runtime_telemetry and has_presence:
            # Concept requires live runtime telemetry (P99 latency, connection pool saturation, partition balance).
            # Static code existence alone cannot confirm live operational compliance -> Never emit false PASS (IMPLEMENTED)!
            status = DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE
            confidence = 0.60
            concept_reasons = {
                "latency": "P99 latency budget and SLA compliance cannot be verified via static code scan alone; external APM telemetry metrics (P95/P99) are required.",
                "pool": "Connection pool saturation limits and exhaustion behavior under peak concurrent load cannot be verified via static code scan alone; runtime pool metrics or load-testing telemetry are required.",
                "hashing": "Hot-partition avoidance and hash ring key distribution balance under live traffic cannot be verified via static code scan alone; runtime partition entropy telemetry is required.",
                "partition": "Hot-partition avoidance and hash ring key distribution balance under live traffic cannot be verified via static code scan alone; runtime partition entropy telemetry is required.",
                "scaling": "Database partition balance and replica read/write distribution under real traffic cannot be verified via static code scan alone; runtime query distribution telemetry is required.",
                "backpressure": "Backpressure shedding and queue saturation behavior under peak burst traffic cannot be verified via static code scan alone; live queue lag and throughput telemetry are required.",
            }
            reason = "External runtime telemetry is required to verify operational compliance; static code inspection alone cannot confirm live behavior under load."
            for k, r in concept_reasons.items():
                if k in concept.id.lower() or k in canon_id.lower():
                    reason = r
                    break
            misconfig_str = ""
            gaps = [reason]
            rec = "Provide external runtime APM telemetry (P95/P99 latency profiles, connection pool saturation telemetry, or partition load distribution) to confirm live behavior under load."
        elif has_presence and has_absence:
            # Mixed: presence dominates in some files, absence in others
=======
        elif has_presence and has_absence:
            # Mixed: presence dominates in some files, absence in others
            # If we have presence, treat as IMPLEMENTED
>>>>>>> origin/main
            status = DecisionStatus.IMPLEMENTED
            confidence = 0.75
            misconfig_str = ""
        elif has_presence:
            status = DecisionStatus.IMPLEMENTED
            confidence = 0.85
            misconfig_str = ""
        elif has_absence:
            status = DecisionStatus.MISSING
            confidence = 0.9
            misconfig_str = ""
        else:
            status = DecisionStatus.UNKNOWN
            confidence = 0.0
            misconfig_str = ""

        # Build evidence list
        evidence_list: List[Evidence] = []
        for sig in presence_sigs[:5]:
            line = sig.line_range[0] if sig.line_range else 1
            evidence_list.append(Evidence(
                file=str(sig.file_path),
                line=line,
                snippet=sig.evidence[:200],
            ))
        for sig in weakness_sigs[:3]:
            line = sig.line_range[0] if sig.line_range else 1
            evidence_list.append(Evidence(
                file=str(sig.file_path),
                line=line,
                snippet=sig.evidence[:200],
                note="misconfiguration",
            ))
<<<<<<< HEAD
        for sig in absence_sigs[:3]:
            line = sig.line_range[0] if sig.line_range else 1
            evidence_list.append(Evidence(
                file=str(sig.file_path),
                line=line,
                snippet=sig.evidence[:200],
                note="verified absence",
            ))

        # Build gaps list (what's missing)
        if status in (DecisionStatus.MISSING, DecisionStatus.UNKNOWN):
            gaps = rule.requires_any + rule.requires_all
        elif status == DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE:
            # gaps already populated with specific telemetry reason
            pass
        else:
            gaps = []
=======

        # Build gaps list (what's missing)
        gaps = []
        if status in (DecisionStatus.MISSING, DecisionStatus.UNKNOWN):
            gaps = rule.requires_any + rule.requires_all
>>>>>>> origin/main

        decision = Decision(
            concept_id=concept.id,
            concept_name=concept.name,
            status=status,
            confidence=confidence,
            priority=concept.priority,
            evidence=evidence_list,
            misconfiguration=misconfig_str if misconfig_str else None,
            gaps=gaps,
<<<<<<< HEAD
            recommendation=rec,
            required_evidence_sources=required_sources,
            observed_evidence_sources=tuple(sorted(observed_sources, key=lambda x: x.value)),
=======
            recommendation=rule.recommendation,
>>>>>>> origin/main
        )
        decisions.append(decision)

    return decisions
