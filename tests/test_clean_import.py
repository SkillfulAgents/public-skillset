"""New stress cases for the packaged CSV helper."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/clean-import/scripts/clean.py"


def invoke(folder: Path):
    assert SCRIPT.is_file()
    source = folder / "source.csv"
    before = source.read_bytes()
    result = subprocess.run(
        [
            sys.executable,
            SCRIPT,
            "source.csv",
            "ok.csv",
            "reject.csv",
            "--key",
            "id",
            "--date",
            "date",
        ],
        cwd=folder,
        capture_output=True,
        text=True,
    )
    assert before == source.read_bytes()
    return result


@pytest.mark.parametrize(
    "row",
    [
        '01,ab"c,2024-01-01',
        '01,"hi"bye,2024-01-01',
        "01,hi\x00there,2024-01-01",
        '01,"lost,2024-01-01',
    ],
)
def test_nonportable_csv_fails_without_outputs(tmp_path, row):
    (tmp_path / "source.csv").write_text("id,name,date\n" + row + "\n")
    result = invoke(tmp_path)
    assert result.returncode and "Traceback" not in result.stderr
    assert list(tmp_path.iterdir()) == [tmp_path / "source.csv"]


def test_long_values_and_late_collisions(tmp_path):
    first = ["00000", 'line\r\n"quoted",\n' + "Ω" * 150000, "2024-02-29"]
    with (tmp_path / "source.csv").open("w", newline="", encoding="utf-8-sig") as f:
        out = csv.writer(f)
        out.writerow(["id", "name", "date"])
        out.writerow(first)
        for i in range(1, 20001):
            out.writerow([f"{i:05}", '=""', "2024-01-01"])
        out.writerow(first)
        out.writerow(["00001", "collision", "2025-02-29"])
    result = invoke(tmp_path)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == dict(
        source_rows=20003, accepted=20000, duplicates=1, rejected=2
    )
    limit = csv.field_size_limit(1024 * 1024)
    try:
        with (tmp_path / "ok.csv").open(newline="") as f:
            rows = csv.reader(f)
            next(rows)
            assert next(rows) == first
            assert list(rows) == [
                [f"{i:05}", '=""', "2024-01-01"] for i in range(2, 20001)
            ]
        with (tmp_path / "reject.csv").open(newline="") as f:
            audit = list(csv.reader(f))[1:]
            assert [r[:2] for r in audit] == [
                ["2", "conflict"],
                ["20002", "duplicate"],
                ["20003", "conflict|invalid_date:date"],
            ]
            assert audit[1][2:] == first
    finally:
        csv.field_size_limit(limit)


def test_second_output_exists(tmp_path):
    (tmp_path / "source.csv").write_text("id,date\n01,2024-01-01\n")
    (tmp_path / "reject.csv").write_text("keep")
    assert invoke(tmp_path).returncode
    assert not (tmp_path / "ok.csv").exists()
    assert (tmp_path / "reject.csv").read_text() == "keep"
