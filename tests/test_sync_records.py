"""Dry runs against fictional exports with partially committed batches."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/sync-records/scripts/plan.py"
HEADER = "id,name,status\n"


def run(folder, path=None):
    assert SCRIPT.is_file()
    command = [
        sys.executable,
        SCRIPT,
        "source",
        "base",
        "destination",
        "--key",
        "id",
        "--fields",
        "name",
        "status",
    ]
    if path is not None:
        command += ["--output", path]
    return subprocess.run(command, cwd=folder, text=True, capture_output=True)


def test_large_interrupted_batch_replans_only_pending_writes(tmp_path):
    src = HEADER + "".join(f"{i:05},New,ok\n" for i in range(6000))
    before = HEADER + "".join(f"{i:05},Old,pending\n" for i in range(5000))
    (tmp_path / "source").write_text(src)
    (tmp_path / "base").write_text(before)
    (tmp_path / "destination").write_text(before)
    old = run(tmp_path)
    assert old.returncode == 0
    response = run(tmp_path, "private.json")
    assert response.returncode == 0, response.stderr
    plan = tmp_path / "private.json"
    assert json.loads(plan.read_text()) == json.loads(old.stdout)
    assert plan.stat().st_mode & 0o077 == 0
    assert len(response.stdout) < 220 and "New" not in response.stdout
    assert json.loads(response.stdout)["update"] == 5000
    assert json.loads(response.stdout)["insert"] == 1000
    # Half of the updates and 100 inserts actually succeeded. One row has
    # a partial update, one a concurrent edit, and one disappeared.
    (tmp_path / "destination").write_text(
        HEADER
        + "".join(f"{i:05},New,ok\n" for i in range(2500))
        + "02500,New,pending\n02501,Manual,pending\n"
        + "".join(f"{i:05},Old,pending\n" for i in range(2503, 5000))
        + "".join(f"{i:05},New,ok\n" for i in range(5000, 5100))
    )
    result = run(tmp_path, "private.json")
    assert result.returncode == 0
    p = json.loads(plan.read_text())
    assert len(p["insert"]) == 900 and len(p["update"]) == 2498
    assert [c["id"] for c in p["conflict"]] == ["02501", "02502"]
    assert p["update"][0] == {
        "id": "02500",
        "values": {"status": "ok"},
        "expected": {"status": "pending"},
    }
    assert len(p["unchanged"]) == 2600
    (tmp_path / "destination").write_text(src)
    assert run(tmp_path, "private.json").returncode == 0
    p = json.loads(plan.read_text())
    assert not p["insert"] and not p["update"] and len(p["unchanged"]) == 6000


@pytest.mark.parametrize("path", ["source", "base", "destination", "link"])
def test_no_snapshot_replacement(path, tmp_path):
    for name in ("source", "base", "destination"):
        (tmp_path / name).write_text(HEADER)
    (tmp_path / "link").symlink_to(tmp_path / "source")
    result = run(tmp_path, path)
    assert result.returncode != 0
    assert (tmp_path / path).read_text() == HEADER


def test_invalid_input_keeps_prior_private_plan(tmp_path):
    for name in ("source", "base", "destination"):
        (tmp_path / name).write_text(HEADER)
    (tmp_path / "plan").write_text("previous")
    (tmp_path / "source").write_text(HEADER + "v,x,y\nv,x,z\n")
    result = run(tmp_path, "plan")
    assert result.returncode != 0 and not result.stdout
    assert (tmp_path / "plan").read_text() == "previous"
