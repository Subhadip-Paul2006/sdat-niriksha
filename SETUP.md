# Setup Guide — System Design Audit Tool (SDAT)

This guide walks you through installing and running SDAT for the first time.

---

## 1. Prerequisites

| Dependency | Minimum Version | Check |
|------------|-----------------|-------|
| Python | 3.10+ | `python --version` |
| pip | Latest | `pip --version` |
| Git | 2.30+ | `git --version` |
| Make | Any | `make --version` (optional but recommended) |
| Claude Code | Latest | `claude --version` (if using Claude Code auditor) |
| Google Anti-gravity | Latest | `agy --version` (if using Anti-gravity auditor) |
| Ollama | Latest | `ollama --version` (if using local LLM auditor) |

**If you're on Windows:** Use WSL2 or Git Bash. The tool uses POSIX paths internally. PowerShell support is planned (Phase 4).

---

## 2. Installation

### Option A — Git Submodule (Recommended)

This is the primary distribution method. SDAT lives inside your project as `.system-design-tool/`.

```bash
# In the root of your target repository:
git submodule add https://github.com/<your-username>/system-design-tool.git .system-design-tool
git submodule update --init --recursive
```

Verify:
```bash
ls .system-design-tool/
# Expected: README.md, PRD.md, TRD.md, concepts/, scanners/, etc.
```

### Option B — pip install (Coming Phase 10)

```bash
pip install sdat
```

### Option C — Manual (Development)

```bash
git clone https://github.com/<your-username>/system-design-tool.git
cd system-design-tool
```

---

## 3. Configuration

1. Copy the example config:
   ```bash
   cp .system-design-tool/config.yaml.example .system-design-tool/config.yaml
   ```

2. Edit `config.yaml` to select the AI auditor provider:
   ```yaml
   auditor:
     provider: claude-code    # or: cursor | antigravity | ollama | none
     timeout_seconds: 600
   ```

3. No API keys required for the `none` provider (no AI, signal-only audit).

---

## 4. Running an Audit

### Make target

```bash
cd .system-design-tool
make audit TARGET=../
```

### Direct script

```bash
cd .system-design-tool
./run.sh audit ../
```

Both methods produce:
- `../docs/audit/01-inventory.md`
- `../docs/audit/02-gaps.md`
- `../docs/audit/03-misconfigurations.md`
- `.sdat-cache/signals.json`
- `.sdat-cache/decisions.json`

### What happens under the hood

```
make audit
  │
  ├── 1. Load config.yaml
  ├── 2. Validate TARGET path (no drive roots, no symlink escapes)
  ├── 3. Run each enabled scanner against TARGET
  │       └── Produce .sdat-cache/signals.json
  ├── 4. Build context summary (max 2K tokens)
  ├── 5. Invoke AI auditor (or none-stub) → .sdat-cache/decisions.json
  ├── 6. Render three reports → docs/audit/
  └── 7. Print summary + file paths
```

---

## 5. Reading the Reports

### 01-inventory.md

Shows every system-design concept the tool found *implemented* in the project. Each entry includes:
- Concept name and category
- Confidence score
- Evidence file path and line range
- How it's wired in

### 02-gaps.md

Shows concepts that *should* be present (based on the project type — e.g., a payment API should have rate limiting) but aren't found at all. Each gap includes:
- Priority (critical / high / medium / low)
- Why the concept matters for *this specific project*
- How to add it (1-3 sentences)

### 03-misconfigurations.md

The high-signal report. Shows concepts that exist but are fragile:
- Cache without TTL
- Retries without max attempts or jitter
- JWT without audience validation
- Unbounded pagination queries
- No graceful shutdown
- Hardcoded credentials in config

Each misconfiguration includes the affected file, line range, and a fix recommendation.

---

## 6. Updating SDAT

When you need the latest features:

```bash
cd .system-design-tool
git submodule update --remote
# Review changes:
git diff HEAD
```

Commit the submodule pointer update to your host repo:

```bash
cd ../
git add .system-design-tool
git commit -m "chore: update sdat submodule"
```

---

## 7. Troubleshooting

### "Scanner not found for file extension `.xyz`"

The file extension isn't registered in `scanners/registry.yaml`. Add it or open an issue.

### "AI auditor CLI not found"

Install the required tool or switch to `provider: none` in `config.yaml`.

### "PermissionError: target path is a drive root"

You passed `/` or `C:\` as TARGET. Pass a specific project directory. Use `--force` to override.

### "0 signals produced"

Either the project genuinely uses none of the concepts in the knowledge base (unlikely), or no scanners are enabled. Check `config.yaml`.

### Reports are stale after code changes

Re-run `make audit`. Reports are generated fresh every run. Historical reports are stored in `docs/audit/runs/<timestamp>/`.

---

## 8. Using SDAT with AI Coding Agents

### Claude Code

```
In .system-design-tool/:
claude -p "Run the system-design audit against ../ and produce the three reports in docs/audit/"
```

### Cursor

```
In .system-design-tool/:
Run the system-design audit and generate the three reports in docs/audit/
```

### Google Anti-gravity

```
In .system-design-tool/:
Run the system-design audit. Use the Claude Code adapter. Target is ../.
```

### General pattern

The prompt to any agent is always the same structure:
1. "Run the scanners in `scanners/` against the target repo (read TARGET from `config.yaml`)"
2. "Produce `signals.json` in `.sdat-cache/`"
3. "Run the AI audit using the prompts in `auditor/prompts/`"
4. "Render the three reports to `docs/audit/` using the renderer in `renderer/`"

---

## 9. FAQ

**Q: Does SDAT run on my target repo's code?**
No. It only reads. It writes three markdown files to `docs/audit/` and two JSON files to its own `.sdat-cache/`.

**Q: Do I need an API key?**
No. The default `none` auditor works without any API key. Ollama requires a local server. Claude Code and Cursor use their own local CLI auth.

**Q: Can I customize the knowledge base?**
Yes. Edit files in `concepts/` and run `make rebuild-kb-index`. See PHASES.md Phase 1 and Phase 11.

**Q: How long does an audit take?**
Scanning: < 60s for 100k LOC. AI audit: 1–5 minutes depending on LLM latency. Rendering: < 1s. Total: under 10 minutes.

**Q: Can I run SDAT in CI?**
Yes, planned for Phase 12. Currently runs locally only.