# System Design Audit — Misconfigurations

<<<<<<< HEAD
**Generated:** 2026-10-03T10:11:37+00:00
**Target:** D:\SDAT\tests\fixtures\fastapi_project
=======
**Generated:** 2026-10-02T04:50:40+00:00
**Target:** D:\system-design-tool
>>>>>>> origin/main
**SDAT version:** 0.1.0

> This report lists system-design concepts that **exist but are fragile, incorrect, or misconfigured**.
> These are the findings most likely to cause crashes or security vulnerabilities.

---

<<<<<<< HEAD
_No misconfigurations detected._
=======
## Foundation

### Authentication
- **Status:** misconfigured
- **Priority:** critical
- **Confidence:** 0.80/1.0
- **Misconfiguration:** [WEAKNESS] password = '[REDACTED_SECRET]'
- **Evidence:**
  - `D:\system-design-tool\sdat\concepts\__init__.py:122`
    ```text
    jwt
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:53`
    ```text
    jwt
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:54`
    ```text
    create_access_token
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:85`
    ```text
    jwt
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:86`
    ```text
    oauth
    ```
  - `D:\system-design-tool\tests\cache\test_cache.py:69`
    ```text
    [WEAKNESS] password = '[REDACTED_SECRET]'
    ```
- **Fix:** Implement authentication using JWT, OAuth, sessions, or a dedicated auth library.

### Centralised Error Handling
- **Status:** misconfigured
- **Priority:** high
- **Confidence:** 0.80/1.0
- **Misconfiguration:** [WEAKNESS] except:
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    middleware
    ```
  - `D:\system-design-tool\sdat\cache\store.py:43`
    ```text
    try:
    ```
  - `D:\system-design-tool\sdat\cli.py:39`
    ```text
    try:
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:100`
    ```text
    middleware
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:65`
    ```text
    middleware
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:353`
    ```text
    [WEAKNESS] except:
    ```
- **Fix:** Add a central error handler. Avoid bare except: and print(e); use proper error handlers.

## Frontend

### Navigation Fallback & Not-Found Handling
- **Status:** misconfigured
- **Priority:** medium
- **Confidence:** 0.80/1.0
- **Misconfiguration:** Frontend lacks explicit 404/not-found route boundary; uncaught route navigations may crash or blank-screen.
- **Fix:** Add a designated 404/not-found fallback route to handle broken links and invalid URL navigation gracefully.

## Resilience

### Retry with Backoff
- **Status:** misconfigured
- **Priority:** high
- **Confidence:** 0.80/1.0
- **Misconfiguration:** [WEAKNESS] time.sleep(1)
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:262`
    ```text
    backoff
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:336`
    ```text
    backoff
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:37`
    ```text
    backoff
    ```
  - `D:\system-design-tool\sdat\evidence\aggregator.py:38`
    ```text
    exponential
    ```
  - `D:\system-design-tool\sdat\orchestrator.py:243`
    ```text
    backoff
    ```
  - `D:\system-design-tool\tests\orchestrator\test_orchestrator.py:87`
    ```text
    [WEAKNESS] time.sleep(1)
    ```
- **Fix:** Use exponential backoff with jitter (tenacity, Polly, or resilience4j). Avoid fixed-interval retries.

## Security

### Secrets Management
- **Status:** misconfigured
- **Priority:** critical
- **Confidence:** 0.80/1.0
- **Misconfiguration:** [WEAKNESS] password = '[REDACTED_SECRET]'; [WEAKNESS] SECRET = '[REDACTED_SECRET]'; [WEAKNESS] API_KEY = '[REDACTED_SECRET]'
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:149`
    ```text
    vault
    ```
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:1051`
    ```text
    sops
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:184`
    ```text
    vault
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:186`
    ```text
    secretsmanager
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:117`
    ```text
    vault
    ```
  - `D:\system-design-tool\tests\cache\test_cache.py:69`
    ```text
    [WEAKNESS] password = '[REDACTED_SECRET]'
    ```
  - `D:\system-design-tool\tests\frontend\test_knowledge_pack.py:139`
    ```text
    [WEAKNESS] SECRET = '[REDACTED_SECRET]'
    ```
  - `D:\system-design-tool\tests\scanners\test_python_scanner.py:340`
    ```text
    [WEAKNESS] API_KEY = '[REDACTED_SECRET]'
    ```
- **Fix:** Use a secrets manager (Vault, AWS Secrets Manager, Azure KeyVault) instead of .env files in production.

### CORS Policy
- **Status:** misconfigured
- **Priority:** high
- **Confidence:** 0.80/1.0
- **Misconfiguration:** [WEAKNESS] Access-Control-Allow-Origin.*\*; [WEAKNESS] Access-Control-Allow-Origin.*\*
- **Evidence:**
  - `D:\system-design-tool\scripts\phase1_bootstrap.py:903`
    ```text
    from fastapi.middleware
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:199`
    ```text
    CORS
    ```
  - `D:\system-design-tool\sdat\concepts\__init__.py:206`
    ```text
    Access-Control-Allow-Origin
    ```
  - `D:\system-design-tool\sdat\rules\architecture.py:135`
    ```text
    CORS
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:139`
    ```text
    CORS
    ```
  - `D:\system-design-tool\sdat\scanners\python.py:145`
    ```text
    [WEAKNESS] Access-Control-Allow-Origin.*\*
    ```
  - `D:\system-design-tool\sdat\scanners\typescript.py:334`
    ```text
    [WEAKNESS] Access-Control-Allow-Origin.*\*
    ```
- **Fix:** Configure CORS with an explicit allowlist of origins. Avoid Access-Control-Allow-Origin: *.

>>>>>>> origin/main

---
*Generated by SDAT — System Design Audit Tool*
