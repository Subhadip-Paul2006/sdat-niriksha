# Remediation Card Template

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative structural specification and template for AI-generated and deterministic remediation cards rendered in `04-remediation.md`. |
| **Scope** | `sdat/ai/gateway.py` (`RemediationItem`), `sdat/ai/enrichment.py`, and `04-remediation.md`. |
| **Intended Consumers** | AI Gateway prompt constructors, enrichment workers, software engineers resolving audit findings. |
| **Source References** | `sdat/ai/gateway.py` lines 26–72, `sdat/ai/enrichment.py` lines 480–572, `.sdat/templates/README.md §Template T-04`. |
| **Relationships** | Consumed by [`.sdat/skills/ai-enrichment.md`](../skills/ai-enrichment.md) and [`.sdat/workflows/audit-workflow.md`](../workflows/audit-workflow.md). |

---

## Overview & Integrity Invariants

Remediation cards translate low-level static analysis observations into actionable, executive-ready engineering interventions.

### Mandatory Integrity Invariants
1. **Fact Grounding Invariant:** Every remediation card must be strictly grounded in verified `EvidenceFact` citations extracted by deterministic scanners.
2. **AI Boundary Invariant:** AI reasoning layers may explain and format remediation steps, but **never** alter decision status, certainty score, or evidence file/line pointers.
3. **Actionability Invariant:** Every card must contain concrete, reproducible before/after code transformations and executable verification commands.

---

## Canonical Card Layout

Each remediation card is rendered as an H3 block inside `04-remediation.md`:

```markdown
### <INDEX>. [<SEVERITY>] <Concept Name>

**Concept ID:** `<concept_id>` | **Status:** `<status>` | **Confidence:** `<confidence_percent>%`

#### Finding
<Verbatim description of the architectural defect, absent safeguard, or misconfiguration.>

#### Evidence
| File | Line | Snippet | Observation Note |
|:---|:---:|:---|:---|
| `<file_path>` | `<line_number>` | `<snippet>` | `<note>` |

#### Why It Matters
<Clear explanation of the architectural hazard, technical debt, or reliability threat created by this defect.>

#### Architectural Impact
<Detailed failure modes: cascading outages, thread exhaustion, data corruption, latency degradation, or retry storms.>

#### Architectural Reasoning (<AI_MODEL_NAME> — <EXECUTION_MODE>)
> <AI reasoning quote block explaining why this defect manifests and how the proposed pattern remedies the root cause.>

#### Recommended Solution
<Direct architectural solution pattern describing the target state and recommended frameworks or libraries.>

#### Architectural Transformation

**Current Architecture (Defective State):**
```mermaid
graph LR
    Client[Client Request] --> Service[Upstream Service]
    Service -->|Unbounded HTTP Call| Dependency[External API]
    Dependency -.->|Timeout / 500 Failure| Service
    Service -.->|Cascading Crash| Client
```

**Target Architecture (Remediated State):**
```mermaid
graph LR
    Client[Client Request] --> Service[Upstream Service]
    Service --> CircuitBreaker{Circuit Breaker}
    CircuitBreaker -->|Normal Flow / Bounded Timeout| Dependency[External API]
    CircuitBreaker -.->|Tripped / Fail Fast| Fallback[Cached Fallback]
    Fallback --> Client
```

#### Concrete Implementation Steps
1. **Dependency Installation:** Add required resilience library to dependencies (e.g. `pybreaker`, `tenacity`).
2. **Configuration Baseline:** Declare environment-driven timeout and retry parameters in application configuration.
3. **Wrapper Integration:** Wrap external client calls with timeout bounds and fallback handlers.
4. **Telemetry Export:** Instrument circuit breaker state transitions with metric counters.

#### Code Remediation Snippets

**Before (Vulnerable):**
```python
# app/client.py
import requests

def fetch_external_data(resource_id: str):
    # Direct unbounded HTTP call without timeout or retry
    response = requests.get(f"https://api.external.com/items/{resource_id}")
    return response.json()
```

**After (Remediated):**
```python
# app/client.py
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=1, max=10),
    retry=retry_if_exception_type(requests.RequestException),
    reraise=True,
)
def fetch_external_data(resource_id: str):
    # Bounded timeout prevents connection starvation
    response = requests.get(
        f"https://api.external.com/items/{resource_id}",
        timeout=(2.0, 5.0)  # (connect_timeout, read_timeout)
    )
    response.raise_for_status()
    return response.json()
```

#### Validation Criteria
- **Unit / Integration Test:**
  ```bash
  pytest tests/integration/test_client_resilience.py -k "test_timeout_triggers_retry"
  ```
- **CLI Verification:**
  ```bash
  sdat audit . --no-ai
  ```
- **Operational Verification:**
  Assert that upstream network latency injection trips breaker within 5.0 seconds without exhausting web server worker pool threads.

#### Trade-offs & Operational Considerations
- **Memory vs Freshness:** Caching fallbacks increases memory footprint while reducing upstream dependency pressure.
- **Latency vs Accuracy:** Retries add latency to failed requests; backoff with full jitter is mandatory to prevent thundering herd spikes.
```

---

## Data Model Mapping (`RemediationItem`)

| Remediation Card Field | `sdat/ai/gateway.py::RemediationItem` Attribute | Type |
|:---|:---|:---|
| Concept Title & Severity | `concept_name`, `severity` | `str`, `str` |
| Concept ID & Status | `concept_id`, `status` | `str`, `str` |
| Confidence | `confidence` | `float` |
| Finding | `finding` | `str` |
| Evidence | `evidence` | `List[dict]` |
| Why It Matters | `why_it_matters` | `str` |
| Architectural Impact | `architectural_impact` | `str` |
| Architectural Reasoning | `ai_reasoning` | `str` |
| Recommended Solution | `recommended_solution` | `str` |
| Architectural Diagrams | `diagram_before`, `diagram_after` | `Optional[str]` |
| Implementation Steps | `implementation_steps` | `List[str]` |
| Validation Criteria | `validation` | `str` |
| Trade-offs | `trade_offs` | `Optional[str]` |
