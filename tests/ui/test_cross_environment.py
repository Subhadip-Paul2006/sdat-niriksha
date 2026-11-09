"""D3.5 — Cross-Environment Acceptance Tests.

Tests execution across all 9 target environments & rendering modes:
1. Global Python -> Full supported styling.
2. Activated venv -> Same supported styling.
3. Fresh installed-wheel venv -> Same supported styling.
4. Source checkout -> Same supported styling.
5. Redirected output -> Clean plain-text fallback.
6. "NO_COLOR" enabled -> Respect disabled colour.
7. Supported Windows terminal -> Correct colour and Unicode.
8. Narrow terminal (50 cols) -> Responsive stacked layout.
9. Wide terminal (120 cols) -> Balanced layout (bounded to 88 cols).

Provides evidence showing detected environment and rendering mode in each test.
"""

import os
import subprocess
import sys
import zipfile
from pathlib import Path

from sdat.ui.console import detect_terminal_capabilities, get_cell_width

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def test_global_python_supported_styling() -> None:
    """Environment: Global Python | Expected: Full supported styling."""
    env = dict(os.environ)
    env.pop("NO_COLOR", None)
    env["FORCE_COLOR"] = "1"
    env["COLUMNS"] = "80"

    caps = detect_terminal_capabilities()
    print(
        f"\n[Evidence: Global Python] executable={sys.executable}, "
        f"is_venv={caps['is_venv']}, rich_ver={caps['rich_version']}"
    )

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    # Must contain brand, Unicode Sanskrit, and ANSI styling
    assert "निरीक्षा" in res.stdout or "NIRĪKṢĀ" in res.stdout
    assert "1.0.1" in res.stdout
    assert "SDAT Active Configuration" in res.stdout
    assert "╭" in res.stdout or "┌" in res.stdout  # Box border present
    assert "\x1b[" in res.stdout  # ANSI colors active with FORCE_COLOR


def test_activated_venv_supported_styling() -> None:
    """Environment: Activated venv | Expected: Same supported styling as global Python."""
    env = dict(os.environ)
    env.pop("NO_COLOR", None)
    env["FORCE_COLOR"] = "1"
    env["COLUMNS"] = "80"
    # Simulate an activated virtual environment
    env["VIRTUAL_ENV"] = str(REPO_ROOT / ".venv")

    print(f"\n[Evidence: Activated Venv] VIRTUAL_ENV={env['VIRTUAL_ENV']}, testing styled CLI")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "निरीक्षा" in res.stdout or "NIRĪKṢĀ" in res.stdout
    assert "1.0.1" in res.stdout
    assert "╭" in res.stdout or "┌" in res.stdout
    assert "\x1b[" in res.stdout


