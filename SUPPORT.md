# Support Guidelines for SDAT / NIRĪKṢĀ

Thank you for using **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

We want your experience evaluating distributed systems architectures to be smooth and reliable. Depending on your question or issue, please use the appropriate channel below.

---

## 1. Documentation & Self-Service

Before opening an issue, check the official documentation:

- **[Installation Guide](docs/installation.md):** Troubleshooting pip, venv, and submodule setups.
- **[CLI Reference](docs/cli-reference.md):** Verified syntax and CLI arguments for `sdat` and `niriksha`.
- **[Configuration Reference](docs/configuration.md):** Configuring `sdat.config.yaml`, exclusions, and rules.
- **[Troubleshooting & FAQ](docs/troubleshooting.md):** Solutions to common issues.

---

## 2. Reporting Bugs & Inaccuracies

If you encounter unexpected behavior, incorrect concept evaluation, or false-positive/negative evidence:

1. **Search Existing Issues:** Check the [GitHub Issues](https://github.com/Subhadip-Paul2006/sdat-niriksha/issues) tracker to see if the bug has already been reported.
2. **Submit a Bug Report:** Open a new issue with:
   - SDAT version (`sdat --version`).
   - Python version and OS platform.
   - Exact CLI invocation command.
   - Minimal reproducible code snippet or repository structure.
   - Relevant excerpts from generated reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, or `telemetry.json`).

---

## 3. Requesting Features & Concept Expansions

To propose new distributed systems concepts, language scanner enhancements, or new signal rules:

- Open a feature request via [GitHub Issues](https://github.com/Subhadip-Paul2006/sdat-niriksha/issues).
- Describe the architectural pattern, its importance, and the concrete structural evidence (AST call sites, configuration keys, or library usage) required to verify it deterministically.

---

## 4. Security Vulnerabilities

Please do **NOT** report security vulnerabilities via public GitHub issues. Follow the responsible disclosure process detailed in our [Security Policy](SECURITY.md).

---

## 5. Community Discussions & General Questions

For general usage questions, integration patterns, or architectural discussion:
- Start a discussion on [GitHub Discussions](https://github.com/Subhadip-Paul2006/sdat-niriksha/discussions).
