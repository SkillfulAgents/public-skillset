"""Produce a read-only, exact-text diff of keyed snapshots."""

import argparse
import csv
import json
import sys
from pathlib import Path


def snapshot(
    path: Path, key: str, fields: list[str], *, tsv: bool = False
) -> dict[str, dict[str, str]]:
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t" if tsv else ",", strict=True)
        header = rows.fieldnames or []
        if (
            len(set(header)) != len(header)
            or not set([key, *fields]) <= set(header)
            or "" in header
        ):
            raise ValueError("Ambiguous or missing headers")
        for r in rows:
            if None in r or None in r.values() or not r[key].strip():
                raise ValueError(f"Incomplete record near line {rows.line_num}")
            ident = r[key]
            selected = {k: r[k] for k in fields}
            if result.setdefault(ident, selected) != selected:
                raise ValueError(f"Conflicting duplicate near line {rows.line_num}")
    return result


def diff(a, b, complete):
    missing = sorted(a.keys() - b.keys())
    changes = {
        i: {k: [a[i][k], v] for k, v in b[i].items() if v != a[i][k]}
        for i in sorted(a.keys() & b.keys())
        if a[i] != b[i]
    }
    return dict(
        added=sorted(b.keys() - a.keys()),
        changes=changes,
        removed=missing if complete else [],
        unconfirmed=[] if complete else missing,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--key", default="id")
    parser.add_argument("--fields", required=True, nargs="+")
    parser.add_argument("--complete", action="store_true")
    parser.add_argument("--tsv", action="store_true")
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    if len(set([args.key, *args.fields])) != 1 + len(args.fields):
        parser.error("Select distinct columns")
    try:
        a, b = [
            snapshot(f, args.key, args.fields, tsv=args.tsv)
            for f in (args.old, args.new)
        ]
        result = diff(a, b, args.complete)
        if args.csv:
            if args.key in {"field", "old", "new"} or set(args.fields) & {
                "added",
                "removed",
                "unconfirmed",
            }:
                parser.error("Ambiguous CSV column. Use JSON instead.")
            writer = csv.writer(sys.stdout)
            writer.writerow([args.key, "field", "old", "new"])
            rows = [
                (ident, kind, "", "")
                for kind in ("added", "removed", "unconfirmed")
                for ident in result[kind]
            ]
            rows.extend(
                (ident, k, *v)
                for ident, fields in result["changes"].items()
                for k, v in fields.items()
            )
            writer.writerows(sorted(rows))
        else:
            print(json.dumps(result))
    except (csv.Error, ValueError, OSError) as exc:
        parser.error(str(exc))