def test_fresh_virtual_environment_wheel_installation(tmp_path: Path) -> None:
    """Environment: Fresh installed-wheel venv | Expected: Same supported styling."""
    import shutil
    import venv

    # 1. Build a fresh isolated wheel in tmp_path (independent of pre-existing dist/ folder)
    src_dir = tmp_path / "src"
    shutil.copytree(
        REPO_ROOT,
        src_dir,
        ignore=shutil.ignore_patterns(
            ".git",
            ".venv",
            "__pycache__",
            "*.egg-info",
            "build",
            "dist",
            ".mypy_cache",
            ".pytest_cache",
            ".ruff_cache",
        ),
    )
    wheel_build_dir = tmp_path / "wheel_dist"
    wheel_build_dir.mkdir(parents=True, exist_ok=True)

    cmd_no_iso = [
        sys.executable,
        "-m",
        "build",
        "--wheel",
        "--no-isolation",
        "--outdir",
        str(wheel_build_dir),
        str(src_dir),
    ]
    build_proc = subprocess.run(cmd_no_iso, capture_output=True, text=True)
    if build_proc.returncode != 0:
        # Fallback to pip wheel if build frontend encounters local isolation quirks
        cmd_pip = [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--no-build-isolation",
            "-w",
            str(wheel_build_dir),
            str(src_dir),
        ]
        build_proc = subprocess.run(cmd_pip, capture_output=True, text=True)

    assert build_proc.returncode == 0, (
        f"Fresh wheel build failed with code {build_proc.returncode}:\n"
        f"STDOUT:\n{build_proc.stdout}\n"
        f"STDERR:\n{build_proc.stderr}"
    )

    wheels = list(wheel_build_dir.glob("sdat_niriksha-1.0.1-*.whl"))
    assert len(wheels) >= 1, f"Expected 1.0.1 wheel in {wheel_build_dir}, found: {wheels}"
    wheel_path = wheels[0]

    # 2. Verify Rich dependency is declared in wheel METADATA
    with zipfile.ZipFile(wheel_path) as z:
        metadata_names = [n for n in z.namelist() if "METADATA" in n]
        assert len(metadata_names) == 1
        metadata_content = z.read(metadata_names[0]).decode("utf-8")
        assert "Name: sdat-niriksha" in metadata_content
        assert "Version: 1.0.1" in metadata_content
        assert "Requires-Dist: rich>=13.0.0" in metadata_content

    # 3. Create fresh virtual environment in separate isolated temporary directory
    venv_dir = tmp_path / "wheel_venv"
    venv.create(venv_dir, system_site_packages=True, with_pip=True)

    venv_python = venv_dir / "Scripts" / "python.exe"
    if not venv_python.exists():
        venv_python = venv_dir / "bin" / "python"
    assert venv_python.exists(), f"Venv python binary not found at {venv_python}"

    # 4. Install wheel into the virtual environment
    pip_install_res = subprocess.run(
        [str(venv_python), "-m", "pip", "install", "--no-deps", str(wheel_path)],
        capture_output=True,
        text=True,
    )
    assert pip_install_res.returncode == 0, f"pip install failed:\n{pip_install_res.stderr}\n{pip_install_res.stdout}"

    print(f"\n[Evidence: Fresh Installed Wheel Venv] python={venv_python}, wheel={wheel_path.name}")

    # 5. Execute outside repository checkout: verify module path points to virtual environment's site-packages
    outside_workdir = tmp_path / "outside_workdir"
    outside_workdir.mkdir(parents=True, exist_ok=True)

    module_loc_res = subprocess.run(
        [str(venv_python), "-c", "import sdat; print(sdat.__file__)"],
        cwd=str(outside_workdir),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert module_loc_res.returncode == 0, f"Failed to import sdat from installed wheel:\n{module_loc_res.stderr}"
    installed_module_path = module_loc_res.stdout.strip().replace("\\", "/").lower()
    assert "site-packages" in installed_module_path, (
        f"Expected installed module path in site-packages, got: {installed_module_path}"
    )

    # 6. Run installed 'sdat version' outside repository checkout
    sdat_ver_res = subprocess.run(
        [str(venv_python), "-m", "sdat.cli", "version"],
        cwd=str(outside_workdir),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert sdat_ver_res.returncode == 0
    assert "1.0.1" in sdat_ver_res.stdout

    # 7. Run installed 'sdat config show' with styling enabled outside repository checkout
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"
    env["COLUMNS"] = "80"
    sdat_conf_res = subprocess.run(
        [str(venv_python), "-m", "sdat.cli", "config", "show"],
        cwd=str(outside_workdir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert sdat_conf_res.returncode == 0
    assert "SDAT Active Configuration" in sdat_conf_res.stdout
    assert "1.0.1" in sdat_conf_res.stdout
    assert "╭" in sdat_conf_res.stdout or "┌" in sdat_conf_res.stdout
    assert "निरीक्षा" in sdat_conf_res.stdout or "NIRĪKṢĀ" in sdat_conf_res.stdout

    # 8. Verify required resources are discoverable and loadable from installed wheel
    res_check = subprocess.run(
        [
            str(venv_python),
            "-c",
            "from sdat.resources import get_config_path, get_agent_map_path, get_rules_dir, get_concepts_dir; "
            "cfg = get_config_path(); assert cfg.is_file(), f'Config missing: {cfg}'; "
            "agent_map = get_agent_map_path(); assert agent_map.is_file(), f'Agent map missing: {agent_map}'; "
            "rules = get_rules_dir(); assert rules.is_dir(), f'Rules dir missing: {rules}'; "
            "concepts = get_concepts_dir(); assert concepts.is_dir(), f'Concepts dir missing: {concepts}'; "
            "print('All required runtime resources successfully loaded from installed wheel')",
        ],
        cwd=str(outside_workdir),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert res_check.returncode == 0, f"Installed wheel resource verification failed:\n{res_check.stderr}"


def test_source_checkout_execution() -> None:
    """Environment: Source checkout | Expected: Same supported styling."""
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"

    print(f"\n[Evidence: Source Checkout] root={REPO_ROOT}")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "1.0.1" in res.stdout
    assert "निरीक्षा" in res.stdout or "NIRĪKṢĀ" in res.stdout
    assert "╭" in res.stdout or "┌" in res.stdout


def test_config_diagnose_command() -> None:
    """Environment: Terminal capabilities diagnostic command (D3.1)."""
    env = dict(os.environ)
    env.pop("NO_COLOR", None)
    env["FORCE_COLOR"] = "1"
    env["COLUMNS"] = "80"

    print("\n[Evidence: Config Diagnose] testing 'sdat config diagnose'")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "diagnose"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "SDAT Terminal & Runtime Diagnostics" in res.stdout
    assert "Python Executable" in res.stdout
    assert "Rich Version" in res.stdout
    assert "╭" in res.stdout


def test_redirected_output_clean_fallback() -> None:
    """Environment: Redirected output | Expected: Clean plain-text fallback."""
    env = dict(os.environ)
    env.pop("FORCE_COLOR", None)
    env.pop("NO_COLOR", None)

    print("\n[Evidence: Redirected Output] Output captured to non-interactive pipe")

    # 1. Config show clean fallback
    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    # Clean output must use plain text bar separators (=) rather than box drawing corners (╭)
    assert "=" in res.stdout
    assert "--- SDAT Active Configuration (Sanitized) ---" in res.stdout
    assert "Workload Classification" in res.stdout
    assert "╭" not in res.stdout  # No decorative rounded box corners
    assert "\x1b[" not in res.stdout  # No raw ANSI color escapes

    # 2. Providers clean fallback
    res_p = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "providers"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res_p.returncode == 0
    assert "--- Supported AI Providers ---" in res_p.stdout
    assert "deterministic" in res_p.stdout
    assert "╭" not in res_p.stdout


def test_ultra_narrow_terminal_35_cols() -> None:
    """Environment: Ultra-narrow terminal (35 cols) | Expected: Unbroken continuous borders with both corners."""
    env = dict(os.environ)
    env["COLUMNS"] = "35"
    env["FORCE_COLOR"] = "1"

    print("\n[Evidence: Ultra-Narrow Terminal] COLUMNS=35")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    lines = [line_str for line_str in res.stdout.splitlines() if line_str.strip()]
    # Every boxed line must have left border and right border intact
    for line in lines:
        if line.startswith("╭"):
            assert line[-1] == "╮", f"Right top corner missing: {line}"
            assert get_cell_width(line) == 35, f"Width mismatch: {get_cell_width(line)} != 35"
        elif line.startswith("╰"):
            assert line[-1] == "╯", f"Right bottom corner missing: {line}"
            assert get_cell_width(line) == 35, f"Width mismatch: {get_cell_width(line)} != 35"
        elif line.startswith("│"):
            assert line[-1] == "│", f"Right vertical border missing: {line}"
            assert get_cell_width(line) == 35, f"Width mismatch: {get_cell_width(line)} != 35"


def test_no_color_subprocess_execution() -> None:
    """Environment: 'NO_COLOR' enabled | Expected: Respect disabled colour."""
    env = dict(os.environ)
    env["NO_COLOR"] = "1"
    env.pop("FORCE_COLOR", None)

    print("\n[Evidence: NO_COLOR Enabled] NO_COLOR=1 active")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "\x1b[" not in res.stdout
    assert "1.0.1" in res.stdout


def test_supported_windows_terminal_capabilities() -> None:
    """Environment: Supported Windows terminal | Expected: Correct colour and Unicode."""
    env = dict(os.environ)
    env["WT_SESSION"] = "1"
    env["COLORTERM"] = "truecolor"
    env["FORCE_COLOR"] = "1"
    env["COLUMNS"] = "80"

    print("\n[Evidence: Supported Windows Terminal] WT_SESSION=1, COLORTERM=truecolor")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "निरीक्षा" in res.stdout
    assert "तन्त्रविन्यास-निरीक्षा" in res.stdout
    assert "\x1b[" in res.stdout


def test_narrow_terminal_responsive_layout() -> None:
    """Environment: Narrow terminal (50 cols) | Expected: Responsive stacked layout."""
    env = dict(os.environ)
    env["COLUMNS"] = "50"
    env["FORCE_COLOR"] = "1"

    print("\n[Evidence: Narrow Terminal] COLUMNS=50")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    # At 50 cols, configuration table switches to stacked label/value layout
    assert "Workload Classification:" in res.stdout
    assert "backend-web" in res.stdout or "auto" in res.stdout


def test_wide_terminal_balanced_layout() -> None:
    """Environment: Wide terminal (120 cols) | Expected: Balanced layout bounded to 88 cols."""
    env = dict(os.environ)
    env["COLUMNS"] = "120"
    env["FORCE_COLOR"] = "1"

    print("\n[Evidence: Wide Terminal] COLUMNS=120, layout bounded to max 88 cols")

    res = subprocess.run(
        [sys.executable, "-m", "sdat.cli", "config", "show"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert res.returncode == 0
    assert "Workload Classification" in res.stdout
    # Top box border should not be 120 wide; it is bounded to max 88
    for line in res.stdout.splitlines():
        if line.startswith("╭"):
            cell_w = get_cell_width(line)
            assert cell_w <= 88, f"Wide layout over-stretched: {cell_w} > 88"
            break
