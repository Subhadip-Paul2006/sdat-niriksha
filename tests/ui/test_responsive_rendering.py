"""D3.4 — Responsive Terminal UI & Border Architecture Testing Matrix.

Tests terminal rendering at simulated widths: 40, 50, 60, 80, 100, 120 columns across multiple heights.
Verifies:
- Continuous rounded box borders (╭ ╮ ╰ ╯ │ ─) without displacement or gaps.
- Aligned corners on banner panels and configuration tables.
- No horizontal overflow beyond specified terminal columns.
- Responsive layout adaptation (stacked rows on narrow screens, balanced two-column on wide screens).
- Bounded maximum layout width (clamped at 88 cols on wide terminals >=100 cols).
- Cell-aware Unicode display measurement for Devanagari and Sanskrit text.
"""

from io import StringIO
from typing import Any

import pytest
from rich.console import Console

from sdat.ui.console import (
    create_brand_banner,
    create_config_table,
    create_panel,
    create_version_panel,
    get_cell_width,
    strip_markup,
)

SAMPLE_CONFIG_ITEMS = [
    ("Workload Classification", "backend-web"),
    ("Max Concurrency Workers", "8"),
    ("Agent Timeout", "30.0s"),
    ("Active Scanners", "python, typescript, c_cpp, go, java, php, rust"),
    ("Foundation Agents", "F-01, F-02, F-03, F-04, F-05, F-06, F-07"),
    ("Domain Agents", "D-01, D-21, D-22, D-23"),
    ("AI Provider", "deterministic"),
    ("AI Model", "None"),
    ("AI Context Budget", "128000 tokens"),
    ("API Key Storage", "Environment / Process Memory Only (Never stored in file)"),
]

TEST_WIDTHS = [30, 35, 40, 50, 60, 80, 100, 120]
TEST_HEIGHTS = [20, 24, 40]


def _render_to_string(renderable: Any, width: int, height: int = 24) -> str:
    """Helper to render Rich objects into a clean plain-text string buffer."""
    sio = StringIO()
    c = Console(
        file=sio,
        width=width,
        height=height,
        color_system=None,
        legacy_windows=False,
        force_terminal=True,
    )
    c.print(renderable)
    return sio.getvalue()


@pytest.mark.parametrize("width", TEST_WIDTHS)
def test_brand_banner_responsive_widths(width: int) -> None:
    """Test NIRĪKṢĀ brand banner renders continuous, aligned borders at all target widths."""
    sio = StringIO()
    c = Console(file=sio, width=width, color_system=None, legacy_windows=False, force_terminal=True)
    banner = create_brand_banner(c, version="1.0.1")
    c.print(banner)

    output = sio.getvalue()
    lines = [line for line in output.splitlines() if line.strip()]
    assert len(lines) >= 4, f"Expected at least 4 lines in banner for width {width}"

    expected_width = min(width, 88)

    # 1. Top border check
    top_line = lines[0]
    assert top_line[0] in ("╭", "┌", "+"), f"Missing top-left corner at width {width}: {top_line}"
    assert top_line[-1] in ("╮", "┐", "+"), f"Missing top-right corner at width {width}: {top_line}"
    assert get_cell_width(top_line) == expected_width, (
        f"Top border cell width mismatch: {get_cell_width(top_line)} != {expected_width}"
    )

    # 2. Bottom border check
    bottom_line = lines[-1]
    assert bottom_line[0] in ("╰", "└", "+"), f"Missing bottom-left corner at width {width}: {bottom_line}"
    assert bottom_line[-1] in ("╯", "┘", "+"), f"Missing bottom-right corner at width {width}: {bottom_line}"
    assert get_cell_width(bottom_line) == expected_width, (
        f"Bottom border cell width mismatch: {get_cell_width(bottom_line)} != {expected_width}"
    )

    # 3. Content lines check: every line starts with left border and ends with right border
    for idx, line in enumerate(lines[1:-1], start=1):
        assert line[0] in ("│", "|"), f"Missing left border on line {idx} at width {width}: {line}"
        assert line[-1] in ("│", "|"), f"Missing right border on line {idx} at width {width}: {line}"
        # No horizontal overflow
        assert get_cell_width(line) <= width, (
            f"Horizontal overflow on line {idx}: cell_len={get_cell_width(line)} > {width}"
        )

    # 4. Content assertions
    plain = strip_markup(output)
    assert "निरीक्षा" in plain
    assert "NIRĪKṢĀ" in plain
    assert "1.0.1" in plain
    assert "Subhadip Paul" in plain


