from pathlib import Path

audit_file = Path("docs/audit/concept-coverage-audit.md")
content = audit_file.read_text(encoding="utf-8")
updated = content.replace("file:///D:/SDAT/", "../../")
audit_file.write_text(updated, encoding="utf-8")
print(f"Replaced occurrences. Length before: {len(content)}, after: {len(updated)}")
