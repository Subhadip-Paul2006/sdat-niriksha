# 4-Tier Architectural Scoring Model & Mathematical Formulation

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish the mathematical specification, weighting formulas, dimension aggregations, and defect deduction rules for SDAT's health scoring engine. |
| **Single Responsibility** | Define the deterministic 4-tier calculation pipeline translating raw concept decisions into explainable 0–100 architecture health scores. |
| **Intended Consumers** | Core maintainers, scoring engine developers, reporting renderers, and enterprise audit reviewers. |
| **Scope** | `sdat/knowledge/scoring.py`, `sdat/backend/scoring.py`, `sdat/frontend/scoring.py`, and audit report score summaries. |
| **Source References** | `TRD.md` (§1.1.4), `sdat/knowledge/scoring.py`, `sdat/knowledge/models.py`. |
| **Related Documents** | [`.sdat/context/system-architecture.md`](system-architecture.md), [`.sdat/context/concept-taxonomy.md`](concept-taxonomy.md), [`.sdat/context/evidence-model.md`](evidence-model.md). |

---

## 1. The 4-Tier Scoring Architecture

SDAT computes architecture health scores through a deterministic, explainable 4-tier pipeline without hardcoded magic numbers or hidden weights:

```
┌────────────────────────────────────────────────────────┐
│ TIER 1: Concept / Rule Results                         │
│ Evaluated statuses: IMPLEMENTED, MISCONFIGURED,        │
│                     UNKNOWN, MISSING                   │
├────────────────────────────────────────────────────────┤
│                           │                            │
│                           ▼                            │
│ TIER 2: Dimension Scores                               │
│ Domain-specific architectural dimensions:              │
│ (e.g. Resilience, API Design, Security, Concurrency)   │
├────────────────────────────────────────────────────────┤
│                           │                            │
│                           ▼                            │
│ TIER 3: Domain Scores                                  │
│ Composite score for each active workload:              │
│ (e.g. Backend: 85/100, Frontend: 92/100)               │
├────────────────────────────────────────────────────────┤
│                           │                            │
│                           ▼                            │
│ TIER 4: Application-Level Summary Score                │
│ Cross-domain weighted audit score with defect penalties│
│ (Overall Health: 78/100)                               │
└────────────────────────────────────────────────────────┘
```

---

## 2. Mathematical Formulation & Scoring Formulas

### 2.1 Tier 1 to Tier 2: Dimension Score Calculation

Each architectural dimension (e.g., *Resilience*, *API Design*, *State Management*) aggregates a set of evaluated rules $R = \{r_1, r_2, \dots, r_n\}$ with corresponding statuses $s_i \in \text{DecisionStatus}$ and architectural confidences $c_i \in [0.0, 1.0]$.

#### Status Base Weights
Points allocated per decision status:
$$W(s) = \begin{cases} 
100.0 & \text{if } s = \text{IMPLEMENTED} \\
40.0 & \text{if } s = \text{MISCONFIGURED} \\
20.0 & \text{if } s = \text{UNKNOWN} \\
0.0 & \text{if } s = \text{MISSING} 
\end{cases}$$

#### Confidence-Weighted Dimension Score Formula
$$\text{Score}_{\text{dimension}} = \text{round}\left( \frac{\sum_{i=1}^{n} W(s_i) \cdot c_i}{\sum_{i=1}^{n} c_i}, 2 \right)$$

If no rules are evaluated within a dimension (unobserved dimension), it returns a neutral baseline score of $100.0$ with `status: UNKNOWN`.

#### Dimension Status Categorization
The aggregated dimension score maps to an overall dimensional status:
$$\text{Status}_{\text{dimension}} = \begin{cases} 
\text{IMPLEMENTED} & \text{if } \text{Score}_{\text{dimension}} \ge 80.0 \\
\text{MISCONFIGURED} & \text{if } 40.0 \le \text{Score}_{\text{dimension}} < 80.0 \\
\text{MISSING} & \text{if } \text{Score}_{\text{dimension}} < 40.0 
\end{cases}$$

