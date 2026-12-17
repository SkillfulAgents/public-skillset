"""Exact replacements must respect locked text under mixed line boundaries."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/apply-revisions/scripts/revise.py"
)


def invoke(folder, source, edits, locks=()):
    original = folder / "in.md"
    original.write_bytes(source.encode())
    (folder / "plan.json").write_text(
        json.dumps(dict(locked_sections=locks, edits=edits))
    )
    assert SCRIPT.is_file()
    result = subprocess.run(
        [sys.executable, SCRIPT, "in.md", "plan.json", "out.md"],
        cwd=folder,
        capture_output=True,
        text=True,
    )
    assert original.read_bytes() == source.encode()
    return result


@pytest.mark.parametrize("separator", ["\u2028", "\v", "\u0085"])
def test_pseudo_heading_never_unlocks_text(tmp_path, separator):
    source = "# Protected\nStart" + separator + "# Fake\nSecret\n# Public\nHello"
    edits = [
        dict(id="a", old="Secret", new="Oops"),
        dict(id="b", old="Hello", new="Hi"),
    ]
    result = invoke(tmp_path, source, edits, ["Protected"])
    assert not result.returncode, result.stderr
    assert json.loads(result.stdout)["statuses"] == {"a": "locked", "b": "applied"}
    assert (tmp_path / "out.md").read_text() == source.replace("Hello", "Hi")


def test_edit_that_destroys_unique_resolution(tmp_path):
    result = invoke(
        tmp_path,
        "Blue. Yellow.",
        [
            dict(id="a", old="Blue.", new="Red."),
            dict(id="b", old="Yellow.", new="Red."),
        ],
    )
    assert result.returncode and not (tmp_path / "out.md").exists()


def test_many_scoped_edits_locked_nested_content_and_retry(tmp_path):
    source = "\ufeff# Proposal\r\n" + "".join(
        f"## Item {i}\r\nPending.\r\n" for i in range(600)
    )
    edits = [
        dict(
            id=str(i), section=f"Item {i}", old="Pending.", new="Reviewed and approved."
        )
        for i in range(600)
    ]
    locks = [f"Item {i}" for i in range(0, 600, 3)]
    result = invoke(tmp_path, source, edits, locks)
    assert result.returncode == 0, result.stderr
    expected = {str(i): ("applied" if i % 3 else "locked") for i in range(600)}
    assert json.loads(result.stdout)["statuses"] == expected
    out = (tmp_path / "out.md").read_bytes()
    assert (
        out
        == (
            "\ufeff# Proposal\r\n"
            + "".join(
                f"## Item {i}\r\n"
                + ("Reviewed and approved." if i % 3 else "Pending.")
                + "\r\n"
                for i in range(600)
            )
        ).encode()
    )
    retry = tmp_path / "retry"
    retry.mkdir()
    again = invoke(retry, out.decode(), edits, locks)
    assert again.returncode == 0 and (retry / "out.md").read_bytes() == out
    assert json.loads(again.stdout)["statuses"] == {
        str(i): ("already_satisfied" if i % 3 else "locked") for i in range(600)
    }
