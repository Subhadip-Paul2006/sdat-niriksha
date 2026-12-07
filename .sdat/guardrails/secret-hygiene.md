# Secret Hygiene & Credential Protection Guardrail

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish absolute safeguards against hardcoded credentials, secret leakage in artifacts, and unauthorized access to sensitive files. |
| **Single Responsibility** | Enforce zero-secret commits, environment variable credential resolution, scanner exclusion of secret files, and automatic token redaction. |
| **Intended Consumers** | Core developers, AI agents writing code or docs, security reviewers, and CI/CD audit pipelines. |
| **Scope** | Source code, test fixtures, configuration files, reports, logs, caches, and telemetry. |
| **Source References** | `AI_INSTRUCTIONS.md` (Rules 15, 23), `SECURITY.md` (Boundary T-4), `sdat/cache/`, `sdat/ai/config.py`. |
| **Related Documents** | [`.sdat/guardrails/safety-boundaries.md`](safety-boundaries.md), [`.sdat/instructions/configuration-spec.md`](../instructions/configuration-spec.md), [`.sdat/guardrails/ai-optionality.md`](ai-optionality.md). |

---

## 1. Zero Hardcoded Credentials Invariant (Boundary T-4)

SDAT enforces an absolute zero-tolerance policy regarding secrets and credentials:

1. **No Hardcoded Secrets Anywhere:**  
   API keys, access tokens, bearer tokens, private encryption keys, database passwords, and cryptographic secrets MUST NEVER appear as plaintext strings in source code, documentation, configuration files, test fixtures, git commit messages, or PR descriptions.
2. **Environment Variable Resolution Only:**  
   All credentials must resolve exclusively at runtime from environment variables (`os.environ`). Neither `sdat.config.yaml` nor any configuration file committed to git may store raw API keys.
3. **Mock Credentials in Tests:**  
   Test suites must use deterministic, clearly fake dummy strings (e.g. `"test-api-key-do-not-use"`, `"fake-openai-key-abc123"`) with isolated mocked network adapters. Real API keys must never be committed to test files.

---

## 2. Protected Environment Variables

The table below lists canonical environment variables recognized by SDAT's credential loader:

| Environment Variable | Provider / Subsystem | Purpose & Handling |
| :--- | :--- | :--- |
| `SDAT_AI_API_KEY` | Unified AI Gateway | Master key fallback across cloud AI providers. |
| `OPENAI_API_KEY` | OpenAI Adapter | Authentication token for OpenAI models. |
| `ANTHROPIC_API_KEY` | Anthropic Adapter | Authentication token for Claude models. |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | Google GenAI Adapter | Authentication token for Gemini models. |
| `OPENROUTER_API_KEY` | OpenRouter Gateway | Authentication token for OpenRouter multi-model router. |
| `GROQ_API_KEY` | Groq Adapter | Authentication token for Groq accelerated inference. |
| `MISTRAL_API_KEY` | Mistral Adapter | Authentication token for Mistral AI models. |
| `COHERE_API_KEY` | Cohere Adapter | Authentication token for Cohere models. |

---

## 3. Secret Scanning Exclusion Invariant

When scanning target repositories or indexing files, SDAT's scanners and file enumerators MUST automatically exclude known secret files:

### Excluded Filenames & Patterns
- Environment and credential files: `.env`, `.env.*`, `.secrets`, `.credentials`
- Cryptographic keys: `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa`, `id_ed25519`
- Cloud provider credentials: `credentials.json`, `service-account*.json`, `*.publishsettings`
- Keystores and certificates: `*.keystore`, `*.jks`, `*.cer`, `*.crt`
- Git credential helpers: `.git-credentials`, `.netrc`

Any scanner attempting to read the raw contents of these files for AST analysis must skip them with a security warning to prevent accidental ingestion into memory or reports.

---

## 4. Automatic Redaction in Logs, Caches & Telemetry

To ensure sensitive information is never leaked into audit reports or terminal output:

1. **Log Redaction:** All logging subsystems and error handlers must pass output through a redaction filter matching common key patterns (e.g., `sk-[a-zA-Z0-9]{20,}`, `AIzaSy[a-zA-Z0-9_-]{33}`, `ghp_[a-zA-Z0-9]{36}`). Matches must be replaced with `[REDACTED]`.
2. **Cache Sanitization (`sdat/cache/`):** Cached prompt completions and audit results stored on disk must never serialize active API keys, authorization headers, or sensitive user tokens.
3. **Telemetry & Error Tracebacks:** In the event of an unhandled exception or API failure, tracebacks printed to the console or written to disk must strip Authorization headers and query parameter tokens.

---

## 5. Violation Handling & Immediate Stop

If an autonomous agent or developer detects a real secret committed to the repository:
- **STOP immediately.** Do not commit or push the branch.
- Rotate the compromised secret immediately with the upstream provider.
- Scrub the git history or remove the untracked file before continuing work.
