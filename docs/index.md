# SDAT / NIRĪKṢĀ Documentation Index

Welcome to the documentation suite for **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

SDAT is an open-source, deterministic, language-agnostic architecture auditor that evaluates software codebases for distributed systems best practices, resilience patterns, and scalability bottlenecks.

Repository: **[https://github.com/Subhadip-Paul2006/sdat-niriksha](https://github.com/Subhadip-Paul2006/sdat-niriksha)**

---

## Documentation Roadmap

### 🚀 Getting Started
- **[Getting Started Guide](getting-started.md):** 3-step walkthrough from install to first audit report.
- **[Installation Guide](installation.md):** PyPI (`pip install sdat-niriksha`), developer clone, and git submodule.
- **[Quick-Start Tutorial](quickstart.md):** Minimal reproducible audit workflow.
- **[Frequently Asked Questions](faq.md):** High-level concepts, zero false-pass, and common inquiries.

### 🖥️ User Guide & CLI
- **[CLI Reference](cli-reference.md):** Verified syntax and CLI arguments for `sdat` and `niriksha`.
- **[Configuration Reference](configuration.md):** Configuration schemas for `sdat.config.yaml` and environment variables.
- **[Reports Reference](reports.md):** Complete guide to generated artifacts (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`, `index.html`, `telemetry.json`).
- **[Concept Coverage & Taxonomy](concept-coverage.md):** The 124 canonical system-design concepts and detection taxonomy.
- **[AI Providers Guide](ai-providers.md):** Setup instructions for local Ollama, OpenRouter, Google Gemini, and Anthropic.
- **[Examples & Walkthroughs](../examples/README.md):** Multi-language walkthroughs across FastAPI, TypeScript, Go, and CI/CD pipelines.

### 🏛️ Architecture & Deep Internals
- **[Architecture & Internals](architecture.md):** Two-tier multi-agent swarm, AST scanners, and Common Evidence Model (CEM).
- **[System Overview](architecture/system-overview.md):** Component boundaries, subsystems, and discovery registry.
- **[Evidence Model](architecture/evidence-model.md):** `EvidenceFact`, extraction confidence, and behavioral evidence separation.
- **[Swarm Execution](architecture/swarm-execution.md):** Resilient orchestrator, timeouts, retries, and deterministic decision merger.
- **[AI Provider Gateway](architecture/ai-provider-gateway.md):** Fail-open architecture, token budgeting, and secret redaction.
- **[Visual Diagrams](diagrams/README.md):** Editable Mermaid architectural diagrams.

### 🔒 Security & Privacy
- **[Security & Privacy Guide](security-and-privacy.md):** Read-only target safety, root safety guard, and secret hygiene.
- **[Threat Model & Security Policy](../SECURITY.md):** Responsible disclosure, trust boundaries, and threat mitigation.

### 🛠️ Development & Community
- **[Contributor Guidelines](../CONTRIBUTING.md):** Development setup, testing, linting, and PR expectations.
- **[Code of Conduct](../CODE_OF_CONDUCT.md):** Contributor covenant standards.
- **[Developer Guide](development.md):** Authoring new scanners, rules, agents, and KnowledgePacks.
- **[Testing & Validation](operations/testing-and-validation.md):** Running test suites and validating fixtures.
- **[Release Engineering Guide](release.md):** PyPI Trusted Publishing (OIDC) and release checklists.
- **[Release Checklist](release-checklist.md):** Pre-flight release verification gates.
- **[Changelog](../CHANGELOG.md):** Version history and milestone logs.
- **[Support Guidelines](../SUPPORT.md):** Help channels and bug report procedures.
