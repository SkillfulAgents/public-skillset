import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "skills"


def cli(tmp_path, slug, *args, ok=True):
    path = ROOT / slug / "scripts/run.py"
    assert path.is_file()
    p = subprocess.run(
        [sys.executable, path, *args], cwd=tmp_path, text=True, capture_output=True
    )
    if ok:
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)
    assert p.returncode != 0 and not p.stdout and "Traceback" not in p.stderr


def test_changes(tmp_path):
    (tmp_path / "old").write_text("id,price,clock\n01,0,1\n1,9,2\n3,4,3\n")
    f = tmp_path / "new"
    f.write_text("id,price,clock\n3,4,4\n01,,5\n5,2,1\n")
    args = ["old", "new", "--fields", "price"]
    report = cli(tmp_path, "monitor-changes", *args)
    assert (
        report["added"] == ["5"]
        and report["unconfirmed"] == ["1"]
        and report["removed"] == []
    )
    assert report["changes"] == {"01": {"price": ["0", ""]}}
    assert cli(tmp_path, "monitor-changes", *args, "--complete")["removed"] == ["1"]
    f.write_text(f.read_text() + "5,3,7\n")
    cli(tmp_path, "monitor-changes", *args, ok=False)


def test_merge(tmp_path):
    (tmp_path / "list").write_text(
        "id,email,name,link,suppressed\n1,A@x,A,/a,0\n2,a@x,A,/b,1\n3,B@x,B,/c,0\n4,c@x,C,/c,0\n5,d@x,D,/d,0\n5,d@x,D,/d,0\n6,e@x,E,,0\n7,z@x,F,/z,0\n7,f@x,F,/g,0\n"
    )
    f = tmp_path / "template"
    f.write_text("Hi {name}: {link}")
    result = cli(tmp_path, "prepare-mail-merge", "list", "template")
    assert result["drafts"] == [dict(id="5", email="d@x", body="Hi D: /d")]
    assert set(result["holds"]) == set("123467")
    for bad in ["{name.__class__}", "{email} {link}", "{name[0]}", "{name!r}"]:
        f.write_text(bad)
        cli(tmp_path, "prepare-mail-merge", "list", "template", ok=False)


def test_snapshot_table(tmp_path):
    (tmp_path / "b").write_text("ID\tQty\n03\t4\n02\t0\n")
    (tmp_path / "a").write_text("ID\tQty\n01\t3\n02\t\n")
    proc = subprocess.run(
        [
            sys.executable,
            ROOT / "monitor-changes/scripts/run.py",
            "b",
            "a",
            "--key",
            "ID",
            "--fields",
            "Qty",
            "--tsv",
            "--csv",
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == [
        "ID,field,old,new",
        "01,added,,",
        "02,Qty,0,",
        "03,unconfirmed,,",
    ]


def test_verified_mail_mapping_and_drift(tmp_path):
    f = tmp_path / "list"
    template = tmp_path / "draft"
    template.write_text("{name} {link}")
    header = "ref,display,address,claim,consent,segment\n"
    f.write_text(header + "01,A,A@x,/a,yes,X\n02,B,B@x,/b,no,Y\n")
    args = [
        "list",
        "draft",
        "--columns",
        "ref",
        "address",
        "display",
        "claim",
        "consent",
        "--flags",
        "yes",
        "no",
    ]
    result = cli(tmp_path, "prepare-mail-merge", *args)
    assert [d["id"] for d in result["drafts"]] == ["01"]
    assert result["holds"] == {"02": "suppressed"}
    for bad in [args[:-1] + ["yes"], args[:4] + ["ref"] + args[5:], args[:-3]]:
        cli(tmp_path, "prepare-mail-merge", *bad, ok=False)
    for old, new in [
        ("yes", "unknown"),
        ("consent", "renamed"),
        ("segment", "consent"),
    ]:
        f.write_text(
            header.replace(old, new)
            + f"01,A,A@x,/a,{'unknown' if old == 'yes' else 'yes'},X\n"
        )
        cli(tmp_path, "prepare-mail-merge", *args, ok=False)