@pytest.mark.parametrize("width", TEST_WIDTHS)
def test_config_table_responsive_layout(width: int) -> None:
    """Test configuration panel adapts cleanly across widths with matching dimensions."""
    sio = StringIO()
    c = Console(file=sio, width=width, color_system=None, legacy_windows=False, force_terminal=True)
    table = create_config_table(SAMPLE_CONFIG_ITEMS, console=c)
    assert table is not None
    c.print(table)

    output = sio.getvalue()
    lines = [line for line in output.splitlines() if line.strip()]
    assert len(lines) > 5

    # In narrow terminals (<60), layout switches to stacked label/value pairs
    if width < 60:
        # Stacked layout should preserve all key names and values cleanly
        assert "Workload Classification:" in output
        assert "backend-web" in output
        assert "API Key Storage:" in output
    else:
        # 2-column layout (allows multi-line column wrapping at tighter widths)
        assert "Workload" in output and "Classification" in output
        assert "backend-web" in output

    # Check that no line overflows the simulated terminal width
    for idx, line in enumerate(lines):
        cell_w = get_cell_width(line)
        assert cell_w <= width, f"Table line {idx} overflow: {cell_w} > {width}"


@pytest.mark.parametrize("width", TEST_WIDTHS)
def test_banner_and_table_alignment_consistency(width: int) -> None:
    """Verify that NIRĪKṢĀ brand banner and configuration table share identical layout width and rounded box corners."""
    sio = StringIO()
    c = Console(file=sio, width=width, color_system=None, legacy_windows=False, force_terminal=True)

    banner = create_brand_banner(c, version="1.0.1")
    table = create_config_table(SAMPLE_CONFIG_ITEMS, console=c)

    c.print(banner)
    c.print(table)

    output = sio.getvalue()
    lines = [line for line in output.splitlines() if line.strip()]

    # First line is banner top border
    banner_top = lines[0]
    # Locate table top border
    table_top = None
    for line in lines[1:]:
        if line.startswith(("╭", "┌", "┏", "+")):
            table_top = line
            break

    assert table_top is not None, "Could not locate configuration table top border"

    banner_w = get_cell_width(banner_top)
    table_w = get_cell_width(table_top)
    expected_w = min(width, 88)

    assert banner_w == expected_w, f"Banner width {banner_w} != {expected_w} at terminal {width}"
    assert table_w == expected_w, f"Table width {table_w} != {expected_w} at terminal {width}"
    assert banner_w == table_w, (
        f"Banner ({banner_w}) and Table ({table_w}) widths must align at width {width}"
    )


@pytest.mark.parametrize("height", TEST_HEIGHTS)
def test_multiple_heights_rendering(height: int) -> None:
    """Verify rendering stability across different vertical terminal heights."""
    sio = StringIO()
    c = Console(file=sio, width=80, height=height, color_system=None, legacy_windows=False)
    banner = create_brand_banner(c)
    c.print(banner)
    assert len(sio.getvalue()) > 0


def test_unicode_cell_width_accuracy() -> None:
    """Verify Sanskrit conjunct and combining mark width measurements."""
    # Combining vowels take 0 additional cells
    assert get_cell_width("नि") == 1
    assert get_cell_width("री") == 1
    # Full Devanagari words
    assert get_cell_width("निरीक्षा") == 4
    # Romanized diacritics
    assert get_cell_width("NIRĪKṢĀ") == 7
    # Full title string: 4 (निरीक्षा) + 1 (space) + 1 ('(') + 7 (NIRĪKṢĀ) + 1 (')') = 14
    assert get_cell_width("निरीक्षा (NIRĪKṢĀ)") == 14

    # Test fallback calculation when rich is not available
    import unicodedata
    s = "निरीक्षा"
    fb_w = sum(2 if unicodedata.east_asian_width(ch) in ("F", "W") else 1 for ch in s if not (unicodedata.category(ch).startswith("M") or unicodedata.combining(ch)))
    assert fb_w == 4


def test_version_panel_rendering() -> None:
    """Verify version release panel renders properly bounded."""
    sio = StringIO()
    c = Console(file=sio, width=80, color_system=None, legacy_windows=False)
    p = create_version_panel(c, version="1.0.1")
    c.print(p)

    out = sio.getvalue()
    assert "1.0.1" in out
    assert "sdat-niriksha" in out
    assert "Subhadip Paul" in out


def test_generic_panel_responsive() -> None:
    """Verify generic create_panel scales dynamically to terminal dimensions."""
    for w in [40, 50, 80, 120]:
        sio = StringIO()
        c = Console(file=sio, width=w, color_system=None, legacy_windows=False)
        p = create_panel("Test message", title="Notice", console=c)
        c.print(p)
        top = sio.getvalue().splitlines()[0]
        assert get_cell_width(top) == min(w, 88)
