"""Static go.mod manifest parser for SDAT Project Intelligence.

Parses Go module manifests (`module`, `go`, `toolchain`, `require`, `replace`)
without invoking the `go` CLI, executing external commands, or performing network I/O.

Invariants:
1. Strictly static: reads only the target file with explicit size bounds.
2. Sandboxed local replace paths: local replace targets escaping `target_root`
   have `local_dir` set to `None`.
3. Cross-platform & Python 3.10-3.13 compatible.
"""

from __future__ import annotations

import ntpath
import re
from dataclasses import dataclass
from pathlib import Path

_INDIRECT_COMMENT_RE = re.compile(r"\bindirect\b")


@dataclass(frozen=True, slots=True)
class GoModReplace:
    """A Go module replace directive parsed statically from go.mod."""

    old_path: str
    old_version: str | None = None
    new_path: str = ""
    new_version: str | None = None
    local_dir: Path | None = None


@dataclass(frozen=True, slots=True)
class GoModRequire:
    """A Go module require directive parsed statically from go.mod."""

    module_path: str
    version: str = ""
    indirect: bool = False


@dataclass(frozen=True, slots=True)
class GoModInfo:
    """Static representation of a parsed go.mod manifest."""

    module_path: str
    go_version: str | None = None
    requires: tuple[GoModRequire, ...] = ()
    replaces: tuple[GoModReplace, ...] = ()
    mod_file: Path | None = None
    toolchain: str | None = None


def _split_line_comment(line: str) -> tuple[str, str]:
    """Split a go.mod line into (code_part, comment_text), respecting quotes."""
    in_double = False
    in_backtick = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_double:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_double = False
        elif in_backtick:
            if ch == "`":
                in_backtick = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "`":
                in_backtick = True
            elif ch == "/" and i + 1 < n and line[i + 1] == "/":
                return line[:i], line[i + 2 :]
        i += 1
    return line, ""


def _unescape_go_quoted(raw: str) -> str:
    """Decode basic Go double-quoted string escape sequences."""
    out: list[str] = []
    i = 0
    n = len(raw)
    escapes = {
        "\\": "\\",
        '"': '"',
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "a": "\a",
        "b": "\b",
        "f": "\f",
        "v": "\v",
    }
    while i < n:
        ch = raw[i]
        if ch == "\\" and i + 1 < n and raw[i + 1] in escapes:
            out.append(escapes[raw[i + 1]])
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _tokenize_go_mod_line(code: str) -> list[str]:
    """Tokenize a comment-stripped go.mod line respecting quotes, parens, and `=>`."""
    tokens: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch.isspace():
            i += 1
            continue
        if ch in ("(", ")"):
            tokens.append(ch)
            i += 1
            continue
        if ch == "=" and i + 1 < n and code[i + 1] == ">":
            tokens.append("=>")
            i += 2
            continue
        if ch == '"':
            i += 1
            start = i
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if code[i] == '"':
                    break
                i += 1
            tokens.append(_unescape_go_quoted(code[start:i]))
            if i < n and code[i] == '"':
                i += 1
            continue
        if ch == "`":
            i += 1
            start = i
            while i < n and code[i] != "`":
                i += 1
            tokens.append(code[start:i])
            if i < n and code[i] == "`":
                i += 1
            continue

        start = i
        while i < n:
            c = code[i]
            if c.isspace() or c in ("(", ")", '"', "`"):
                break
            if c == "=" and i + 1 < n and code[i + 1] == ">":
                break
            i += 1
        tokens.append(code[start:i])
    return tokens


def _looks_like_fs_path(path_str: str) -> bool:
    """Return True if a replace target string represents a local filesystem path."""
    if not path_str:
        return False
    if path_str in (".", ".."):
        return True
    if path_str.startswith(("./", "../", ".\\", "..\\", "/", "\\")):
        return True
    if ntpath.splitdrive(path_str)[0]:
        return True
    if "\\" in path_str:
        return True
    return False


def _resolve_sandboxed_local_replace(
    new_path: str,
    new_version: str | None,
    mod_dir: Path | None,
    sandbox_root: Path | None,
) -> Path | None:
    """Resolve a local replace path relative to mod_dir, enforcing sandbox_root containment."""
    if new_version is not None or not _looks_like_fs_path(new_path):
        return None
    if sandbox_root is None:
        return None

    has_drive = bool(ntpath.splitdrive(new_path)[0])
    norm_rel = new_path.replace("\\", "/")
    is_abs = has_drive or new_path.startswith(("/", "\\")) or Path(norm_rel).is_absolute()

    try:
        if is_abs:
            cand = Path(new_path).resolve()
        elif mod_dir is not None:
            cand = (mod_dir / norm_rel).resolve()
        else:
            return None
        if cand.is_relative_to(sandbox_root):
            return cand
    except OSError:
        return None
    return None


