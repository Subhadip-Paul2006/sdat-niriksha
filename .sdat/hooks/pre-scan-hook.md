# Pre-Scan Lifecycle Hook Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Verify target directory existence, enforce root filesystem boundaries, prevent path traversal / symlink escapes, and mandate secret and vendor directory exclusions. |
| **Hook Identifier** | `HOOK-01:PRE-SCAN` |
| **Interception Point** | Stage 1 Entry (Target Discovery & Boundary Validation) |
| **Target Events** | `TargetValidatedEvent`, `DiscoveryProgressEvent` (`sdat/events.py`) |
| **Primary Responsibility** | Verify target directory existence, enforce root filesystem boundaries, prevent path traversal / symlink escapes, and mandate secret and vendor directory exclusions. |
| **Intended Consumers** | Workspace pre-flight evaluators, security auditors, CI/CD pipeline administrators, and filesystem subsystem maintainers. |
| **Scope** | `sdat/fs.py`, `sdat/orchestrator.py` (lines 134–270), `sdat/events.py`. |
| **Source References** | `sdat/fs.py` (lines 1–89), `sdat/orchestrator.py` (lines 134–215), `SECURITY.md` (Trust Boundary T-1), `AI_INSTRUCTIONS.md` (Rules 11–13). |
| **Relationships** | Coordinates with [`README.md`](README.md), [`post-scan-hook.md`](post-scan-hook.md); enforced by [`../guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md); referenced by [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Hook Purpose

The **Pre-Scan Hook (`HOOK-01`)** defines the declarative security and integrity gateway that executes prior to any source file discovery, AST parsing, or scanner initialization. Its single responsibility is ensuring that SDAT operates strictly within an authorized, safe filesystem perimeter.

Static analysis engines possess high potential for accidental resource exhaustion or credential exposure if directed at an inappropriate target (such as an operating system root drive) or if coerced into following malicious symlinks that point outside the repository boundary. The Pre-Scan Hook establishes non-negotiable verification gates to neutralize these risks.

```mermaid
flowchart TD
    START(["CLI Invocation: sdat audit <target_root>"]) --> RESOLVE["Resolve Absolute Path (_resolve_target)"]

    RESOLVE --> CHK_EXIST{"Path Exists & Is Directory?"}
    CHK_EXIST -- No --> ERR_EXIST["ABORT: Target directory does not exist"]
    CHK_EXIST -- Yes --> CHK_ROOT{"Is Filesystem Root? (/ or C:\\)"}

    CHK_ROOT -- Yes --> ERR_ROOT["ABORT: Reject scanning OS root drive"]
    CHK_ROOT -- No --> CHK_LINK{"Follow Directory Symlinks?"}

    CHK_LINK -- Denied --> PRUNE["Prune Excluded Subtrees<br/>(node_modules, .venv, .git, vendor)"]
    PRUNE --> EVT_VAL["Emit TargetValidatedEvent"]

    EVT_VAL --> CHK_SECRET["Inspect Candidates via is_secret_file()<br/>(.env, id_rsa, .pem, .key)"]
    CHK_SECRET --> EXCLUDE["Exclude Secret Files from Scan Queue"]

    EXCLUDE --> EVT_PROG["Emit DiscoveryProgressEvent<br/>(scanners_enabled, eligible_files, excluded_files)"]
    EVT_PROG --> DISCOVERY_DONE(["Proceed to Stage 2: AST Scanning"])
```

---

## 2. Intercepted Events & Payload Contracts

The Pre-Scan Hook intercepts two immutable events defined in `sdat/events.py`:

### 2.1 `TargetValidatedEvent`
Emitted immediately upon canonical path resolution and boundary verification:
```python
@dataclass(frozen=True)
class TargetValidatedEvent:
    target_root: str                # Absolute filesystem path to audited root
    target_name: str                # Base directory name of the target
    is_submodule_detected: bool     # True if Git submodule markers are present
```

### 2.2 `DiscoveryProgressEvent`
Emitted upon completing safe directory pruning and file eligibility filtering:
```python
@dataclass(frozen=True)
class DiscoveryProgressEvent:
    scanners_enabled: tuple[str, ...]   # Tuple of active scanner IDs (e.g. ('python', 'typescript'))
    eligible_files: int                 # Count of accepted, non-excluded candidate source files
    excluded_files: int                 # Count of excluded files (secrets, vendors, oversized)
```

---

## 3. Mandatory Invariants & Validation Checks

Any implementation or automated auditor evaluating the Pre-Scan boundary MUST verify the following five invariant checks:

### Check 1: Existence and Directory Validation
- **Requirement:** The provided `target_root` must exist on the local filesystem and must resolve to a valid directory (`path.is_dir() == True`).
- **Failure Action:** If the path points to a regular file, a non-existent path, or an inaccessible device handle, the hook halts execution with an explicit `FileNotFoundError` or `ValueError`.

### Check 2: Root Filesystem Denial
- **Requirement:** SDAT must never scan an entire filesystem or operating system partition root (e.g., `/`, `C:\`, `D:\`).
- **Rationale:** Scanning root directories causes massive disk thrashing, encounters recursive system mounts (`/proc`, `/sys`), breaches administrative boundaries, and violates the principle of least privilege.
- **Verification Rule:**
  ```python
  resolved = Path(target_root).resolve()
  if resolved == resolved.parent or str(resolved) in ("/", "C:\\", "D:\\", "E:\\"):
      raise PermissionError("SDAT refuses to scan operating system drive root.")
  ```

### Check 3: Symlink Traversal & Path Traversal Prevention
- **Requirement:** Symlinks escaping the target boundary or creating directory recursion loops must be rejected.
- **Specification (`sdat/fs.py:safe_walk`):**
  - Traversal strictly sets `follow_symlinks=False` by default.
  - Path traversal sequences (`../`, `..\\`) must be eliminated via `Path.resolve()` prior to boundary checks.

### Check 4: Mandatory Directory Pruning (`DEFAULT_PRUNED_DIRECTORIES`)
- **Requirement:** Build artifacts, package manager vendor trees, test caches, and VCS directories must be pruned top-down before directory descent.
- **Authoritative Pruned Set (`sdat/fs.py`):**
  ```python
  DEFAULT_PRUNED_DIRECTORIES = frozenset({
      "node_modules", ".next", ".git", ".venv", "venv", "__pycache__",
      ".pytest_cache", ".ruff_cache", ".sdat_cache", ".sdat-cache",
      ".gemini", ".kilo", "build", "dist", "vendor"
  })
  ```
- **In-Place Pruning Mechanism:** In `safe_walk`, directory traversal modifies `dirnames[:]` in-place, instructing the underlying filesystem walker (`os.walk`) not to recurse into pruned subtrees:
  ```python
  dirnames[:] = [d for d in dirnames if d not in prune_set and not d.startswith(".git")]
  ```

### Check 5: Secret & Credential File Defense (`is_secret_file`)
- **Requirement:** Files containing private keys, access credentials, authentication tokens, or local environment overrides must NEVER be read into AST scanner memory.
- **Specification (`sdat/orchestrator.py`):**
  - **Forbidden Names:** `.env`, `.env.local`, `.env.production`, `.env.staging`, `.env.test`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`, and any file starting with `.env`.
  - **Forbidden Extensions:** `key`, `pem`, `p12`, `pfx`, `pkcs12`, `keystore`, `jks`.
- **Enforcement:** If `is_secret_file(path)` returns `True`, the file is dropped immediately from the scanner candidate queue without reading its content.

---

## 4. File Size Limits & Resource Caps

To protect against denial-of-service from generated minified bundles or binary assets:
- **Maximum File Size (`config.file_size_limit_mb`):** Default `2.0 MB`. Any source file exceeding this limit is skipped.
- **Maximum Files Per Scan (`config.max_files_per_scan`):** Default `10,000` files. If a repository exceeds this cap, discovery halts at the threshold and records a diagnostic warning in the audit manifest.

---

## 5. Error Handling & Recovery Matrix

| Condition | Immediate Action | Telemetry / Event Output | Exit Status |
| :--- | :--- | :--- | :--- |
| `target_root` does not exist | Raise `FileNotFoundError` | Pipeline aborted; no events emitted | Exit Code 2 |
| `target_root` is OS root (`/` or `C:\`) | Raise `PermissionError` | Security denial recorded in CLI log | Exit Code 2 |
| Candidate is a secret file (`.env`) | Skip file silently | Counted in `DiscoveryProgressEvent.excluded_files` | Continuous |
| Candidate exceeds size limit | Skip file | Logged to telemetry as oversized | Continuous |
| Symlink points to external directory | Ignored (`follow_symlinks=False`) | Directory skipped during traversal | Continuous |

---

## 6. Related Documentation

- [`README.md`](README.md) — Master hooks architecture and event index.
- [`post-scan-hook.md`](post-scan-hook.md) — Downstream scanner completion and evidence validation hook.
- [`../guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md) — Non-negotiable repository read-only guardrails.
- [`../guardrails/secret-hygiene.md`](../guardrails/secret-hygiene.md) — Comprehensive secret leak prevention rules.
