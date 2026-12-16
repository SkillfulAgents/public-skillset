"""Record an offline, self-contained HTML walkthrough as a silent 1280x720 MP4."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

GAMUT_CORE = Path("/app/node_modules/playwright-core")
VIEWPORT = {"width": 1280, "height": 720}


def read_plan(path: Path) -> list[dict]:
    steps = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(steps, list) or not 1 <= len(steps) <= 60:
        raise ValueError("Invalid plan, expected 1–60 steps")
    for step in steps:
        if (
            not isinstance(step, dict)
            or "show" not in step
            or step.keys() - {"click", "show", "hold"}
            or any(
                not isinstance(step[k], str) or not step[k].strip()
                for k in ("click", "show")
                if k in step
            )
            or type(step.get("hold", 1)) not in (int, float)
            or not 0.25 <= step.get("hold", 1) <= 20
        ):
            raise ValueError(
                "Invalid plan, provide show and optional click and hold (0.25–20 seconds)"
            )
    return steps


def capture(html: str, steps: list[dict], scratch: Path) -> tuple[Path, float, float]:
    encoder = shutil.which("ffmpeg")
    if not encoder or not shutil.which("ffprobe"):
        raise ValueError("Install ffmpeg with libx264 and ffprobe before recording")
    browser_path = os.environ.get("AGENT_BROWSER_EXECUTABLE_PATH")
    if browser_path and GAMUT_CORE.is_dir() and Path(browser_path).is_file():
        with tempfile.TemporaryDirectory() as cache:
            run = subprocess.run(
                [
                    "node",
                    Path(__file__).with_name("capture.cjs"),
                    GAMUT_CORE,
                    browser_path,
                    Path(encoder).resolve(),
                    scratch,
                    cache,
                ],
                input=json.dumps({"html": html, "steps": steps, "viewport": VIEWPORT}),
                check=False,
                capture_output=True,
                text=True,
            )
            if run.returncode:
                raise ValueError(run.stderr.strip() or "Chromium recording failed")
            result = json.loads(run.stdout)
            return Path(result["clip"]), result["setup"], result["seconds"]

    try:
        from playwright.sync_api import Error
    except ImportError as exc:
        raise ValueError(
            "Use the Gamut browser runtime or install Python Playwright and run python -m playwright install chromium --only-shell"
        ) from exc
    try:
        return capture_python(html, steps, scratch)
    except Error as exc:
        raise ValueError(f"Playwright could not record the page: {exc}") from exc


def capture_python(
    html: str, steps: list[dict], scratch: Path
) -> tuple[Path, float, float]:
    from playwright.sync_api import Error, expect, sync_playwright

    with sync_playwright() as engine:
        browser = engine.chromium.launch()
        context = browser.new_context(
            viewport=VIEWPORT,
            offline=True,
            service_workers="block",
            accept_downloads=False,
            record_video_dir=scratch,
            record_video_size=VIEWPORT,
        )
        context.route("**/*", lambda route: route.abort())
        page = context.new_page()
        opened = time.monotonic()
        page.set_default_timeout(5000)
        try:
            page.set_content(html)
            page.evaluate("document.fonts.ready")
            # Let Chromium paint the opening scene before starting the action clock.
            page.evaluate(
                "new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
            )
            video = page.video
            start = time.monotonic()
            for index, step in enumerate(steps, 1):
                try:
                    if "click" in step:
                        page.locator(step["click"]).click()
                    proof = page.locator(step["show"])
                    expect(proof).to_be_visible()
                    expect(proof).to_be_in_viewport()
                    page.wait_for_timeout(step.get("hold", 1) * 1000)
                    if (
                        len(context.pages) != 1
                        or page.url.split("#")[0] != "about:blank"
                    ):
                        raise ValueError("Only single-page demos are supported")
                except (Error, AssertionError, ValueError) as exc:
                    raise ValueError(
                        f"step {index} ({step.get('click', '')} → {step['show']}): {exc}"
                    ) from exc
            duration = time.monotonic() - start
        finally:
            context.close()
            browser.close()
        return video.path(), start - opened, duration


def record(source: Path, plan: Path, output: Path) -> None:
    if output.suffix.lower() != ".mp4" or os.path.lexists(output):
        raise ValueError("Choose an unused .mp4 output path")
    steps = read_plan(plan)
    with tempfile.TemporaryDirectory(dir=output.parent.resolve()) as directory:
        scratch = Path(directory)
        clip, setup, seconds = capture(
            source.read_text(encoding="utf-8"), steps, scratch
        )
        tmp = scratch / "result.mp4"
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-xerror"]
        # Playwright can pad the last frame when the page closes. Seeking from
        # the end would replace part of the opening scene with that padding.
        subprocess.run(
            [
                *cmd,
                "-ss",
                str(setup),
                "-i",
                clip,
                "-t",
                str(seconds),
                "-an",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "17",
                "-movflags",
                "+faststart",
                tmp,
            ],
            check=True,
        )
        subprocess.run([*cmd, "-i", tmp, "-f", "null", "-"], check=True)
        info = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", tmp]
            )
        )
        (video,) = info["streams"]
        if (video["width"], video["height"]) != (1280, 720) or abs(
            float(video["duration"]) - seconds
        ) > 0.25:
            raise ValueError(
                "Recording dimensions or duration differ from the walkthrough"
            )
        os.link(tmp, output)
        print(
            json.dumps(
                {
                    "steps": len(steps),
                    "action_seconds": round(seconds, 2),
                    "decoded": True,
                }
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        record(args.html, args.plan, args.output)
    except (
        ValueError,
        ImportError,
        OSError,
        subprocess.CalledProcessError,
        AssertionError,
    ) as exc:
        parser.error(str(exc))
