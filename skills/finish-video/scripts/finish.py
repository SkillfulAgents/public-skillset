"""Assemble SDR clips on a 30 fps timeline and publish only a verified MP4."""

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

LOCAL = [
    "-protocol_whitelist",
    "file",
    "-format_whitelist",
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm",
]
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]
FPS = 30
RATE = 48000


def probe(path: Path) -> list[dict]:
    if not path.is_file():
        raise ValueError("Expected a local video file")
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                *LOCAL,
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"]


def duration(path: Path, video: dict) -> float:
    if "duration" in video:
        return float(video["duration"])
    # WebM often reports only a container duration. A long audio tail must
    # not extend a clip, so measure the end of the video packets instead.
    packets = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            *LOCAL,
            "-select_streams",
            str(video["index"]),
            "-show_entries",
            "packet=pts_time,duration_time",
            "-of",
            "csv=p=0",
            str(path),
        ],
        text=True,
    )
    end = max(
        float(t) + float(d)
        for t, d, *_ in (r.split(",") for r in packets.splitlines() if r)
    )
    return end - float(video.get("start_time", 0))


def segment(path: Path, i: int, w: int, h: int) -> tuple[int, list[str]]:
    streams = probe(path)
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video" and not s["disposition"].get("attached_pic")
        ),
        None,
    )
    if not video:
        raise ValueError("Clip has no playable video")
    if video.get("color_transfer") in {"smpte2084", "arib-std-b67"}:
        raise ValueError("HDR needs an explicit tone-mapping decision")
    frames = round(duration(path, video) * FPS)
    if frames < 1:
        raise ValueError("Clip is shorter than one output frame")
    samples = frames * (RATE // FPS)
    # Use display aspect ratio (including non-square source pixels) before
    # normalizing SAR. Round down to even dimensions for chroma subsampling.
    v = (
        f"[{i}:{video['index']}]setpts=PTS-STARTPTS,fps={FPS},trim=end_frame={frames},"
        f"scale=w='min({w},max(2,trunc({h}*dar/2)*2))':h='min({h},max(2,trunc({w}/dar/2)*2))',"
        f"setsar=1,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p[v{i}]"
    )
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if audio:
        offset = round(
            (float(audio.get("start_time", 0)) - float(video.get("start_time", 0)))
            * RATE
        )
        a = (
            f"[{i}:{audio['index']}]aresample={RATE}:async=1:min_hard_comp=0.05,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"atrim=start_sample={max(0, -offset)},adelay={max(0, offset)}S:all=1,apad=whole_len={samples}"
        )
    else:
        a = f"anullsrc=r={RATE}:cl=stereo"
    return frames, [v, f"{a},atrim=end_sample={samples},asetpts=N/SR/TB[a{i}]"]


def verify(output: Path, w: int, h: int, frames: int) -> None:
    video, audio = probe(output)
    if (
        video["codec_name"],
        video["width"],
        video["height"],
        video["pix_fmt"],
        video["avg_frame_rate"],
        int(video["nb_frames"]),
    ) != ("h264", w, h, "yuv420p", "30/1", frames):
        raise ValueError("Unexpected output video format or frame count")
    if (audio["codec_name"], audio["sample_rate"], audio["channels"]) != (
        "aac",
        str(RATE),
        2,
    ):
        raise ValueError("Unexpected output audio format")
    if any(
        not math.isclose(float(s["duration"]), frames / FPS, abs_tol=1 / FPS)
        for s in (video, audio)
    ):
        raise ValueError("Output track duration differs from the planned timeline")
    subprocess.run(
        [*FFMPEG, *LOCAL, "-i", str(output), "-map", "0", "-f", "null", "-"], check=True
    )


def assemble(clips: list[Path], output: Path, size: str) -> None:
    if output.suffix.lower() != ".mp4" or os.path.lexists(output):
        raise ValueError("Choose an unused .mp4 output path")
    if not re.fullmatch(r"[0-9]{1,4}x[0-9]{1,4}", size):
        raise ValueError("Size must be WIDTHxHEIGHT")
    w, h = map(int, size.split("x"))
    if any(x < 2 or x % 2 for x in (w, h)):
        raise ValueError("Choose positive even dimensions")
    cmd = [*FFMPEG]
    filters = []
    frames = 0
    for i, path in enumerate(clips):
        path = path.resolve()
        n, chains = segment(path, i, w, h)
        cmd.extend([*LOCAL, "-i", str(path)])
        filters.extend(chains)
        frames += n
    pairs = "".join(f"[v{i}][a{i}]" for i in range(len(clips)))
    filters.append(f"{pairs}concat=n={len(clips)}:v=1:a=1[v][a]")
    with tempfile.TemporaryDirectory(dir=output.parent.resolve()) as scratch:
        tmp = Path(scratch) / "verified.mp4"
        subprocess.run(
            [
                *cmd,
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(tmp),
            ],
            check=True,
        )
        verify(tmp, w, h, frames)
        # Publish atomically without overwriting even a concurrent writer.
        os.link(tmp, output)
    print(
        json.dumps(
            dict(
                clips=len(clips),
                frames=frames,
                seconds=frames / FPS,
                size=size,
                decoded=True,
            )
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", nargs="+", type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("--size", default="1920x1080")
    args = parser.parse_args()
    try:
        assemble(args.clips, args.output, args.size)
    except subprocess.CalledProcessError:
        parser.error("Media probe, encode or decode failed")
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))
