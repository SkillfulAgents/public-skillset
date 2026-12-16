"""Duration, signal and privacy checks on real encoded test clips."""

import array
import json
import subprocess
import sys
from itertools import pairwise
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/finish-video/scripts/finish.py"


def ffmpeg(*args):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-nostdin", *args])


def finish(tmp_path, *clips):
    result = tmp_path / "result.mp4"
    data = json.loads(
        subprocess.check_output(
            [sys.executable, SCRIPT, "--size", "160x120", "-o", result, *clips]
        )
    )
    assert data["decoded"]
    return result


def test_gaps_within_audio_track(tmp_path):
    source = tmp_path / "source.mkv"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "color=red:s=160x120:r=30:d=1",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=1000:duration=0.5:sample_rate=48000",
        # Shift the second half of the tone. FFmpeg 8.0.1 can leave the
        # stream continuous when aselect is used to drop packets instead.
        "-af",
        "asetpts='PTS+if(gte(T,0.25),0.5/TB,0)'",
        "-c:a",
        "pcm_s16le",
        source,
    )
    packets = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "packet=pts_time",
                "-of",
                "json",
                source,
            ]
        )
    )["packets"]
    times = [float(packet["pts_time"]) for packet in packets]
    assert any(
        0.2 < left < 0.3 and 0.7 < right < 0.8 for left, right in pairwise(times)
    ), "Expected a timestamp gap in the source audio"
    output = finish(tmp_path, source)
    samples = array.array(
        "h", ffmpeg("-i", output, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-")
    )
    assert max(abs(x) for x in samples[1000:3000]) > 1000
    assert max(abs(x) for x in samples[5000:8000]) < 12
    assert max(abs(x) for x in samples[12500:14500]) > 1000


def test_mixed_shapes_rates_and_repeated_inputs(tmp_path):
    silent = tmp_path / "silent.mov"
    sound = tmp_path / "sound.mkv"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "color=red:s=160x90:r=24:d=0.5",
        "-metadata",
        "title=private draft",
        silent,
    )
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "color=blue:s=90x160:r=60:d=0.5",
        "-f",
        "lavfi",
        "-i",
        "sine=duration=1:sample_rate=44100",
        sound,
    )
    output = finish(tmp_path, *[silent, sound] * 5)
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                output,
            ]
        )
    )
    assert "private draft" not in str(data)
    video, audio = data["streams"]
    assert video["nb_frames"] == "150"
    assert float(audio["duration"]) == pytest.approx(5, abs=0.03)
    frames = ffmpeg(
        "-i",
        output,
        "-vf",
        "fps=2,crop=4:4",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    )
    assert len(frames) == 480
    assert all(frames[i * 48 + (i % 2) * 2] > 225 for i in range(10))


def test_hdr_does_not_publish(tmp_path):
    hdr = tmp_path / "hdr.mp4"
    output = tmp_path / "result.mp4"
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "color=red:s=160x90:r=30:d=0.2",
        "-c:v",
        "libx264",
        "-x264-params",
        "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc",
        hdr,
    )
    p = subprocess.run(
        [sys.executable, SCRIPT, "-o", output, hdr], capture_output=True, check=False
    )
    assert p.returncode and b"HDR" in p.stderr and not output.exists()
