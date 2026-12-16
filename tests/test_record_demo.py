"""Use the bundled Playwright browser against a local fictional fixture only."""

import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/record-demo/scripts/record.py"


def has_gamut_browser():
    return (
        bool(os.environ.get("AGENT_BROWSER_EXECUTABLE_PATH"))
        and Path("/app/node_modules/playwright-core").is_dir()
    )


def require_browser_runtime():
    if not has_gamut_browser():
        pytest.importorskip("playwright")


CLICK_PAGE = """<body style="background:red">
<button onclick="setTimeout(() => {document.body.style.background='blue';document.querySelector('output').hidden=false}, 150)">Confirm</button>
<output hidden>Saved</output>"""
CLICK_PLAN = [
    {"show": "button", "hold": 0.8},
    {"click": "button", "show": "output", "hold": 0.9},
]


def record(tmp_path, plan):
    page = tmp_path / "fixture.html"
    page.write_text(CLICK_PAGE)
    scene = tmp_path / "plan.json"
    scene.write_text(json.dumps(plan))
    return subprocess.run(
        [sys.executable, SCRIPT, page, scene, "-o", tmp_path / "result.mp4"],
        text=True,
        check=False,
        capture_output=True,
        timeout=30,
    )


def test_record_actual_click_and_delayed_result(tmp_path):
    require_browser_runtime()
    result = record(tmp_path, CLICK_PLAN)
    assert result.returncode == 0, result.stderr
    check_scene_timing(tmp_path / "result.mp4")


def check_scene_timing(out):
    # A video can have the right total duration while missing most of the opening.
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            out,
            "-vf",
            "fps=10,crop=4:4",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    # Sample one center pixel per frame, allowing one frame of timing jitter.
    red, blue = raw[0::48], raw[2::48]
    assert len(red) >= 17
    assert min(red[:7]) > 220 and max(blue[:7]) < 35
    assert min(blue[-8:]) > 220 and max(red[-8:]) < 35


@pytest.mark.parametrize(
    "plan",
    [[], [{"show": "body", "hold": -1}], [{"show": "body", "javascript": "fake"}]],
)
def test_invalid_plan_rejected_without_capture(tmp_path, plan):
    result = record(tmp_path, plan)
    assert (
        result.returncode
        and "Invalid plan" in result.stderr
        and not (tmp_path / "result.mp4").exists()
    )


def test_no_clobber(tmp_path):
    out = tmp_path / "result.mp4"
    out.write_bytes(b"original")
    result = record(tmp_path, [{"show": "body"}])
    assert (
        result.returncode
        and "unused" in result.stderr
        and out.read_bytes() == b"original"
    )


def test_missing_proof_never_publishes(tmp_path):
    require_browser_runtime()
    result = record(tmp_path, [{"show": "#missing", "hold": 0.5}])
    assert (
        result.returncode
        and "#missing" in result.stderr
        and not (tmp_path / "result.mp4").exists()
    )


def test_missing_browser_dependency(tmp_path):
    page = tmp_path / "demo.html"
    page.write_text("<button>Next</button>")
    plan = tmp_path / "plan.json"
    plan.write_text('[{"show":"button"}]')
    result = subprocess.run(
        [sys.executable, "-S", SCRIPT, page, plan, "-o", tmp_path / "demo.mp4"],
        env={"PATH": os.environ["PATH"]},
        text=True,
        check=False,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode and "playwright install" in result.stderr
    assert "Traceback" not in result.stderr and not (tmp_path / "demo.mp4").exists()


def test_missing_encoder_fails_before_launch(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    result = record(tmp_path, [{"show": "button"}])
    assert result.returncode and "ffmpeg" in result.stderr.lower()
    assert "Traceback" not in result.stderr and not (tmp_path / "result.mp4").exists()


def test_missing_click_reports_step(tmp_path):
    result = record(tmp_path, [{"click": "#gone", "show": "output"}])
    assert result.returncode and "#gone" in result.stderr and "step 1" in result.stderr
    assert "Traceback" not in result.stderr and not (tmp_path / "result.mp4").exists()


def test_bundled_node_capture(tmp_path, monkeypatch):
    """Use the agent image directly or borrow the Node driver from Python Playwright in CI."""
    capture = runpy.run_path(str(SCRIPT))["record"]
    if not has_gamut_browser():
        playwright = pytest.importorskip("playwright")
        from playwright.sync_api import sync_playwright

        with sync_playwright() as engine:
            browser = Path(engine.chromium.executable_path)
        install = next(p for p in browser.parents if p.name.startswith("chromium-"))
        shell = install.with_name(
            install.name.replace("chromium-", "chromium_headless_shell-")
        )
        binary = next(shell.rglob("chrome-headless-shell"))
        monkeypatch.setenv("AGENT_BROWSER_EXECUTABLE_PATH", str(binary))
        driver = Path(playwright.__file__).parent / "driver"
        monkeypatch.setenv("PATH", str(driver) + os.pathsep + os.environ["PATH"])
        monkeypatch.setitem(capture.__globals__, "GAMUT_CORE", driver / "package")
    page = tmp_path / "demo.html"
    # Include a slow render so keeping the first N seconds would also fail.
    page.write_text(
        "<script>const until = performance.now() + 500; while (performance.now() < until) {}</script>"
        + CLICK_PAGE
    )
    plan = tmp_path / "steps.json"
    plan.write_text(json.dumps(CLICK_PLAN))
    out = tmp_path / "clip.mp4"
    capture(page, plan, out)
    check_scene_timing(out)


def test_packaged_dashboard(tmp_path):
    require_browser_runtime()
    output = tmp_path / "tickets.mp4"
    run = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "examples/dashboard.html",
            "examples/steps.json",
            "-o",
            output,
        ],
        cwd=SCRIPT.parents[1],
        check=False,
        capture_output=True,
        text=True,
        timeout=35,
    )
    assert run.returncode == 0, run.stderr
    assert output.is_file() and json.loads(run.stdout)["steps"] == 3
