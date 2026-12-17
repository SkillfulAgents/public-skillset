"""Regression tests for minimal, out-of-place Markdown migrations."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = (
    Path(__file__).resolve().parents[1]
    / "skills/maintain-knowledge-base/scripts/refresh.py"
)


def setup_docs(root):
    (root / "docs/guide").mkdir(parents=True)
    (root / "docs/archive").mkdir()
    (root / "docs/guide/new.md").write_text("# Rules\n\nWait 5 days.\n")
    (root / "docs/archive/prev.md").write_text("Wait 5 days.\n")


def run(root, *extra, claim=True):
    args = [
        sys.executable,
        TOOL,
        "docs",
        "changes",
        "--exclude",
        "archive",
        "--move",
        "old.md",
        "guide/new.md",
    ]
    if claim:
        args += ["--claim", "Wait 5 days.", "Wait 7 days."]
    return subprocess.run([*args, *extra], cwd=root, text=True, capture_output=True)


def test_exact_claim_and_links(tmp_path):
    setup_docs(tmp_path)
    page = tmp_path / "docs/guide/topic.md"
    original = """---
Wait 5 days.
---
Wait 5 days.
Keep Wait 5 days.
> Wait 5 days.
[ok](../old.md?mode=view#faq) [x](https://x.invalid/old.md)
~~~text
Wait 5 days.
[old](../old.md)
~~~
`[old](../old.md)` [second](../old.md "Read")
"""
    page.write_bytes(b"\xef\xbb\xbf" + original.replace("\n", "\r\n").encode())
    before = page.read_bytes()
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert page.read_bytes() == before
    output = tmp_path / "changes"
    expected = (
        before.replace(b"---\r\nWait 5 days.\r\nKeep", b"---\r\nWait 7 days.\r\nKeep")
        .replace(b"../old.md?", b"new.md?")
        .replace(b'../old.md "', b'new.md "')
    )
    assert (output / "guide/topic.md").read_bytes() == expected
    assert sorted(str(p.relative_to(output)) for p in output.rglob("*.md")) == [
        "guide/new.md",
        "guide/topic.md",
    ]
    assert json.loads((output / "manifest.json").read_text()) == {
        "guide/new.md": {"claims": 1, "links": 0},
        "guide/topic.md": {"claims": 1, "links": 2},
    }
    assert run(tmp_path).returncode != 0


def test_noop_and_same_basename(tmp_path):
    setup_docs(tmp_path)
    (tmp_path / "docs/guide/other.md").write_text(
        "[other](old.md) ![image](../old.md)\n"
    )
    assert run(tmp_path, claim=False).returncode == 0
    assert json.loads((tmp_path / "changes/manifest.json").read_text()) == {}


@pytest.mark.parametrize(
    "extra",
    [
        ["--move", "other.md", "missing.md"],
        ["--move", "../outside.md", "guide/new.md"],
        ["--claim", "Wait 7 days.", "Wait 9 days."],
        ["--claim", "Wait 5 days.", "Wait 8 days."],
    ],
)
def test_refuse_bad_map(tmp_path, extra):
    setup_docs(tmp_path)
    assert run(tmp_path, *extra).returncode != 0
    assert not (tmp_path / "changes").exists()


def test_skip_outside_link(tmp_path):
    setup_docs(tmp_path)
    (tmp_path / "secret").write_text("Wait 5 days.")
    (tmp_path / "docs/redirect.md").symlink_to(tmp_path / "secret")
    assert run(tmp_path).returncode
    assert not (tmp_path / "changes").exists()


def test_nested_output_rejected(tmp_path):
    setup_docs(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            TOOL,
            "docs",
            "docs/changes",
            "--claim",
            "Wait 5 days.",
            "Wait 7 days.",
        ],
        cwd=tmp_path,
    )
    assert result.returncode
    assert not (tmp_path / "docs/changes").exists()


def test_encoded_paths_and_stable_second_pass(tmp_path):
    setup_docs(tmp_path)
    (tmp_path / "docs" / "rules and fees.md").write_text("# Fees\n")
    (tmp_path / "docs" / "guide" / "menu.md").write_text(
        "[more](../old%20rules.md#fees)\n"
    )
    move = ("--move", "old rules.md", "rules and fees.md")
    assert run(tmp_path, *move).returncode == 0
    changes = tmp_path / "changes"
    assert (
        changes / "guide/menu.md"
    ).read_text() == "[more](../rules%20and%20fees.md#fees)\n"
    for path in changes.rglob("*.md"):
        (tmp_path / "docs" / path.relative_to(changes)).write_bytes(path.read_bytes())
    changes.rename(tmp_path / "reviewed")
    assert run(tmp_path, *move).returncode == 0
    assert json.loads((changes / "manifest.json").read_text()) == {}


@pytest.mark.parametrize(
    "contents", ["---\ntitle: Ambiguous\n", "~~~md\nWait 5 days.\n"]
)
def test_unclosed_markup_discards_partial_bundle(tmp_path, contents):
    setup_docs(tmp_path)
    (tmp_path / "docs" / "z.md").write_text(contents)
    assert run(tmp_path).returncode != 0
    assert not (tmp_path / "changes").exists()
    assert (tmp_path / "docs/guide/new.md").read_text().endswith("Wait 5 days.\n")


def test_patch_roundtrip(tmp_path):
    setup_docs(tmp_path)
    page = tmp_path / "docs/guide/topic 2.md"
    old = b"Header\r\n[Docs](../old.md)\r\nWait 5 days."
    page.write_bytes(old)
    result = run(tmp_path, "--patch")
    assert result.returncode == 0, result.stderr
    assert page.read_bytes() == old
    subprocess.run(
        ["git", "apply", "-p1", "changes/update.patch"], cwd=tmp_path, check=True
    )
    assert page.read_bytes() == old.replace(b"../old.md", b"new.md").replace(
        b"5 days", b"7 days"
    )
    assert (tmp_path / "docs/guide/new.md").read_text() == "# Rules\n\nWait 7 days.\n"
