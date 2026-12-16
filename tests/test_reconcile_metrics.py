import json
import subprocess
import sys
from pathlib import Path

import pytest

HELPER = (
    Path(__file__).resolve().parents[1] / "skills/reconcile-metrics/scripts/rate.py"
)


def calculate(tmp_path, rows, *args):
    src = tmp_path / "data.csv"
    src.write_text("event_id,timestamp,success,eligible\n" + rows)
    return subprocess.run(
        [
            sys.executable,
            str(HELPER),
            str(src),
            "--zone",
            "Asia/Kathmandu",
            "--start",
            "2026-10-01",
            "--end",
            "2026-10-03",
            *args,
        ],
        capture_output=True,
        text=True,
    )


def test_eligibility_requires_a_decision(tmp_path):
    rows = "001,2026-09-30T18:15:00Z,0,0\n1,2026-09-30T18:15:00Z,1,1\n"
    ignored = calculate(tmp_path, rows)
    assert (
        ignored.returncode
        and "--eligible-column" in ignored.stderr
        and not ignored.stdout
    )
    chosen = calculate(tmp_path, rows, "--eligible-column", "eligible")
    assert json.loads(chosen.stdout)["total"]["rate"] == 1
    all_rows = calculate(tmp_path, rows, "--all-eligible")
    assert json.loads(all_rows.stdout)["total"]["rate"] == 0.5


def test_large_window_duplicate_offsets_and_missing_page(tmp_path):
    rows = "".join(f"{n:06d},2026-09-30T18:15:00Z,{n % 2},1\n" for n in range(20000))
    rows += "000001,2026-10-01T00:00:00+05:45,1,1\nprev,2026-09-30T18:14:59Z,1,1\nend,2026-10-02T18:15:00Z,0,1\n"
    args = [
        "--eligible-column",
        "eligible",
        "--expected-events",
        "20000",
        "--expected-rows",
        "20003",
    ]
    result = calculate(tmp_path, rows, *args)
    report = json.loads(result.stdout)
    assert report["reconciliation"] == dict(
        source_rows=20003, eligible=20000, duplicates=1, outside_window=2, ineligible=0
    )
    assert report["daily"][1]["rate"] is None and report["total"]["rate"] == 0.5
    missing = calculate(tmp_path, rows.split("end,")[0], *args)
    assert (
        missing.returncode
        and "row count mismatch" in missing.stderr
        and not missing.stdout
    )


@pytest.mark.parametrize("replacement", ["0,0", "1,1"])
def test_conflicts_before_filtering(tmp_path, replacement):
    result = calculate(
        tmp_path,
        "private,2026-10-01T00:00:00Z,0,1\nprivate,2026-10-01T00:00:00Z,"
        + replacement
        + "\n",
        "--eligible-column",
        "eligible",
    )
    assert (
        result.returncode
        and "conflict" in result.stderr
        and "private" not in result.stderr
        and not result.stdout
    )
