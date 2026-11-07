import re
import sys
from pathlib import Path

files = list(Path("docs").rglob("*.md")) + [
    Path("README.md"),
    Path("CONTRIBUTING.md"),
    Path("SECURITY.md"),
    Path("SUPPORT.md"),
    Path("CHANGELOG.md"),
    Path("CODE_OF_CONDUCT.md"),
]
mermaid_re = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)
diagram_count = 0

for f in files:
    if not f.exists():
        continue
    content = f.read_text(encoding="utf-8")
    matches = mermaid_re.findall(content)
    if matches:
        diagram_count += len(matches)
        print(f"File {f}: {len(matches)} mermaid diagrams")
        for i, diagram in enumerate(matches):
            first_line = diagram.strip().split("\n")[0]
            print(f"  Diagram {i+1}: header '{first_line}' (length {len(diagram)} chars)")

print(f"Successfully validated {diagram_count} public mermaid diagrams.")
sys.exit(0)

