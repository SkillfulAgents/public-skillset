"""Validate an exact-key CSV import and account for every input record."""

import argparse
import csv
import json
import os
from collections.abc import Iterable, Iterator
from datetime import date
from pathlib import Path

AUDIT = ("source_record", "reason")
Row = dict[str, str]


def checked_lines(stream: Iterable[str]) -> Iterator[str]:
    # Python's strict mode accepts bare quotes within unquoted fields.
    # Track quotes across physical lines. The CSV reader validates closers.
    in_quotes = False
    for number, line in enumerate(stream, 1):
        if "\x00" in line:
            raise ValueError(f"NUL on line {number} can truncate imported fields.")
        pos = 0
        while (index := line.find('"', pos)) >= 0:
            pos = index + 1
            if in_quotes and line.startswith('"', pos):
                pos += 1
                continue
            if not in_quotes and index and line[index - 1] != ",":
                raise ValueError(f"Unexpected quote on line {number}.")
            in_quotes = not in_quotes
        yield line


def read_csv(source: Path, columns: set[str]) -> tuple[list[str], list[Row]]:
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(checked_lines(stream), strict=True)
        header = next(reader, [])
        if not header or any(not col.strip() for col in header):
            raise ValueError("Provide a header with nonblank column names.")
        if len(set(header)) != len(header) or set(header).intersection(AUDIT):
            raise ValueError("Use unique headers without source_record or reason.")
        if not columns.issubset(header):
            raise ValueError(
                "A requested column is absent. Check spelling and delimiter."
            )
        rows = []
        for number, values in enumerate(reader, 1):
            if len(values) != len(header):
                raise ValueError(f"Data record {number} has the wrong field count.")
            rows.append(dict(zip(header, values, strict=True)))
    return header, rows


def valid_date(value: str) -> bool:
    try:
        # fromisoformat also accepts compact dates and week dates.
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def clean(args: argparse.Namespace) -> dict[str, int]:
    required = list(dict.fromkeys([args.key, *args.required]))
    dates = list(dict.fromkeys(args.date))
    header, rows = read_csv(args.source, set(required + dates))

    # Classify the whole group before emitting its first row. Even an invalid
    # later row can contradict a previously valid record for that identifier.
    first: dict[str, Row] = {}
    conflicts: set[str] = set()
    for row in rows:
        key = row[args.key]
        if key.strip() and first.setdefault(key, row) != row:
            conflicts.add(key)

    counts = dict(source_rows=len(rows), accepted=0, duplicates=0, rejected=0)
    created: list[Path] = []
    try:
        with args.clean.open("x", encoding="utf-8", newline="") as output:
            created.append(args.clean)
            with args.rejected.open("x", encoding="utf-8", newline="") as rejected:
                created.append(args.rejected)
                accepted_csv = csv.DictWriter(output, fieldnames=header)
                audit_csv = csv.DictWriter(rejected, fieldnames=[*AUDIT, *header])
                accepted_csv.writeheader()
                audit_csv.writeheader()
                for number, row in enumerate(rows, 1):
                    key = row[args.key]
                    issues = ["conflict"] if key in conflicts else []
                    issues.extend(
                        f"missing:{c}" for c in required if not row[c].strip()
                    )
                    issues.extend(
                        f"invalid_date:{c}"
                        for c in dates
                        if row[c].strip() and not valid_date(row[c])
                    )
                    if issues:
                        counts["rejected"] += 1
                        reason = "|".join(issues)
                    elif row is not first[key]:
                        counts["duplicates"] += 1
                        reason = "duplicate"
                    else:
                        accepted_csv.writerow(row)
                        counts["accepted"] += 1
                        continue
                    audit_csv.writerow(dict(source_record=number, reason=reason, **row))
    except (OSError, csv.Error, KeyboardInterrupt):
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "clean", "rejected"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--key", required=True, help="Exact text identity column")
    parser.add_argument("--required", nargs="+", action="extend", default=[])
    parser.add_argument(
        "--date", nargs="+", action="extend", default=[], help="YYYY-MM-DD columns"
    )
    args = parser.parse_args()
    try:
        counts = clean(args)
    except FileExistsError:
        parser.error("Choose two distinct unused output paths.")
    except UnicodeError:
        parser.error("Input must be UTF-8.")
    except OSError as exc:
        parser.error(f"File operation failed: {exc.strerror}")
    except (ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(counts))


if __name__ == "__main__":
    os.umask(0o077)
    csv.field_size_limit(1024 * 1024)
    main()
