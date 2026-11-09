"""Centralized Terminal Presentation & Responsive CLI Rendering Layer for SDAT (NIRĪKṢĀ).

Provides truthful cross-environment terminal rendering:
- Proactive Windows Virtual Terminal (VT) processing initialization via Win32 SetConsoleMode.
- Unified Rich Console initialization with Windows VT auto-detection and modern terminal emulation.
- Graceful handling of virtual environments, global Python, wheel installations, and source checkouts.
- Strict adherence to NO_COLOR (https://no-color.org) and FORCE_COLOR standards.
- Clean plain-text fallback when streams are redirected (pipes/files) or non-interactive.
- Responsive banner and border architecture derived from available console width.
- Adaptive terminal layout (stacked pairs for narrow terminals <60 cols; balanced 2-column for >=60 cols).
- Cell-aware Unicode display measurement for Devanagari (निरीक्षा, तन्त्रविन्यास-निरीक्षा).
- Consistent box drawing geometry across banners and tables (rounded corners: ╭ ╮ ╰ ╯).
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import unicodedata
from typing import Any, Optional

# Ensure clean UTF-8 encoding in Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from sdat import __version__

# Cached default Console singleton
_DEFAULT_CONSOLE: Any = None
_WINDOWS_VT_INITIALIZED: bool = False


def enable_windows_vt_support() -> bool:
    """Proactively enable Windows Virtual Terminal (VT) processing on standard handles.

    On Windows 10 (build >= 15063) and Windows 11, console handles default to VT
    processing disabled until an application requests ENABLE_VIRTUAL_TERMINAL_PROCESSING.
    Calling this guarantees identical TrueColor and ANSI rendering between global
    Python and activated virtual environments.
    """
    global _WINDOWS_VT_INITIALIZED
    if sys.platform != "win32":
        return False

    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        # Explicit 64-bit safe ctypes function prototypes
        kernel32.GetStdHandle.restype = ctypes.c_void_p
        kernel32.GetStdHandle.argtypes = [ctypes.c_long]
        kernel32.GetConsoleMode.restype = ctypes.c_int
        kernel32.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.SetConsoleMode.restype = ctypes.c_int
        kernel32.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]

        # STD_OUTPUT_HANDLE = -11, STD_ERROR_HANDLE = -12
        # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        vt_enabled = False
        for handle_id in (-11, -12):
            handle = kernel32.GetStdHandle(handle_id)
            if handle and handle != -1 and handle != 0xFFFFFFFFFFFFFFFF:
                mode = ctypes.c_ulong()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    if not (mode.value & 0x0004):
                        if kernel32.SetConsoleMode(handle, mode.value | 0x0004):
                            vt_enabled = True
                    else:
                        vt_enabled = True

        if vt_enabled:
            _WINDOWS_VT_INITIALIZED = True
            # Reset Rich's internal cached Windows console features if Rich was imported
            try:
                import rich.console
                if hasattr(rich.console, "_windows_console_features"):
                    rich.console._windows_console_features = None
            except Exception:
                pass
        return vt_enabled

    except Exception:
        return False


# Auto-initialize VT processing on module import when running on Windows
enable_windows_vt_support()


def detect_terminal_capabilities(file: Any = None) -> dict[str, Any]:
    """Diagnose and return complete terminal capability and runtime environment metadata.

    Fulfills D3.1 investigation requirements:
    - sys.executable and Python version
    - Virtual environment status (activated venv, global, source, wheel)
    - stdout / stderr isatty
    - Terminal width and height
    - Encoding
    - Windows VT capability & legacy mode
    - Environment variables: TERM, COLORTERM, NO_COLOR, FORCE_COLOR, TTY_COMPATIBLE,
      TTY_INTERACTIVE, COLUMNS, LINES, WT_SESSION, TERM_PROGRAM.
    """
    target_file = file or sys.stdout
    stdout_tty = bool(hasattr(sys.stdout, "isatty") and sys.stdout.isatty())
    stderr_tty = bool(hasattr(sys.stderr, "isatty") and sys.stderr.isatty())
    target_tty = bool(hasattr(target_file, "isatty") and target_file.isatty())

    is_venv = (
        (hasattr(sys, "base_prefix") and sys.prefix != sys.base_prefix)
        or ("VIRTUAL_ENV" in os.environ)
    )

    rich_ver = None
    try:
        import importlib.metadata
        rich_ver = importlib.metadata.version("rich")
    except Exception:
        try:
            import rich
            rich_ver = getattr(rich, "__version__", "unknown")
        except Exception:
            pass

    env_vars = {
        "TERM": os.environ.get("TERM"),
        "COLORTERM": os.environ.get("COLORTERM"),
        "NO_COLOR": os.environ.get("NO_COLOR"),
        "FORCE_COLOR": os.environ.get("FORCE_COLOR"),
        "TTY_COMPATIBLE": os.environ.get("TTY_COMPATIBLE"),
        "TTY_INTERACTIVE": os.environ.get("TTY_INTERACTIVE"),
        "COLUMNS": os.environ.get("COLUMNS"),
        "LINES": os.environ.get("LINES"),
        "WT_SESSION": os.environ.get("WT_SESSION"),
        "TERM_PROGRAM": os.environ.get("TERM_PROGRAM"),
        "ConEmuANSI": os.environ.get("ConEmuANSI"),
        "ANSICON": os.environ.get("ANSICON"),
        "VIRTUAL_ENV": os.environ.get("VIRTUAL_ENV"),
    }

    # Determine modern terminal support
    is_windows = sys.platform == "win32"
    modern_terminal_env = bool(
        env_vars["WT_SESSION"]
        or env_vars["COLORTERM"] in ("truecolor", "24bit")
        or env_vars["TERM_PROGRAM"]
        or env_vars["ConEmuANSI"] == "ON"
        or env_vars["ANSICON"]
        or env_vars["TTY_COMPATIBLE"] == "1"
    )

    vt_active = _WINDOWS_VT_INITIALIZED or modern_terminal_env or not is_windows

    # Color system detection
    if env_vars["NO_COLOR"] is not None and env_vars["NO_COLOR"] != "":
        resolved_color = None
    elif env_vars["FORCE_COLOR"] not in (None, "", "0", "false", "no"):
        resolved_color = "truecolor" if (modern_terminal_env or not is_windows) else "standard"
    elif not target_tty:
        resolved_color = None
    elif modern_terminal_env or vt_active:
        resolved_color = "truecolor"
    else:
        resolved_color = "windows" if is_windows else "standard"

    cols = get_terminal_width()
    try:
        lines = shutil.get_terminal_size((80, 24)).lines
    except Exception:
        lines = 24
    if env_vars["LINES"] and env_vars["LINES"].isdigit():
        lines = int(env_vars["LINES"])

    # Runtime dependency inspection (fulfills D3.1)
    deps = {
        "rich": rich_ver is not None,
    }
    try:
        import importlib.util
        deps["pyyaml"] = bool(importlib.util.find_spec("yaml"))
        deps["jinja2"] = bool(importlib.util.find_spec("jinja2"))
        deps["pydantic"] = bool(importlib.util.find_spec("pydantic"))
    except Exception:
        deps["pyyaml"] = True
        deps["jinja2"] = True
        deps["pydantic"] = True

    # Terminal host identification
    if env_vars["WT_SESSION"]:
        terminal_host = "Windows Terminal"
    elif env_vars["TERM_PROGRAM"]:
        terminal_host = f"{env_vars['TERM_PROGRAM']} Terminal"
    elif env_vars["ConEmuANSI"] == "ON":
        terminal_host = "ConEmu"
    elif is_windows:
        terminal_host = "PowerShell / ConHost"
    else:
        terminal_host = "POSIX Terminal"

    return {
        "sys_executable": sys.executable,
        "python_version": sys.version,
        "rich_version": rich_ver,
        "runtime_dependencies": deps,
        "terminal_host": terminal_host,
        "is_venv": is_venv,
        "virtual_env": env_vars["VIRTUAL_ENV"] or (sys.prefix if is_venv else None),
        "stdout_isatty": stdout_tty,
        "stderr_isatty": stderr_tty,
        "target_isatty": target_tty,
        "encoding": getattr(target_file, "encoding", "utf-8"),
        "terminal_width": cols,
        "terminal_height": lines,
        "color_system": resolved_color,
        "legacy_windows": (not vt_active) if is_windows else False,
        "vt_supported": vt_active,
        "env_vars": env_vars,
    }


def get_environment_info(file: Any = None) -> dict[str, Any]:
    """Alias for detect_terminal_capabilities()."""
    return detect_terminal_capabilities(file=file)


def print_terminal_diagnostics(console: Any = None) -> None:
    """Print complete terminal diagnostics and capability metadata (fulfills D3.1).

    Renders a responsive diagnostic panel in interactive terminals,
    or clean plain-text key-value output when redirected to pipes/files.
    """
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout
    caps = detect_terminal_capabilities(file=target_file)
    c = console or get_console(file=target_file)
    target_w = get_layout_width(c)

    deps_str = ", ".join(f"{k}={'✓' if v else '✗'}" for k, v in caps.get("runtime_dependencies", {}).items())

    diag_items = [
        ("Python Executable", caps["sys_executable"]),
        ("Python Version", caps["python_version"].split()[0]),
        ("Rich Version", caps["rich_version"] or "Unavailable"),
        ("Runtime Dependencies", deps_str),
        ("Terminal Host", caps.get("terminal_host", "Standard")),
        ("Environment", "Activated Virtual Environment" if caps["is_venv"] else "Global / Standard Python"),
        ("Virtual Environment Path", caps["virtual_env"] or "None (Global)"),
        ("stdout isatty / target isatty", f"{caps['stdout_isatty']} / {caps['target_isatty']}"),
        ("Terminal Dimensions", f"{caps['terminal_width']} cols × {caps['terminal_height']} lines"),
        ("Stream Encoding", str(caps["encoding"])),
        ("Color System", str(caps["color_system"])),
        ("Windows VT Processing", "Active (Win32 VT)" if caps["vt_supported"] else ("Disabled / Legacy" if sys.platform == "win32" else "N/A (POSIX)")),
        ("NO_COLOR Flag", "Set (Color Disabled)" if caps["env_vars"]["NO_COLOR"] is not None else "Not Set"),
        ("FORCE_COLOR Flag", caps["env_vars"]["FORCE_COLOR"] or "Not Set"),
        ("COLORTERM / TERM", f"{caps['env_vars']['COLORTERM'] or 'None'} / {caps['env_vars']['TERM'] or 'None'}"),
        ("Windows Terminal (WT)", "Active Session" if caps["env_vars"]["WT_SESSION"] else "Inactive / Standard"),
    ]

    is_interactive = is_stream_interactive(target_file) or bool(console and getattr(console, "is_terminal", False))

    if not is_interactive:
        print("\n--- SDAT Terminal & Environment Diagnostics ---", file=target_file)
        for k, v in diag_items:
            print(f"{k:30}: {v}", file=target_file)
        print("-" * 50 + "\n", file=target_file)
        return

    if c:
        try:
            from rich import box
            from rich.table import Table

            table_title = "[bold green]SDAT Terminal & Runtime Diagnostics[/bold green]"
            if target_w < 45:
                table_title = "[bold green]Terminal Diagnostics[/bold green]"

            if target_w < 60:
                table = Table(
                    title=table_title,
                    border_style="cyan",
                    box=box.ROUNDED,
                    width=target_w,
                    show_header=False,
                    expand=True,
                )
                table.add_column("Diagnostic", style="bold white")
                for k, v in diag_items:
                    table.add_row(f"[bold white]{k}:[/bold white]\n  [cyan]{v}[/cyan]")
            else:
                diag_w = 30 if target_w >= 75 else 22
                table = Table(
                    title=table_title,
                    border_style="cyan",
                    box=box.ROUNDED,
                    width=target_w,
                    expand=True,
                )
                table.add_column("Capability / Setting", style="bold white", width=diag_w)
                table.add_column("Detected Value", style="cyan")
                for k, v in diag_items:
                    table.add_row(k, str(v))

            c.print()
            c.print(table)
            c.print()
            return
        except Exception:
            pass

    print("\n--- SDAT Terminal & Environment Diagnostics ---")
    for k, v in diag_items:
        print(f"{k:30}: {v}")
    print("-" * 50 + "\n")


def is_stream_interactive(file: Any = None) -> bool:
    """Check if output stream is an interactive terminal rather than a redirected pipe/file.

    Honors FORCE_COLOR and TTY_INTERACTIVE overrides.
    """
    target_file = file or sys.stdout

    # FORCE_COLOR=1 requests full terminal styling even over pipes (e.g. less -R or CI)
    force_color_env = os.environ.get("FORCE_COLOR")
    if force_color_env not in (None, "", "0", "false", "no"):
        return True

    # TTY_INTERACTIVE override
    tty_interactive = os.environ.get("TTY_INTERACTIVE")
    if tty_interactive == "1":
        return True
    elif tty_interactive == "0":
        return False

    return bool(hasattr(target_file, "isatty") and target_file.isatty())


def reset_console() -> None:
    """Clear cached Console instance (used during configuration changes or testing)."""
    global _DEFAULT_CONSOLE
    _DEFAULT_CONSOLE = None


def get_console(
    file: Any = None,
    width: Optional[int] = None,
    force_terminal: Optional[bool] = None,
    color_system: Optional[str] = None,
    legacy_windows: Optional[bool] = None,
) -> Any:
    """Return a centralized, capability-aware Rich Console instance.

    Guarantees consistent initialization across all CLI modules and environments:
    - Respects NO_COLOR standard (https://no-color.org).
    - Respects FORCE_COLOR standard.
    - Honors redirected streams (isatty check) with clean un-styled fallback.
    - Enables Windows VT capabilities automatically.
    - Disables safe_box degradation so Unicode box drawing characters are preserved.
    """
    global _DEFAULT_CONSOLE

    is_custom = any(
        arg is not None
        for arg in (file, width, force_terminal, color_system, legacy_windows)
    )

    if not is_custom and _DEFAULT_CONSOLE is not None:
        # Verify the underlying stream is still current and open (handles pytest capsys / redirect_stdout)
        console_file = getattr(_DEFAULT_CONSOLE, "file", None)
        if console_file is sys.stdout and not getattr(console_file, "closed", False):
            return _DEFAULT_CONSOLE
        _DEFAULT_CONSOLE = None

    try:
        from rich.console import Console

        # Check NO_COLOR standard (https://no-color.org)
        no_color_env = os.environ.get("NO_COLOR")
        force_color_env = os.environ.get("FORCE_COLOR")

        resolved_no_color = False
        resolved_color_system = color_system

        if no_color_env is not None and no_color_env != "":
            resolved_no_color = True
            resolved_color_system = None
        elif force_color_env not in (None, "", "0", "false", "no"):
            if force_terminal is None:
                force_terminal = True
            if resolved_color_system is None:
                resolved_color_system = "standard"

        # Target stream and interactivity
        target_file = file or sys.stdout
        is_interactive = is_stream_interactive(target_file)

        # Windows legacy mode resolution
        resolved_legacy_windows = legacy_windows
        if resolved_legacy_windows is None and sys.platform == "win32":
            # Attempt VT enablement
            vt_ok = enable_windows_vt_support()
            modern_env = bool(
                os.environ.get("WT_SESSION")
                or os.environ.get("COLORTERM") in ("truecolor", "24bit")
                or os.environ.get("TERM_PROGRAM")
                or os.environ.get("ConEmuANSI") == "ON"
                or os.environ.get("ANSICON")
                or os.environ.get("TTY_COMPATIBLE") == "1"
                or force_color_env not in (None, "", "0", "false", "no")
            )
            if vt_ok or modern_env or force_terminal:
                resolved_legacy_windows = False

        console_kwargs: dict[str, Any] = {
            "file": target_file,
            "width": width,
            "no_color": resolved_no_color,
            "legacy_windows": resolved_legacy_windows,
            "safe_box": False,  # Preserve rounded corners (╭ ╮ ╰ ╯) without degrading to ASCII
        }

        if resolved_color_system is not None:
            console_kwargs["color_system"] = resolved_color_system
        if force_terminal is not None:
            console_kwargs["force_terminal"] = force_terminal
        elif not is_interactive and not force_color_env:
            console_kwargs["highlight"] = False

        console = Console(**console_kwargs)

        if not is_custom:
            _DEFAULT_CONSOLE = console
        return console

    except Exception:
        return None


def get_cell_width(text: str) -> int:
    """Calculate terminal-cell-aware display width of a string.

    Correctly handles multi-byte Unicode, Sanskrit combining marks (virama, matras),
    conjunct ligatures, and East Asian full-width characters.
    """
    try:
        from rich.cells import cell_len
        return cell_len(text)
    except Exception:
        # Fallback cell-width approximation using unicodedata
        # Category 'M' includes Mn (nonspacing mark), Mc (spacing combining mark), Me (enclosing mark)
        w = 0
        for ch in text:
            if unicodedata.category(ch).startswith("M") or unicodedata.combining(ch):
                continue
            east = unicodedata.east_asian_width(ch)
            if east in ("F", "W"):
                w += 2
            else:
                w += 1
        return w


def get_terminal_width(console: Any = None) -> int:
    """Derive actual available terminal column width safely."""
    if console is not None and hasattr(console, "width") and console.width is not None:
        try:
            return max(10, int(console.width))
        except (ValueError, TypeError):
            pass

    env_columns = os.environ.get("COLUMNS")
    if env_columns and env_columns.isdigit():
        return max(10, int(env_columns))

    try:
        cols = shutil.get_terminal_size((80, 24)).columns
        return max(10, cols)
    except Exception:
        return 80


def get_layout_width(console: Any = None, max_width: int = 88) -> int:
    """Calculate responsive panel/table width bounded to console dimensions.

    - Dynamically derived from available console width.
    - Strictly bounded to available console width so borders never overflow horizontally.
    - Clamped to max_width on wide screens to prevent over-stretching.
    """
    term_width = get_terminal_width(console)
    return min(term_width, max_width)


def strip_markup(text: str) -> str:
    """Strip Rich/ANSI markup tags for clean plain-text fallback."""
    return re.sub(r"\[/?[\w\s=#\.-]+\]", "", text)


def create_brand_banner(console: Any = None, version: Optional[str] = None) -> Any:
    """Create responsive NIRĪKṢĀ brand header panel.

    Adapts layout dynamically based on available console width:
    - Ultra-narrow (<32 cols): compact vertical title stack to prevent mid-token word wraps.
    - Narrow (<46 cols): stacks all title components and subtitle across separate lines.
    - Medium-narrow (<60 cols): stacks Sanskrit & English titles vertically with tight padding.
    - Standard/wide (>=60 cols): renders full unified title with balanced padding.
    - Outer border width is strictly bounded and aligned with configuration tables.
    """
    ver = version or __version__
    target_width = get_layout_width(console)

    if target_width < 32:
        # Ultra-compact layout for <32 cols
        banner_content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]\n"
            f"[bold white]तन्त्रविन्यास-निरीक्षा[/bold white]\n"
            f"[bright_blue]System Design Audit[/bright_blue]\n"
            f"Version [bold green]{ver}[/bold green]\n"
            f"[dim italic]By Subhadip Paul[/dim italic]"
        )
        pad = (0, 1)
    elif target_width < 46:
        # Ultra-narrow layout: stack subtitles to prevent mid-token wrapping
        banner_content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]\n"
            f"[bold white]तन्त्रविन्यास-निरीक्षा[/bold white]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue]\n"
            f"Version [bold green]{ver}[/bold green]\n"
            f"[dim italic]Developed by Subhadip Paul[/dim italic]"
        )
        pad = (0, 1)
    elif target_width < 60:
        # Responsive stacked layout for narrow terminals
        banner_content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]\n"
            f"[bold white]तन्त्रविन्यास-निरीक्षा[/bold white]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue] — Version [bold green]{ver}[/bold green]\n"
            f"[dim italic]Developed by Subhadip Paul[/dim italic]"
        )
        pad = (0, 1)
    else:
        # Standard balanced layout
        banner_content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]  [dim]•[/dim]  [bold white]तन्त्रविन्यास-निरीक्षा[/bold white]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue] — Version [bold green]{ver}[/bold green]\n"
            f"[dim italic]Developed by Subhadip Paul[/dim italic]"
        )
        pad = (0, 2) if target_width >= 75 else (0, 1)

    try:
        from rich import box
        from rich.panel import Panel
        return Panel(
            banner_content,
            border_style="cyan",
            box=box.ROUNDED,
            padding=pad,
            width=target_width,
            expand=True,
        )
    except Exception:
        return banner_content


def print_brand(console: Any = None, version: Optional[str] = None) -> None:
    """Print the NIRĪKṢĀ brand banner using Rich panel or clean plain-text fallback.

    When redirected to a pipe, file, or non-interactive stream without FORCE_COLOR,
    emits a clean plain-text banner without ANSI escapes or broken box frames.
    """
    ver = version or __version__
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout
    c = console or get_console(file=target_file)
    target_width = get_layout_width(c)

    is_interactive = is_stream_interactive(target_file) or bool(console and getattr(console, "is_terminal", False))

    if not is_interactive:
        # Clean plain-text fallback for non-interactive / redirected streams
        bar = "=" * min(target_width, 60)
        print(bar, file=target_file)
        print(f"निरीक्षा • तन्त्रविन्यास-निरीक्षा — Version {ver}", file=target_file)
        print("System Design Audit Tool — Production Architecture Auditor", file=target_file)
        print("Developed by Subhadip Paul", file=target_file)
        print(bar, file=target_file)
        return

    if c:
        try:
            banner = create_brand_banner(c, version=ver)
            c.print(banner)
            return
        except Exception:
            pass

    # Secondary plain-text fallback
    bar = "=" * min(target_width, 60)
    print(bar)
    print(f"निरीक्षा • तन्त्रविन्यास-निरीक्षा — Version {ver}")
    print("System Design Audit Tool — Production Architecture Auditor")
    print("Developed by Subhadip Paul")
    print(bar)


def create_config_table(
    items: list[tuple[str, str]],
    console: Any = None,
    title: str = "[bold green]SDAT Active Configuration (Sanitized)[/bold green]",
) -> Any:
    """Create responsive configuration table using aligned rounded box geometry.

    - Narrow terminals (<60 cols): stacks label/value pairs vertically so borders never break.
    - Standard/wide terminals (>=60 cols): renders clean 2-column table with aligned borders.
    - Border width and box style (box.ROUNDED) match the brand banner exactly.
    """
    target_width = get_layout_width(console)

    try:
        from rich import box
        from rich.table import Table

        # Adapt title length to fit within narrow enclosing panels (D3.3 item 4)
        resolved_title = title
        if "SDAT Active Configuration" in title:
            if target_width < 32:
                resolved_title = "[bold green]SDAT Config[/bold green]"
            elif target_width < 45:
                resolved_title = "[bold green]SDAT Configuration[/bold green]"

        if target_width < 60:
            # Stacked 1-column layout for narrow terminals
            table = Table(
                title=resolved_title,
                border_style="cyan",
                box=box.ROUNDED,
                width=target_width,
                show_header=False,
                expand=True,
            )
            table.add_column("Configuration", style="bold white")
            for k, v in items:
                table.add_row(f"[bold white]{k}:[/bold white]\n  [cyan]{v}[/cyan]")
            return table
        else:
            # 2-column layout for normal/wide terminals
            setting_w = 26 if target_width >= 75 else 20
            table = Table(
                title=resolved_title,
                border_style="cyan",
                box=box.ROUNDED,
                width=target_width,
                expand=True,
            )
            table.add_column("Setting", style="bold white", width=setting_w)
            table.add_column("Value", style="cyan")
            for k, v in items:
                table.add_row(k, v)
            return table

    except Exception:
        return None


def print_config_panel(
    items: list[tuple[str, str]],
    console: Any = None,
    title: str = "SDAT Active Configuration (Sanitized)",
) -> None:
    """Print configuration settings using responsive Table or clean plain-text fallback.

    When redirected to a pipe, file, or non-interactive stream without FORCE_COLOR,
    emits clean tab-separated key-value lines without broken box frames.
    """
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout
    c = console or get_console(file=target_file)

    is_interactive = is_stream_interactive(target_file) or bool(console and getattr(console, "is_terminal", False))

    if not is_interactive:
        # Clean plain-text fallback for redirected output
        print(f"\n--- {title} ---", file=target_file)
        for k, v in items:
            print(f"{k:26}: {v}", file=target_file)
        print("-" * 45 + "\n", file=target_file)
        return

    if c:
        try:
            table = create_config_table(items, c, title=f"[bold green]{title}[/bold green]")
            if table:
                c.print()
                c.print(table)
                c.print()
                return
        except Exception:
            pass

    # Secondary plain-text fallback
    print(f"\n--- {title} ---")
    for k, v in items:
        print(f"{k:26}: {v}")
    print("-" * 45 + "\n")


def render_config_panel(
    items: list[tuple[str, str]],
    console: Any = None,
) -> None:
    """Render configuration panel to console (convenience alias)."""
    print_config_panel(items, console=console)


def create_version_panel(console: Any = None, version: Optional[str] = None) -> Any:
    """Create responsive Version and Release status panel."""
    ver = version or __version__
    target_width = get_layout_width(console)

    if target_width < 45:
        content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]\n"
            f"[bold green]SDAT {ver}[/bold green]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue]\n"
            f"[dim]sdat-niriksha | {sys.platform}[/dim]\n"
            f"[dim italic]By Subhadip Paul[/dim italic]"
        )
    elif target_width < 65:
        # Stack lines for tighter terminals to avoid overflow
        content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]  [dim]•[/dim]  [bold green]SDAT {ver}[/bold green]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue]\n"
            f"[dim]Production Architecture Auditor[/dim]\n"
            f"[dim]Distribution: sdat-niriksha | Platform: {sys.platform}[/dim]\n"
            f"[dim italic]Developed by Subhadip Paul[/dim italic]"
        )
    else:
        content = (
            f"[bold cyan]निरीक्षा (NIRĪKṢĀ)[/bold cyan]  [dim]•[/dim]  [bold green]SDAT {ver}[/bold green]\n"
            f"[bright_blue]System Design Audit Tool[/bright_blue] — Production Architecture Auditor\n"
            f"[dim]Distribution: sdat-niriksha | Platform: {sys.platform}[/dim]\n"
            f"[dim italic]Developed by Subhadip Paul[/dim italic]"
        )
    pad = (0, 1) if target_width < 60 else (0, 2)

    try:
        from rich import box
        from rich.panel import Panel
        return Panel(
            content,
            title="[bold green]Release Status[/bold green]" if target_width >= 35 else "[bold green]Release[/bold green]",
            border_style="cyan",
            box=box.ROUNDED,
            padding=pad,
            width=target_width,
            expand=True,
        )
    except Exception:
        return f"SDAT {ver}"


def print_version(console: Any = None, version: Optional[str] = None) -> None:
    """Print SDAT version information.

    In interactive terminals: renders styled responsive release panel.
    When redirected or scripted: prints plain 'SDAT {version}' for pipeline parsers.
    """
    ver = version or __version__
    target_file = getattr(console, "file", sys.stdout) if console else sys.stdout

    if is_stream_interactive(target_file) and not os.environ.get("NO_COLOR"):
        c = console or get_console(file=target_file)
        if c:
            try:
                p = create_version_panel(c, version=ver)
                c.print(p)
                return
            except Exception:
                pass

    # Clean plain-text standard output
    print(f"SDAT {ver}", file=target_file)


def create_panel(
    text: str,
    title: str = "",
    border_style: str = "cyan",
    console: Any = None,
) -> Any:
    """Create a responsive generic Panel with bounded layout width and safe padding."""
    target_width = get_layout_width(console)
    pad = (0, 1) if target_width < 60 else (1, 2)

    try:
        from rich import box
        from rich.panel import Panel
        return Panel(
            text,
            title=title,
            border_style=border_style,
            box=box.ROUNDED,
            padding=pad,
            width=target_width,
            expand=True,
        )
    except Exception:
        return text
