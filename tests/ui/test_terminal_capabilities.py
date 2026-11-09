"""D3.2 & D3.5 — Terminal Capability Detection & NO_COLOR Standards Testing.

Tests:
- Compliance with NO_COLOR standard (https://no-color.org).
- FORCE_COLOR environment variable behavior.
- Stream redirection and clean plain-text fallback.
- Centralized console singleton lifecycle and reset_console().
- Unicode handling without broken ANSI escape sequences.
- detect_terminal_capabilities() and get_environment_info() diagnostics.
- enable_windows_vt_support() behavior.
- is_stream_interactive() resolution under TTY, redirection, and environment overrides.
"""

from io import StringIO

import pytest

from sdat.ui.console import (
    detect_terminal_capabilities,
    enable_windows_vt_support,
    get_console,
    get_layout_width,
    get_terminal_width,
    is_stream_interactive,
    print_brand,
    print_config_panel,
    print_terminal_diagnostics,
    print_version,
    reset_console,
    strip_markup,
)


@pytest.fixture(autouse=True)
def _clean_console_state(monkeypatch):
    """Ensure clean console singleton state before and after each test."""
    reset_console()
    yield
    reset_console()


def test_no_color_environment_variable(monkeypatch) -> None:
    """When NO_COLOR is set, console should completely disable ANSI colors."""
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    reset_console()

    sio = StringIO()
    c = get_console(file=sio, width=80)
    assert c is not None
    assert c.no_color is True

    c.print("[bold red]Critical Vulnerability[/bold red]")
    output = sio.getvalue()
    # No ANSI escape sequences should be present
    assert "\x1b[" not in output
    assert "Critical Vulnerability" in output


def test_force_color_environment_variable(monkeypatch) -> None:
    """When FORCE_COLOR is set, console forces terminal mode."""
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("FORCE_COLOR", "1")
    reset_console()

    sio = StringIO()
    c = get_console(file=sio, width=80)
    assert c is not None
    assert c.is_terminal is True


def test_redirected_stream_clean_output(monkeypatch) -> None:
    """When output is redirected to a non-interactive stream, output is clean plain text without box borders."""
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    reset_console()

    sio = StringIO()  # StringIO isatty() is False
    c = get_console(file=sio, width=80)
    assert c is not None

    print_brand(console=c, version="1.0.1")
    output = sio.getvalue()
    assert "NIRĪKṢĀ" in output or "निरीक्षा" in output
    assert "1.0.1" in output
    # Plain text fallback uses = bar and no unicode box drawing corners
    assert "=" in output
    assert "╭" not in output
    assert "│" not in output


def test_terminal_width_detection_hierarchy(monkeypatch) -> None:
    """Verify terminal width derivation respects console.width and COLUMNS env."""
    # 1. Console width takes precedence
    sio = StringIO()
    c = get_console(file=sio, width=72)
    assert get_terminal_width(c) == 72

    # 2. COLUMNS env var fallback
    monkeypatch.setenv("COLUMNS", "95")
    assert get_terminal_width(None) == 95

    # 3. Narrow terminal width detection
    monkeypatch.setenv("COLUMNS", "35")
    assert get_terminal_width(None) == 35

    # 4. Safe minimum floor for invalid/zero widths
    monkeypatch.setenv("COLUMNS", "5")
    assert get_terminal_width(None) == 10


def test_layout_width_clamping() -> None:
    """Verify layout width clamping logic."""
    sio = StringIO()
    # Narrow terminal: clamps to actual width
    c_narrow = get_console(file=sio, width=50)
    assert get_layout_width(c_narrow) == 50

    # Normal terminal: clamps to 80
    c_norm = get_console(file=sio, width=80)
    assert get_layout_width(c_norm) == 80

    # Ultra-wide terminal: clamped to max_width (88) to preserve balanced layout
    c_wide = get_console(file=sio, width=140)
    assert get_layout_width(c_wide) == 88


def test_plain_text_fallbacks_when_rich_fails(capsys) -> None:
    """Verify safe fallback to standard text output when rich cannot be used or stream redirected."""
    items = [("KeyA", "ValA"), ("KeyB", "ValB")]

    print_brand(console=None, version="1.0.1")
    captured = capsys.readouterr()
    assert "NIRĪKṢĀ" in captured.out or "निरीक्षा" in captured.out
    assert "1.0.1" in captured.out
    assert "╭" not in captured.out

    print_config_panel(items, console=None)
    captured = capsys.readouterr()
    assert "KeyA" in captured.out
    assert "ValA" in captured.out
    assert "╭" not in captured.out

    print_version(console=None, version="1.0.1")
    captured = capsys.readouterr()
    assert "SDAT 1.0.1" in captured.out


def test_strip_markup() -> None:
    """Verify markup stripping removes Rich tags while preserving content."""
    raw = "[bold cyan]निरीक्षा[/bold cyan] [dim](NIRĪKṢĀ)[/dim] — [green]v1.0.1[/green]"
    stripped = strip_markup(raw)
    assert stripped == "निरीक्षा (NIRĪKṢĀ) — v1.0.1"


def test_detect_terminal_capabilities() -> None:
    """Verify comprehensive diagnostic dictionary from detect_terminal_capabilities()."""
    caps = detect_terminal_capabilities()
    assert "sys_executable" in caps
    assert "python_version" in caps
    assert "rich_version" in caps
    assert "runtime_dependencies" in caps
    assert "rich" in caps["runtime_dependencies"]
    assert "terminal_host" in caps
    assert "is_venv" in caps
    assert "stdout_isatty" in caps
    assert "stderr_isatty" in caps
    assert "encoding" in caps
    assert "terminal_width" in caps
    assert "terminal_height" in caps
    assert "legacy_windows" in caps
    assert "vt_supported" in caps
    assert "env_vars" in caps
    assert isinstance(caps["env_vars"], dict)


def test_print_terminal_diagnostics() -> None:
    """Verify print_terminal_diagnostics emits clean output in both interactive and redirected modes."""
    # 1. Non-interactive (redirected) mode
    sio = StringIO()
    c = get_console(file=sio, width=80)
    print_terminal_diagnostics(console=c)
    out = sio.getvalue()
    assert "SDAT Terminal & Environment Diagnostics" in out
    assert "Python Executable" in out
    assert "Rich Version" in out
    assert "╭" not in out

    # 2. Interactive forced terminal mode
    sio_term = StringIO()
    c_term = get_console(file=sio_term, width=80, force_terminal=True)
    print_terminal_diagnostics(console=c_term)
    out_term = sio_term.getvalue()
    assert "SDAT Terminal & Runtime Diagnostics" in out_term
    assert "╭" in out_term


def test_is_stream_interactive(monkeypatch) -> None:
    """Verify stream interactivity resolution and environment overrides."""
    sio = StringIO()
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("TTY_INTERACTIVE", raising=False)
    assert is_stream_interactive(sio) is False

    monkeypatch.setenv("FORCE_COLOR", "1")
    assert is_stream_interactive(sio) is True

    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.setenv("TTY_INTERACTIVE", "1")
    assert is_stream_interactive(sio) is True

    monkeypatch.setenv("TTY_INTERACTIVE", "0")
    assert is_stream_interactive(sio) is False


def test_windows_vt_support_detection() -> None:
    """Verify enable_windows_vt_support returns boolean without crashing."""
    res = enable_windows_vt_support()
    assert isinstance(res, bool)
