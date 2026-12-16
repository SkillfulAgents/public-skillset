"""Match named rows to local, attributed evidence without dropping ambiguous rows."""

import argparse
import csv
import hashlib
import json
import os
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO

Row = dict[str, str]


def read_csv(path: Path, required: set[str]) -> tuple[list[str], list[Row]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        names = next(reader, [])
        if (
            not required.issubset(names)
            or len(set(names)) != len(names)
            or any(not n or n != n.strip() for n in names)
        ):
            raise ValueError("Missing, duplicate or invalid CSV header")
        rows = []
        for values in reader:
            if len(values) != len(names):
                raise ValueError(f"Invalid column count near line {reader.line_num}")
            record = dict(zip(names, values, strict=True))
            if any(not record[col].strip() for col in required):
                raise ValueError(f"Empty key or source near line {reader.line_num}")
            rows.append(record)
    return names, rows


@contextmanager
def atomic_output(target: Path) -> Iterator[TextIO]:
    with tempfile.NamedTemporaryFile(
        mode="w", dir=target.parent, encoding="utf-8", newline="", delete=False
    ) as stream:
        temp = Path(stream.name)
        try:
            yield stream
            stream.close()
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)


def name_key(value: str) -> str:
    return " ".join(value.casefold().split())


def resolve(facts: list[Row], fields: list[str]) -> Row:
    ids = {r["entity_id"] for r in facts}
    result = {"matched_entity_id": next(iter(ids)) if len(ids) == 1 else ""}
    for field in fields:
        claims = {r[field] for r in facts if r[field]}
        # Even equal field values do not resolve an identity collision.
        if len(ids) > 1:
            status = "ambiguous"
        elif not claims:
            status = "missing"
        elif len(claims) > 1:
            status = "conflict"
        else:
            status = "matched"
        result[field] = next(iter(claims)) if status == "matched" else ""
        result[field + "_status"] = status
        result[field + "_sources"] = json.dumps(
            sorted({r["source"] for r in facts if r[field]}), ensure_ascii=False
        )
    return result


def digest(data: object) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def enrich(
    source: Path, evidence: Path, target: Path, fields: list[str], cache: Path | None
) -> dict:
    if target.resolve() in (source.resolve(), evidence.resolve()):
        raise ValueError("Use a separate output path")
    headers, rows = read_csv(source, {"row_id", "entity"})
    extra = ["matched_entity_id"] + [
        f + part for f in fields for part in ("", "_status", "_sources")
    ]
    if (
        len(set(extra)) != len(extra)
        or set(headers) & set(extra)
        or set(fields) & {"entity_id", "source", "entity", "row_id"}
    ):
        raise ValueError(
            "Output field names must be distinct from input and key columns"
        )
    if len({r["row_id"].strip() for r in rows}) != len(rows):
        raise ValueError("Duplicate row_id")
    fact_headers, facts = read_csv(evidence, {"entity", "entity_id", "source"})
    if not set(fields).issubset(fact_headers):
        raise ValueError("Evidence is missing a requested field")
    # Index pinned identities directly. Scanning the whole name bucket for
    # every pin becomes quadratic on names shared by many different entities.
    columns = ["entity_id", "source", *fields]
    index: dict[tuple[str, str], set[tuple[str, ...]]] = defaultdict(set)
    for fact in facts:
        values = tuple(fact[col].strip() for col in columns)
        name = name_key(fact["entity"])
        index[name, ""].add(values)
        index[name, values[0]].add(values)
    if cache:
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    memo: dict[tuple[str, str], Row] = {}
    hits = 0
    unresolved_rows = 0
    counts: Counter[str] = Counter()
    with atomic_output(target) as out:
        writer = csv.DictWriter(out, fieldnames=headers + extra)
        writer.writeheader()
        for row in rows:
            key = name_key(row["entity"]), row.get("entity_id", "").strip()
            if key not in memo:
                # Page order and identical repeats don't change an attributed fact.
                matches = [
                    dict(zip(columns, values, strict=True))
                    for values in sorted(index.get(key, ()))
                ]
                token = digest(["enrich-v2", key, fields, matches]) if cache else ""
                entry = cache / (token + ".json") if cache else None
                if entry and entry.is_file():
                    saved = json.loads(entry.read_text(encoding="utf-8"))
                    if (
                        not isinstance(saved, dict)
                        or saved.get("check") != digest([token, saved.get("row")])
                        or not isinstance(saved.get("row"), dict)
                        or set(saved["row"]) != set(extra)
                    ):
                        raise ValueError(
                            "Invalid cache entry. Use a fresh cache directory."
                        )
                    memo[key] = saved["row"]
                    hits += 1
                else:
                    memo[key] = resolve(matches, fields)
                    if entry:
                        with atomic_output(entry) as checkpoint:
                            json.dump(
                                {"row": memo[key], "check": digest([token, memo[key]])},
                                checkpoint,
                            )
            statuses = [memo[key][f + "_status"] for f in fields]
            counts.update(statuses)
            if any(status != "matched" for status in statuses):
                unresolved_rows += 1
            writer.writerow(row | memo[key])
    return dict(
        rows=len(rows),
        unresolved_rows=unresolved_rows,
        resolved_keys=len(memo) - hits,
        cached_keys=hits,
        field_counts=dict(counts),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "evidence", "target"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--fields", nargs="+", required=True)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    try:
        result = enrich(**vars(args))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    os.umask(0o077)
    main()
