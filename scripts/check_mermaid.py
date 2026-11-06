from pathlib import Path
import re

files = list(Path("docs").rglob("*.md")) + [Path("README.md"), Path("LAUNCH.md"), Path("PHASES.md"), Path("TRD.md"), Path("PRD.md")]
mermaid_re = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)

for f in files:
    if not f.exists():
        continue
    content = f.read_text(encoding="utf-8")
    matches = mermaid_re.findall(content)
    if matches:
        print(f"File {f}: {len(matches)} mermaid diagrams")
        for i, diagram in enumerate(matches):
            first_line = diagram.strip().split("\n")[0]
            print(f"  Diagram {i+1}: header '{first_line}' (length {len(diagram)} chars)")