---

### 2.2 Tier 2 to Tier 3: Domain Score Calculation

A domain score represents the composite health of a specific workload (e.g. *Backend Web*, *Frontend UI*, *Database/Storage*) computed from its constituent dimension scores $D = \{d_1, d_2, \dots, d_m\}$ and configured dimension weights $w_{d_j} > 0$:

$$\text{Score}_{\text{domain}} = \text{round}\left( \frac{\sum_{j=1}^{m} \text{Score}_{d_j} \cdot w_{d_j}}{\sum_{j=1}^{m} w_{d_j}}, 2 \right)$$

Where weights default to $1.0$ when not explicitly configured in `sdat.config.yaml`.

---

### 2.3 Tier 3 to Tier 4: Application-Level Summary & Severity Penalties

The final audit health score represents the overall system architecture health across all active domains $K = \{k_1, k_2, \dots, k_p\}$:

#### Base Application Score
$$\text{BaseScore}_{\text{app}} = \text{round}\left( \frac{\sum_{k=1}^{p} \text{Score}_{k} \cdot w_k}{\sum_{k=1}^{p} w_k}, 2 \right)$$

#### Defect Severity Deduction Formula
Architecture scores must reflect the severe risk posed by critical or high-severity vulnerabilities. Deductions are subtracted directly from the base score:

$$\text{Penalty}_{\text{severity}} = (\text{Count}_{\text{critical}} \times 5.0) + (\text{Count}_{\text{high}} \times 2.0)$$

#### Final Application Score
$$\text{FinalScore}_{\text{app}} = \max\left( 0.0, \, \text{round}(\text{BaseScore}_{\text{app}} - \text{Penalty}_{\text{severity}}, 2) \right)$$

The final score is clamped to the range $[0.0, 100.0]$.

---

## 3. Severity Priority Weights & Impact Matrix

Findings emitted by agents carry standardized priority classifications governing defect deduction and report sorting:

| Priority | Meaning & Architectural Impact | Deduction Penalty | Report Action |
| :--- | :--- | :---: | :--- |
| **`CRITICAL`** | Direct risk of data loss, complete system outage, or unauthenticated breach (e.g., hardcoded secrets, infinite retry storm, missing auth). | **5.0 pts** | Blocks CI build (`exit 1`); urgent remediation required. |
| **`HIGH`** | Significant resilience, reliability, or scalability risk (e.g., caching without TTL, missing circuit breaker, unbounded concurrency). | **2.0 pts** | Highlighted in executive summary; must be prioritized. |
| **`MEDIUM`** | Technical debt, suboptimal configurations, or maintenance overhead (e.g., unstructured logging, unversioned API routes). | **0.0 pts** (included in status ratio) | Scheduled for technical debt sprint. |
| **`LOW`** | Minor architectural improvements or stylistic inconsistencies (e.g. missing optional header, non-standard naming). | **0.0 pts** | Informational recommendation. |
| **`INFO`** | Positive verification; pattern is implemented cleanly with production-ready parameters. | **0.0 pts** | Documented as an architectural strength. |

---

## 4. Grounded Dataclass Contracts (`sdat/knowledge/models.py`)

The scoring engine emits immutable dataclasses:

```python
@dataclass(frozen=True)
class DimensionScore:
    dimension: str
    score: float                         # 0.0 to 100.0
    status: DecisionStatus               # IMPLEMENTED | MISCONFIGURED | MISSING | UNKNOWN
    rules_evaluated: int
    rules_passed: int
    notes: tuple[str, ...] = ()

@dataclass(frozen=True)
class DomainScore:
    domain: str
    overall_score: float                 # 0.0 to 100.0
    dimension_scores: dict[str, DimensionScore]
    summary: str = ""

@dataclass(frozen=True)
class AuditScoringSummary:
    application_score: float             # 0.0 to 100.0 (final penalized score)
    domain_scores: dict[str, DomainScore]
    active_domains: tuple[str, ...]
    critical_findings_count: int = 0
    high_findings_count: int = 0
```
