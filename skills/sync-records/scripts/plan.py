"""Build a read-only, one-way synchronization plan from three CSV snapshots."""

import argparse
import csv
import json
import tempfile
from pathlib import Path

Row = dict[str, str]
Rows = dict[str, Row]
Action = dict[str, object]


def read_snapshot(
    path: Path, label: str, key: str, fields: list[str]
) -> tuple[Rows, int]:
    rows: Rows = {}
    repeats = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        names = next(reader, [])
        if len(names) != len(set(names)) or any(not name.strip() for name in names):
            raise ValueError(f"{label} has blank or repeated headers")
        if not {key, *fields}.issubset(names):
            raise ValueError(f"{label} lacks the key or a selected field")
        for values in reader:
            if len(values) != len(names):
                raise ValueError(
                    f"{label} line {reader.line_num} has the wrong column count"
                )
            row = dict(zip(names, values, strict=True))
            ident = row[key]
            if not ident.strip():
                raise ValueError(f"{label} line {reader.line_num} has an empty key")
            if ident in rows:
                # Overlapping source pages can repeat a whole record. Even identical
                # destination duplicates would make an update by key ambiguous.
                if label != "source" or rows[ident] != row:
                    raise ValueError(
                        f"{label} line {reader.line_num} has a duplicate key"
                    )
                repeats += 1
            else:
                rows[ident] = row
    return rows, repeats


def classify(
    ident: str,
    src: Row,
    base: Row | None,
    dest: Row | None,
    fields: list[str],
    allow_clears: bool,
) -> tuple[str, Action]:
    if dest is None:
        if base is not None:
            return "conflict", {"id": ident, "reason": "missing_destination"}
        return "insert", {"id": ident, "values": {name: src[name] for name in fields}}

    changes: Row = {}
    conflicts: dict[str, dict[str, str | None]] = {}
    for name in fields:
        old = base[name] if base is not None else None
        new, current = src[name], dest[name]
        if new == current or new == old:
            continue
        if old != current or (not new.strip() and not allow_clears):
            conflicts[name] = {"base": old, "source": new, "destination": current}
        else:
            changes[name] = new
    # Suppress the entire patch when even one field needs review. Other changes
    # may depend on what is decided about that field.
    if conflicts:
        return "conflict", {"id": ident, "fields": conflicts}
    if changes:
        return "update", {
            "id": ident,
            "values": changes,
            "expected": {name: dest[name] for name in changes},
        }
    return "unchanged", {"id": ident}


def plan(
    source: Path,
    baseline: Path,
    destination: Path,
    key: str,
    fields: list[str],
    allow_clears: bool = False,
) -> dict[str, object]:
    if key in fields or len(fields) != len(set(fields)):
        raise ValueError("choose distinct fields and exclude the record key")
    src, repeats = read_snapshot(source, "source", key, fields)
    base, _ = read_snapshot(baseline, "baseline", key, fields)
    dest, _ = read_snapshot(destination, "destination", key, fields)
    groups: dict[str, list[Action]] = {
        kind: [] for kind in ("insert", "update", "unchanged", "conflict", "retained")
    }
    for ident, row in src.items():
        group, action = classify(
            ident, row, base.get(ident), dest.get(ident), fields, allow_clears
        )
        groups[group].append(action)
    groups["retained"] = [{"id": ident} for ident in dest if ident not in src]
    return {"key": key, "fields": fields, "duplicate_source_rows": repeats, **groups}


def write_plan(target: Path, result: dict[str, object]) -> None:
    # An interrupted render must not leave a prefix that looks like a plan.
    with tempfile.NamedTemporaryFile(
        mode="w", dir=target.parent, encoding="utf-8", delete=False
    ) as handle:
        temp = Path(handle.name)
        try:
            json.dump(result, handle, allow_nan=False)
            handle.close()
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "baseline", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--key", required=True, help="exact unique ID column shared across snapshots"
    )
    parser.add_argument(
        "--fields",
        nargs="+",
        required=True,
        help="columns eligible for synchronization",
    )
    parser.add_argument(
        "--allow-clears",
        action="store_true",
        help="permit blank source values to clear unchanged destination fields",
    )
    parser.add_argument(
        "--output", type=Path, help="save full private plan here and print only counts"
    )
    args = parser.parse_args()
    target = vars(args).pop("output")
    try:
        if target and target.resolve() in {
            args.source.resolve(),
            args.baseline.resolve(),
            args.destination.resolve(),
        }:
            raise ValueError("choose an output separate from all snapshots")
        result = plan(**vars(args))
        if target:
            write_plan(target, result)
            result = {
                name: len(group)
                for name, group in result.items()
                if isinstance(group, list) and name != "fields"
            } | {"duplicate_source_rows": result["duplicate_source_rows"]}
    except (OSError, UnicodeError):
        parser.error("cannot read UTF-8 snapshots or write plan")
    except (csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
