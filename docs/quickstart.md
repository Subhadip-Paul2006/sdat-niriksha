# Quick-Start Guide — SDAT / NIRĪKṢĀ

This quick-start tutorial guides you through running your first system-design audit on a codebase in under 5 minutes.

---

## 1. Prerequisites

Ensure you have Python 3.10+ installed and SDAT installed into your environment:

```bash
# Check Python version
python --version

# Verify SDAT CLI is available
sdat --version
```

If you haven't installed SDAT yet, see the [Installation Guide](installation.md).

---

## 2. Step 1: Create a Sample Microservice (Optional)

To test SDAT against a sample codebase, create a temporary directory with a simple FastAPI/Redis service:

```bash
mkdir my-sample-api && cd my-sample-api
mkdir app
```

Create `app/main.py`:
```python
"""Sample payment service with architectural patterns and gaps."""
import logging
from pydantic import BaseModel, Field
import redis
from psycopg2 import pool

logger = logging.getLogger("service")

class PaymentRequest(BaseModel):
    account_id: int = Field(gt=0)
    amount: float = Field(gt=0.0)

# Caching initialized
cache = redis.Redis(host="localhost", port=6379)

# Architectural Smell: Cache write without TTL
def cache_account(account_id: int, data: str):
    cache.set(f"account:{account_id}", data)

# Database connection pool statically declared
db_pool = pool.SimpleConnectionPool(minconn=1, maxconn=10, dsn="postgresql://localhost/db")

# Architectural Violation: Raw SQL string formatting (SQL Injection risk)
def find_account(cursor, account_id: str):
    cursor.execute(f"SELECT * FROM accounts WHERE id = {account_id}")
```

---

## 3. Step 2: Run a Deterministic Offline Audit

Run SDAT in pure offline mode without requiring any AI provider keys:

```bash
sdat audit . --no-ai --project-type backend
```

### What SDAT executes:
1. **Discovery & Secret Exclusion:** Automatically filters out sensitive files (`.env`, `*.pem`, `*.key`).
2. **AST Scanning:** Scans Python AST trees for imports, instantiations, function calls, and control-flow patterns.
3. **Common Evidence Model (CEM):** Correlates structural `EvidenceFact`s across files.
4. **Swarm Execution:** Dispatches Foundation (`F-01`) and Database (`D-10`) agents with failure isolation and timeouts.
5. **Zero False-PASS Decision Engine:**
   - Detects input validation via Pydantic (`foundation.validation` -> `IMPLEMENTED`).
   - Detects Redis caching client (`foundation.caching` -> `IMPLEMENTED`).
   - Detects raw SQL interpolation (`data.orm` -> `MISCONFIGURED`).
   - Detects static database connection pool, but because no live runtime telemetry exists, reports `performance.connection-pool` -> `REQUIRES_EXTERNAL_EVIDENCE` (preventing false pass under load).
6. **Report Generation:** Produces clean Markdown reports in `.sdat/reports/`.

---

## 4. Step 3: Inspect the Generated Reports

By default, reports are written to `.sdat/reports/`:

```text
.sdat/reports/
├── 01-inventory.md          # All verifiably IMPLEMENTED architecture concepts
├── 02-gaps.md               # MISSING concepts & external telemetry requirements
├── 03-misconfigurations.md  # Architectural anti-patterns and vulnerabilities
└── telemetry.json           # Machine-readable execution metrics
```

### View Inventory:
```bash
cat .sdat/reports/01-inventory.md
```
Contains confirmed implemented concepts and a breakdown of swarm agent execution statuses.

### View Gaps:
```bash
cat .sdat/reports/02-gaps.md
```
Lists missing system-design patterns and contains a dedicated section:  
`## Concepts Requiring External Runtime Telemetry` highlighting connection pooling limits under peak concurrent load.

### View Misconfigurations:
```bash
cat .sdat/reports/03-misconfigurations.md
```
Highlights the raw SQL string formatting vulnerability with exact line number citations (`app/main.py:27`) and remediation guidance.

---

## 5. Step 4: Inspect Active Configuration & Providers

To verify what scanners, rule packs, and agent settings SDAT is using:

```bash
# View active sanitized settings:
sdat config show

# View available AI providers and their status:
sdat providers
```

---

## 6. Step 5: (Optional) Run with AI Enhancement

If you have a local Ollama instance running or an API key configured (e.g., `OPENROUTER_API_KEY` or `OPENAI_API_KEY`), run:

```bash
# Using local Ollama (100% private):
sdat audit . --model ollama/qwen2.5-coder:7b

# Using OpenRouter:
sdat audit . --model qwen/qwen3-coder:free
```

This generates `04-remediation.md` containing plain-language executive summaries and prioritized architectural remediation steps.
