"""New fixtures for the bundled offline evidence resolver."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/enrich-list/scripts/enrich.py"


@pytest.fixture
def helper():
    spec = importlib.util.spec_from_file_location("release_enrich", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_incremental_checkpoint_after_interruption(tmp_path, helper, monkeypatch):
    rows, facts, output, cache = [
        tmp_path / x for x in ("rows.csv", "facts.csv", "result.csv", "cache")
    ]
    rows.write_text(
        "row_id,entity,entity_id\n"
        + "".join(f"{i:05},ELM,{i % 500}\n" for i in range(5000))
    )
    header = "entity,entity_id,source,city\n"
    evidence = [f"Elm,{i},s{i},Town {i}\n" for i in range(499)]
    facts.write_text(header + "".join(evidence))
    output.write_text("previous")
    args = rows, facts, output, ["city"], cache
    original = helper.resolve
    count = 0

    def interrupt(*params):
        nonlocal count
        count += 1
        if count == 251:
            raise KeyboardInterrupt
        return original(*params)

    with monkeypatch.context() as ctx:
        ctx.setattr(helper, "resolve", interrupt)
        with pytest.raises(KeyboardInterrupt):
            helper.enrich(*args)
    assert output.read_text() == "previous"
    assert helper.enrich(*args)["cached_keys"] == 250
    facts.write_text(
        header + "".join(evidence[1:]) + "Elm,499,last,New\nElm,3,extra,Different\n"
    )
    result = helper.enrich(*args)
    assert result["resolved_keys"] == 3 and result["cached_keys"] == 497
    with output.open() as stream:
        out = list(csv.DictReader(stream))
    assert [r["row_id"] for r in out] == [f"{i:05}" for i in range(5000)]
    assert out[0]["city_status"] == "missing" and out[499]["city"] == "New"
    assert out[3]["city_status"] == "conflict"
    assert json.loads(out[3]["city_sources"]) == ["extra", "s3"]
    assert result["unresolved_rows"] == 20


def test_reordering_and_repeated_source_pages_are_cache_hits(tmp_path, helper):
    source, evidence, target, cache = [
        tmp_path / name for name in ("rows", "facts", "out", "cache")
    ]
    source.write_text("row_id,entity\n1,Orion\n")
    header = "entity,entity_id,source,city\n"
    a, b = "Orion,1,A,Boston\n", "Orion,1,B,Boston\n"
    evidence.write_text(header + a + b)
    args = source, evidence, target, ["city"], cache
    helper.enrich(*args)
    before = target.read_bytes()
    evidence.write_text(header + b + a + b)
    assert helper.enrich(*args)["cached_keys"] == 1
    assert target.read_bytes() == before
    evidence.write_text(header + b + a + "Orion,2,C,Boston\n")
    assert helper.enrich(*args)["cached_keys"] == 0
    with target.open() as f:
        assert next(csv.DictReader(f))["city_status"] == "ambiguous"


def test_whitespace_padded_field_cannot_hide_an_existing_column(tmp_path, helper):
    rows, facts, out = [tmp_path / x for x in ("rows", "facts", "out")]
    rows.write_text("row_id,entity,city\n01,A,x\n")
    facts.write_text("entity,entity_id,source,city \nA,1,ref,Boston\n")
    with pytest.raises(ValueError):
        helper.enrich(rows, facts, out, ["city "], None)
    assert not out.exists()


def test_portable_example_runs_twice(tmp_path):
    import subprocess
    import sys

    example = SCRIPT.parents[1] / "examples"
    command = [
        sys.executable,
        SCRIPT,
        example / "rows.csv",
        example / "facts.csv",
        "result.csv",
        "--fields",
        "city",
        "--cache",
        ".cache",
    ]
    first = json.loads(subprocess.check_output(command, cwd=tmp_path))
    result = tmp_path / "result.csv"
    original = result.read_bytes()
    second = json.loads(subprocess.check_output(command, cwd=tmp_path))
    assert first["resolved_keys"] == second["cached_keys"] == 4
    assert second["resolved_keys"] == 0 and result.read_bytes() == original
    with result.open() as f:
        rows = list(csv.DictReader(f))
    assert [(r["row_id"], r["city"], r["city_status"]) for r in rows] == [
        ("001", "", "ambiguous"),
        ("002", "Denver", "matched"),
        ("003", "", "conflict"),
        ("004", "", "missing"),
    ]
