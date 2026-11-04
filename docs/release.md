# Release Engineering & Publishing Guide

This document outlines the packaging standards, build verification, and release engineering process for **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.

---

## 1. PyPI Distribution Identity & Name Collision Analysis

The distribution name `sdat` is permanently occupied on PyPI by an unrelated biomedical package (SPLiT-seq toolkit).

### Candidate Evaluation

| Candidate Name | PyPI Status | Brand Alignment | Recommendation |
|:---------------|:-----------:|:----------------|:---------------|
| `sdat-niriksha` | **AVAILABLE (HTTP 404)** | Preserves both the public acronym (SDAT) and internal codename (NIRĪKṢĀ). | **Recommended** |
| `niriksha` | **AVAILABLE (HTTP 404)** | Clean Sanskrit codename (*तन्त्रविन्यास-निरीक्षा*). | Secondary Alternative |
| `sdat-system-design-auditor`| **AVAILABLE (HTTP 404)** | Explicit descriptive name, but longer to type. | Tertiary Alternative |

> [!CRITICAL]
> **Do not publish under `sdat`**. Attempting to upload to PyPI under `sdat` will result in HTTP 403 Forbidden.
> Final publication is held until explicit confirmation of the distribution name (`sdat-niriksha`) by the project maintainer.

---

## 2. Package & Command Separation

| Dimension | Identifier | Notes |
|:----------|:-----------|:------|
| **PyPI Distribution Name** | `sdat-niriksha` | What users install via `pip install sdat-niriksha`. |
| **Python Import Package** | `sdat` | What code imports: `import sdat`. Unaffected by distribution name change. |
| **Console CLI Commands** | `sdat` and `niriksha` | Both executable commands mapped via `[project.scripts]`. |

---

## 3. End-to-End Release Pipeline

The Mermaid diagram below shows the multi-stage release flow: local artifact verification, build isolation, TestPyPI staging, GitHub Actions Trusted Publishing via OIDC, and post-publication smoke testing.

```mermaid
flowchart TD
    START([Maintainer Tag: v0.1.0]) --> PRE_CHECK{Pre-Flight Local Checks\nAll Tests Pass & Clean Git Tree?}
    
    PRE_CHECK -- "Fails" --> ABORT_LOCAL[Fix Issues / Abort Release]
    PRE_CHECK -- "Passes" --> BUILD_LOCAL["python -m build --outdir dist_temp/\nBuild Wheel & Sdist"]
    
    BUILD_LOCAL --> TWINE_CHK["twine check --strict dist_temp/*\nValidate Metadata & Rendering"]
    TWINE_CHK --> SMOKE_TEST["Clean Venv Installation Smoke Test\npip install dist_temp/*.whl\nsdat --help & sdat audit test_fixtures/"]
    
    SMOKE_TEST --> PUSH_TAG["Push Git Tag to GitHub\ngit push origin v0.1.0"]
    
    subgraph S_GHA["GitHub Actions CI/CD (release.yml)"]
        PUSH_TAG --> GHA_TRIGGER[Release Workflow Triggered\non: push: tags: 'v*']
        GHA_TRIGGER --> GHA_BUILD[Matrix Build & Test\nPython 3.10 - 3.13]
        GHA_BUILD --> GHA_ARTIFACTS[Build Final Wheel & Sdist]
        
        GHA_ARTIFACTS --> GHA_TESTPYPI["Publish to TestPyPI\n(Trusted Publishing OIDC)"]
        GHA_TESTPYPI --> GHA_APPROVAL{"Protected Environment\nManual Maintainer Approval"}
        
        GHA_APPROVAL -- "Approved" --> GHA_PYPI["Publish to Production PyPI\npypa/gh-action-pypi-publish\n(OIDC id-token: write)"]
    end
    
    GHA_PYPI --> POST_VERIFY["Post-Publication Smoke Test\npip install sdat-niriksha\nsdat audit /sample/project"]
    POST_VERIFY --> SUCCESS([Release Live on PyPI])

    classDef pass fill:#16a34a,stroke:#15803d,color:#ffffff;
    classDef warn fill:#ca8a04,stroke:#a16207,color:#ffffff;
    classDef fail fill:#dc2626,stroke:#b91c1c,color:#ffffff;
    classDef neutral fill:#2563eb,stroke:#1d4ed8,color:#ffffff;

    class SUCCESS,POST_VERIFY,GHA_PYPI pass;
    class GHA_APPROVAL,SMOKE_TEST warn;
    class ABORT_LOCAL fail;
    class START,BUILD_LOCAL,TWINE_CHK,PUSH_TAG neutral;
```

---

## 4. PyPI Trusted Publishing (OIDC) Setup

SDAT uses **PyPI Trusted Publishing** (OpenID Connect), eliminating the need for long-lived, risk-prone API tokens in GitHub repository secrets:

1. Log into your PyPI account at [pypi.org](https://pypi.org).
2. Go to **Account Settings** $\rightarrow$ **Publishing** $\rightarrow$ **Add a new publisher**.
3. Configure the publisher:
   - **PyPI Project Name:** `sdat-niriksha`
   - **Owner:** `Subhadip-Paul2006`
   - **Repository Name:** `DEV-Week3`
   - **Workflow name:** `release.yml`
   - **Environment name:** `pypi`
4. In GitHub repository settings (`Subhadip-Paul2006/DEV-Week3`):
   - Go to **Settings** $\rightarrow$ **Environments**.
   - Create environment named `pypi`.
   - Add required reviewers to enforce a manual gate before production release.
