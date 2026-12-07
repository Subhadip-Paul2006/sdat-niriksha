# SDAT Performance Benchmarking Runbook

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative performance benchmarking runbook for testing filesystem traversal, multi-language AST scanner throughput, swarm agent concurrency, and telemetry metrics. |
| **Scope** | `tests/performance/`, `sdat/telemetry/tracker.py`, `sdat/swarm/orchestrator.py`, and AST scanners. |
| **Intended Consumers** | Performance engineers, core maintainers, CI benchmark runners. |
| **Source References** | `tests/performance/test_phase_c_concurrency_and_traversal.py`, `sdat/telemetry/tracker.py`, `.sdat/commands/README.md`. |
| **Relationships** | Informs performance limits documented in [`.sdat/instructions/configuration-spec.md`](../instructions/configuration-spec.md) and [`.sdat/skills/ast-scanning.md`](../skills/ast-scanning.md). |

---

## 1. Performance Architecture & SLA Targets

SDAT is engineered for deterministic, high-throughput static audits on massive enterprise codebases:
- **Filesystem Traversal SLA:** Discover and filter 20,000+ files in `<0.50` seconds.
- **AST Scanner Throughput:** $> 500$ files/second per scanner thread.
- **Swarm Concurrency Efficiency:** Linear scaling across 1 to 16 worker threads without memory exhaustion or lock contention.
- **Independent Agent Timeout:** Queued agents must receive their full `agent_timeout_seconds` (30.0s) budget regardless of queue wait duration.
- **Content-Hashed Cache Speedup:** $\ge 10\times$ latency reduction on warm cache runs.

---

## 2. Automated Benchmark Test Suite

### Running Concurrency and Traversal Benchmarks
Execute the dedicated performance test module:
```bash
python -m pytest tests/performance/test_phase_c_concurrency_and_traversal.py -v
```

### Key Assertions Tested
1. **Pruning Scalability (`test_traversal_scalability`):**
   Generates a synthetic tree with 20,000+ files distributed across nested ignored paths (`node_modules`, `.next`, `.venv`, `__pycache__`, `dist`). Asserts `safe_find_files` prunes all non-code directories in `<0.25s`.
2. **Independent Timeout Accounting (`test_queued_agents_retain_full_timeout`):**
   Schedules 20 long-running mock agents across 2 worker threads. Verifies that agents delayed in the executor queue still receive their full independent 30.0s execution window without false timeout cancellation.
3. **Daemon Worker Clean Termination (`test_daemon_thread_pool_termination`):**
   Verifies that `_DaemonThreadPoolExecutor` promptly returns upon pipeline termination without hanging indefinitely on uncooperative background threads.

---

## 3. Real-World Workload Benchmarking

### 1. Traversal & Discovery Benchmark
Measure filesystem scanning time on a target repository:
```bash
python -c "
import time
from pathlib import Path
from sdat.scanners.base import safe_find_files

start = time.perf_counter()
files = safe_find_files(Path('.'), exclude_dirs={'node_modules', '.git', 'dist', 'build', '__pycache__', '.venv', 'venv'})
elapsed = time.perf_counter() - start
print(f'Discovered {len(files)} files in {elapsed:.4f}s ({len(files)/elapsed:.1f} files/sec)')
"
```

### 2. Multi-Language Scanner Throughput Benchmark
Test raw AST parsing throughput across languages:
```bash
python -c "
import time
from pathlib import Path
from sdat.scanners.registry import get_default_scanner_registry

registry = get_default_scanner_registry()
target = Path('.')

for lang in ['python', 'typescript', 'go', 'rust', 'java']:
    scanner = registry.get_scanner(lang)
    if not scanner:
        continue
    files = scanner.discover_files(target)
    if not files:
        continue
    start = time.perf_counter()
    facts = scanner.extract_evidence(files)
    elapsed = time.perf_counter() - start
    print(f'[{lang.upper()}] Scanned {len(files)} files -> Extracted {len(facts)} facts in {elapsed:.3f}s ({len(files)/elapsed:.1f} files/sec)')
"
```

### 3. Swarm Concurrency Scaling Benchmark
Measure total audit duration across different thread pool concurrency limits:
```bash
# Single-threaded baseline
sdat audit . --max-workers 1 --no-cache --no-ai -o /tmp/bench-w1

# 2 Workers
sdat audit . --max-workers 2 --no-cache --no-ai -o /tmp/bench-w2

# 4 Workers (Default)
sdat audit . --max-workers 4 --no-cache --no-ai -o /tmp/bench-w4

# 8 Workers
sdat audit . --max-workers 8 --no-cache --no-ai -o /tmp/bench-w8

# 16 Workers
sdat audit . --max-workers 16 --no-cache --no-ai -o /tmp/bench-w16
```

### 4. Cache Efficiency Benchmark
Compare cold scan versus warm cache speedup:
```bash
# Cold scan (bypassing cache)
sdat audit . --no-cache --no-ai -o /tmp/bench-cold

# Warm scan 1 (populates cache)
sdat audit . --no-ai -o /tmp/bench-warm1

# Warm scan 2 (evaluates warm cache hits)
sdat audit . --no-ai -o /tmp/bench-warm2
```

---

## 4. Analyzing Telemetry Metrics (`telemetry.json`)

After every benchmark run, inspect the generated `telemetry.json` file for granular performance diagnostics:

```bash
python -c "
import json
from pathlib import Path

data = json.loads(Path('docs/audit/telemetry.json').read_text(encoding='utf-8'))
print('=== SDAT Benchmark Telemetry Summary ===')
print(f'Run ID:           {data[\"run_id\"]}')
print(f'Total Duration:   {data[\"duration_seconds\"]:.3f}s')
print(f'Raw Evidence:     {data[\"evidence_counts\"][\"raw\"]} facts')
print(f'Cache Hit Ratio:  {data[\"cache_metrics\"][\"hit_ratio\"]*100:.1f}%')
print(f'Agents Executed:  {data[\"agent_statuses\"][\"executed_count\"]}')
print('\nScanner Timings:')
for lang, stats in data.get('scanner_timings', {}).items():
    print(f'  - {lang:12}: {stats[\"duration_ms\"]:6.1f}ms ({stats[\"files_scanned\"]} files, {stats[\"facts_extracted\"]} facts)')
"
```