def parse_go_mod_content(
    content: str,
    mod_file: Path | str | None = None,
    target_root: Path | str | None = None,
) -> GoModInfo | None:
    """Statically parse go.mod content into a GoModInfo record."""
    if not content:
        return None
    cleaned = content.lstrip("\ufeff")
    if not cleaned.strip():
        return None

    resolved_mod: Path | None = None
    if mod_file is not None:
        try:
            resolved_mod = Path(mod_file).resolve()
        except OSError:
            resolved_mod = Path(mod_file)

    sandbox_root: Path | None = None
    if target_root is not None:
        try:
            sandbox_root = Path(target_root).resolve()
        except OSError:
            sandbox_root = Path(target_root)
    elif resolved_mod is not None:
        sandbox_root = resolved_mod.parent

    mod_dir = resolved_mod.parent if resolved_mod is not None else sandbox_root

    module_path: str | None = None
    go_version: str | None = None
    toolchain: str | None = None
    requires: list[GoModRequire] = []
    replaces: list[GoModReplace] = []
    current_block: str | None = None

    def process_entry(directive: str, entry_tokens: list[str], comment_text: str) -> None:
        nonlocal module_path, go_version, toolchain
        if not entry_tokens:
            return
        if directive == "module":
            module_path = entry_tokens[0]
        elif directive == "go":
            go_version = entry_tokens[0]
        elif directive == "toolchain":
            toolchain = entry_tokens[0]
        elif directive == "require":
            if len(entry_tokens) >= 2:
                requires.append(
                    GoModRequire(
                        module_path=entry_tokens[0],
                        version=entry_tokens[1],
                        indirect=_INDIRECT_COMMENT_RE.search(comment_text) is not None,
                    )
                )
        elif directive == "replace":
            if "=>" not in entry_tokens:
                return
            arrow_idx = entry_tokens.index("=>")
            lhs = entry_tokens[:arrow_idx]
            rhs = entry_tokens[arrow_idx + 1 :]
            if len(lhs) not in (1, 2) or len(rhs) not in (1, 2):
                return
            old_path = lhs[0]
            old_version = lhs[1] if len(lhs) == 2 else None
            new_path = rhs[0]
            new_version = rhs[1] if len(rhs) == 2 else None
            local_dir = _resolve_sandboxed_local_replace(
                new_path=new_path,
                new_version=new_version,
                mod_dir=mod_dir,
                sandbox_root=sandbox_root,
            )
            replaces.append(
                GoModReplace(
                    old_path=old_path,
                    old_version=old_version,
                    new_path=new_path,
                    new_version=new_version,
                    local_dir=local_dir,
                )
            )

    for raw_line in cleaned.splitlines():
        code_part, comment_text = _split_line_comment(raw_line)
        tokens = _tokenize_go_mod_line(code_part)
        if not tokens:
            continue

        if current_block is None:
            directive = tokens[0]
            if len(tokens) >= 2 and tokens[1] == "(":
                current_block = directive
                rest = tokens[2:]
                if ")" in rest:
                    close_idx = rest.index(")")
                    if close_idx > 0:
                        process_entry(current_block, rest[:close_idx], comment_text)
                    current_block = None
                elif rest:
                    process_entry(current_block, rest, comment_text)
            else:
                process_entry(directive, tokens[1:], comment_text)
        else:
            if ")" in tokens:
                close_idx = tokens.index(")")
                if close_idx > 0:
                    process_entry(current_block, tokens[:close_idx], comment_text)
                current_block = None
            else:
                process_entry(current_block, tokens, comment_text)

    if not module_path:
        return None

    return GoModInfo(
        module_path=module_path,
        go_version=go_version,
        requires=tuple(requires),
        replaces=tuple(replaces),
        mod_file=resolved_mod,
        toolchain=toolchain,
    )


def parse_go_mod(
    go_mod_path: Path | str,
    target_root: Path | str | None = None,
    max_file_bytes: int = 1 * 1024 * 1024,
) -> GoModInfo | None:
    """Statically parse a go.mod file on disk with size and sandbox guards."""
    mod_path = Path(go_mod_path)
    try:
        if not mod_path.is_file():
            return None
        if mod_path.stat().st_size > max_file_bytes:
            return None
        resolved_mod = mod_path.resolve()
        sandbox_root = (
            Path(target_root).resolve() if target_root is not None else resolved_mod.parent
        )
        if not resolved_mod.is_relative_to(sandbox_root):
            return None
        raw = mod_path.read_bytes()
    except OSError:
        return None

    if len(raw) > max_file_bytes:
        return None

    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        content = raw.decode("latin-1", errors="replace")

    return parse_go_mod_content(
        content=content,
        mod_file=resolved_mod,
        target_root=sandbox_root,
    )
