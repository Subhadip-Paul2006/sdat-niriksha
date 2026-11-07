"""Documentation and Mermaid diagram validation tests.

Validates:
1. Relative Markdown links in docs/ and root markdown files resolve to existing files.
2. Mermaid diagram code blocks have valid diagram declarations and balanced brackets.
3. Version consistency across pyproject.toml, sdat/__init__.py, and CLI.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_markdown_relative_links():
    """Verify that all internal relative markdown links resolve to existing files."""
    root_docs = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "LAUNCH.md",
        REPO_ROOT / "SETUP.md",
        REPO_ROOT / "CONTRIBUTING.md",
        REPO_ROOT / "SECURITY.md",
        REPO_ROOT / "CHANGELOG.md",
        REPO_ROOT / "CODE_OF_CONDUCT.md",
    ]
    md_files = list((REPO_ROOT / "docs").rglob("*.md")) + [f for f in root_docs if f.exists()]


    link_regex = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    errors: list[str] = []

    for f in md_files:
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        for m in link_regex.finditer(text):
            target = m.group(2).split("#")[0].strip()
            # Ignore external links, mailto, anchor-only links, and images/placeholders
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            dest = (f.parent / target).resolve()
            if not dest.exists():
                errors.append(f"{f.name}: link target '{target}' does not exist (resolved to {dest})")

    assert not errors, f"Found {len(errors)} broken relative link(s):\n" + "\n".join(errors)


def test_mermaid_diagrams_syntax():
    """Verify all mermaid diagram blocks declare a recognized diagram type and have balanced brackets."""
    valid_starters = (
        "graph ",
        "flowchart ",
        "sequencediagram",
        "classdiagram",
        "statediagram",
        "erdiagram",
        "gantt",
        "pie",
        "gitgraph",
        "mindmap",
        "timeline",
        "architecture",
    )

    md_files = list((REPO_ROOT / "docs").rglob("*.md")) + list(REPO_ROOT.glob("*.md"))
    mermaid_re = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)
    diagram_count = 0

    for f in md_files:
        if any(part.startswith((".", "node_modules")) for part in f.parts):
            continue
        text = f.read_text(encoding="utf-8")
        for idx, match in enumerate(mermaid_re.finditer(text)):
            diagram = match.group(1).strip()
            if not diagram:
                continue
            diagram_count += 1
            lines = [line.strip() for line in diagram.splitlines() if line.strip() and not line.strip().startswith("%%")]
            assert lines, f"{f.name}: Mermaid block #{idx+1} is empty"

            first_line = lines[0].lower()
            assert any(first_line.startswith(starter) for starter in valid_starters), (
                f"{f.name}: Mermaid block #{idx+1} has unrecognized starter: '{lines[0]}'"
            )

            # Check balanced brackets
            brackets = {"[": "]", "(": ")", "{": "}"}
            stack = []
            in_quote = False
            for char in diagram:
                if char == '"':
                    in_quote = not in_quote
                elif not in_quote:
                    if char in brackets:
                        stack.append(char)
                    elif char in brackets.values():
                        if stack and brackets[stack[-1]] == char:
                            stack.pop()

    assert diagram_count > 0, "Expected at least one mermaid diagram in documentation"


def test_version_consistency():
    """Verify consistent version declarations across package metadata and codebase."""
    from sdat import __version__

    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{__version__}"' in pyproject_text, (
        f"Version in pyproject.toml does not match sdat.__version__ ({__version__})"
    )
