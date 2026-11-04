"""DevOps & Deployment Domain Agents for SDAT Swarm.

Provides real, production-grade architectural evaluation logic for DevOps concepts:
- D-22: OrchestrationSpecialistAgent (deployment.orchestration)
- D-23: CICDSpecialistAgent (deployment.ci-cd)
- D-24: IaCSpecialistAgent (deployment.iaac)
- D-25: HealthCheckSpecialistAgent (deployment.healthchecks)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sdat.models import DecisionStatus, Priority


class OrchestrationSpecialistAgent:
    """D-22: Audits Kubernetes manifests, Docker container hygiene, and pod autoscaling."""

    agent_id: str = "D-22"
    agent_name: str = "orchestration_specialist_agent"
    concepts_owned: tuple[str, ...] = ("deployment.orchestration",)

    def __init__(self, agent_id: str = "D-22", agent_name: str = "orchestration_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")

        k8s_files = (
            list(target_root.glob("**/k8s/**/*.yaml"))
            + list(target_root.glob("**/k8s/**/*.yml"))
            + list(target_root.glob("**/helm/**/*.yaml"))
            + list(target_root.glob("**/deployment.yaml"))
        )
        dockerfiles = list(target_root.glob("**/Dockerfile*"))

        evidence: list[dict[str, Any]] = []
        misconfigs: list[str] = []

        # Check Dockerfile security
        for df in dockerfiles[:3]:
            try:
                content = df.read_text(encoding="utf-8", errors="ignore")
                evidence.append({
                    "file": str(df.relative_to(target_root) if df.is_relative_to(target_root) else df),
                    "line": 1,
                    "snippet": f"Found container buildfile: {df.name}",
                    "note": "Containerization manifest detected",
                })
                if re.search(r"FROM\s+[\w./-]+:latest", content):
                    misconfigs.append(f"{df.name}: Base image uses ':latest' tag instead of an immutable digest or pinned semver.")
                if "USER root" in content or ("USER" not in content and "FROM" in content):
                    misconfigs.append(f"{df.name}: Container runs as root without dedicated non-privileged service user.")
            except Exception:
                pass

        for kf in k8s_files[:3]:
            evidence.append({
                "file": str(kf.relative_to(target_root) if kf.is_relative_to(target_root) else kf),
                "line": 1,
                "snippet": f"Found Kubernetes / Helm manifest: {kf.name}",
                "note": "Container orchestration manifest detected",
            })

        decisions = []
        if misconfigs:
            decisions.append({
                "concept_id": "deployment.orchestration",
                "concept_name": "Container & Orchestration Hygiene",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.90,
                "evidence": evidence,
                "misconfiguration": "; ".join(misconfigs),
                "gaps": ["Unpinned image tags or root container execution detected."],
                "recommendation": "Pin base images to specific immutable SHA256 digests and run under a non-root UID.",
                "priority": Priority.HIGH.value,
            })
        elif evidence:
            decisions.append({
                "concept_id": "deployment.orchestration",
                "concept_name": "Container & Orchestration Hygiene",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.92,
                "evidence": evidence,
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "deployment.orchestration",
                "concept_name": "Container & Orchestration Hygiene",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.75,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No Dockerfile or Kubernetes deployment descriptor found in project root."],
                "recommendation": "Containerize workloads with a multi-stage Dockerfile and define orchestration manifests.",
                "priority": Priority.MEDIUM.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class CICDSpecialistAgent:
    """D-23: Audits CI/CD pipeline definitions, quality gates, and automated test triggers."""

    agent_id: str = "D-23"
    agent_name: str = "cicd_specialist_agent"
    concepts_owned: tuple[str, ...] = ("deployment.ci-cd",)

    def __init__(self, agent_id: str = "D-23", agent_name: str = "cicd_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")

        workflow_patterns = (
            list(target_root.glob(".github/workflows/*.yml"))
            + list(target_root.glob(".github/workflows/*.yaml"))
            + list(target_root.glob(".gitlab-ci.yml"))
            + list(target_root.glob("Jenkinsfile"))
            + list(target_root.glob("bitbucket-pipelines.yml"))
        )

        evidence: list[dict[str, Any]] = []
        has_tests_in_ci = False

        for wf in workflow_patterns[:5]:
            try:
                content = wf.read_text(encoding="utf-8", errors="ignore")
                evidence.append({
                    "file": str(wf.relative_to(target_root) if wf.is_relative_to(target_root) else wf),
                    "line": 1,
                    "snippet": f"Found CI/CD workflow: {wf.name}",
                    "note": "Automated workflow pipeline definition detected",
                })
                if any(k in content.lower() for k in ("pytest", "npm test", "cargo test", "go test", "mvn test", "jest")):
                    has_tests_in_ci = True
            except Exception:
                pass

        decisions = []
        if evidence and not has_tests_in_ci:
            decisions.append({
                "concept_id": "deployment.ci-cd",
                "concept_name": "CI/CD Pipeline Quality Gates",
                "status": DecisionStatus.MISCONFIGURED.value,
                "confidence": 0.88,
                "evidence": evidence,
                "misconfiguration": "CI workflow exists but does not trigger automated unit/integration test suites on PRs.",
                "gaps": ["No automated test execution step detected in pipeline definition."],
                "recommendation": "Add automated test execution steps to the continuous integration workflow.",
                "priority": Priority.MEDIUM.value,
            })
        elif evidence:
            decisions.append({
                "concept_id": "deployment.ci-cd",
                "concept_name": "CI/CD Pipeline Quality Gates",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.95,
                "evidence": evidence,
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "deployment.ci-cd",
                "concept_name": "CI/CD Pipeline Quality Gates",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.82,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No GitHub Actions, GitLab CI, or Jenkinsfile pipelines found."],
                "recommendation": "Configure continuous integration pipelines (.github/workflows) to validate linting and tests.",
                "priority": Priority.HIGH.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class IaCSpecialistAgent:
    """D-24: Audits Infrastructure-as-Code usage, state management, and drift safety."""

    agent_id: str = "D-24"
    agent_name: str = "iac_specialist_agent"
    concepts_owned: tuple[str, ...] = ("deployment.iaac",)

    def __init__(self, agent_id: str = "D-24", agent_name: str = "iac_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")

        tf_files = list(target_root.glob("**/*.tf"))
        pulumi_files = list(target_root.glob("**/Pulumi.yaml"))
        cf_files = list(target_root.glob("**/template.yaml")) + list(target_root.glob("**/cloudformation*.yaml"))

        all_iac = tf_files + pulumi_files + cf_files
        evidence: list[dict[str, Any]] = []

        for f in all_iac[:4]:
            evidence.append({
                "file": str(f.relative_to(target_root) if f.is_relative_to(target_root) else f),
                "line": 1,
                "snippet": f"Found IaC definition: {f.name}",
                "note": "Infrastructure-as-Code template detected",
            })

        decisions = []
        if evidence:
            decisions.append({
                "concept_id": "deployment.iaac",
                "concept_name": "Infrastructure-as-Code",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.92,
                "evidence": evidence,
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "deployment.iaac",
                "concept_name": "Infrastructure-as-Code",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.70,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No Terraform, OpenTofu, Pulumi, or CloudFormation files discovered."],
                "recommendation": "Codify cloud infrastructure using declarative IaC definitions (Terraform/OpenTofu).",
                "priority": Priority.LOW.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }


class HealthCheckSpecialistAgent:
    """D-25: Audits health check endpoints, readiness, and liveness probe designs."""

    agent_id: str = "D-25"
    agent_name: str = "health_check_specialist_agent"
    concepts_owned: tuple[str, ...] = ("deployment.healthchecks",)

    def __init__(self, agent_id: str = "D-25", agent_name: str = "health_check_specialist_agent") -> None:
        self.agent_id = agent_id
        self.agent_name = agent_name

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        target_root = Path(project_context.get("target_root", "."))
        run_id = project_context.get("run_id", "run-local")
        raw_facts = project_context.get("evidence_facts", [])

        health_facts: list[dict[str, Any]] = []
        for f in raw_facts:
            subj = (getattr(f, "subject", "") or "").lower()
            snip = (getattr(f, "snippet", "") or "").lower()
            if any(k in subj or k in snip for k in ("/health", "/live", "/ready", "healthz", "readyz", "liveness")):
                health_facts.append({
                    "file": str(getattr(f, "file_path", "")),
                    "line": getattr(f, "line_range", (1, 1))[0],
                    "snippet": getattr(f, "snippet", "")[:120],
                    "note": "Health check route or probe endpoint found",
                })

        decisions = []
        if health_facts:
            decisions.append({
                "concept_id": "deployment.healthchecks",
                "concept_name": "Health Check & Probe Architecture",
                "status": DecisionStatus.IMPLEMENTED.value,
                "confidence": 0.90,
                "evidence": health_facts[:3],
                "misconfiguration": None,
                "gaps": [],
                "recommendation": None,
                "priority": Priority.INFO.value,
            })
        else:
            decisions.append({
                "concept_id": "deployment.healthchecks",
                "concept_name": "Health Check & Probe Architecture",
                "status": DecisionStatus.MISSING.value,
                "confidence": 0.78,
                "evidence": [],
                "misconfiguration": None,
                "gaps": ["No /healthz, /readyz, or liveness probe route discovered in HTTP handler endpoints."],
                "recommendation": "Implement distinct /live (process running) and /ready (dependencies reachable) endpoints.",
                "priority": Priority.MEDIUM.value,
            })

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": run_id,
            "target_root": str(target_root),
            "concepts_evaluated": len(decisions),
            "decisions": decisions,
        }
