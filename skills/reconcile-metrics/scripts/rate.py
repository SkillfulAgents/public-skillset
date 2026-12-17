"""Reconcile binary event rates. Uses only Python 3.11+ standard library modules."""

import argparse
import csv
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


class Event(NamedTuple):
    instant: datetime
    eligible: bool
    success: bool | None


def binary(value: str, line: int) -> bool:
    if value not in ("0", "1"):
        raise ValueError(f"line {line} requires a binary 0 or 1")
    return value == "1"


def instant(value: str, line: int) -> datetime:
    # Canonicalize to an instant before deduplicating, even during repeated local hours.
    try:
        if not STAMP.fullmatch(value) or value.endswith("-00:00"):
            raise ValueError
        return datetime.fromisoformat(value).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError(
            f"line {line} requires an ISO timestamp with a known UTC offset"
        ) from None


def read_events(args: argparse.Namespace) -> tuple[dict[str, Event], int]:
    columns = [args.id_column, args.timestamp_column, args.success_column]
    if args.eligible_column is not None:
        columns.append(args.eligible_column)
    seen: dict[str, Event] = {}
    count = 0
    with args.csv.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        header = next(rows, [])
        if (
            len(set(columns)) != len(columns)
            or len(set(header)) != len(header)
            or not set(columns) <= set(header)
            or any(not col.strip() for col in header)
        ):
            raise ValueError("ambiguous or missing CSV header")
        if (
            args.eligible_column is None
            and not args.all_eligible
            and any(
                col.strip().casefold() in {"eligible", "is_eligible", "eligibility"}
                for col in header
            )
        ):
            raise ValueError(
                "eligibility field detected, specify --eligible-column or --all-eligible"
            )
        for values in rows:
            line = rows.line_num
            if len(values) != len(header):
                raise ValueError(f"line {line} has incorrect width")
            row = dict(zip(header, values, strict=True))
            key = row[args.id_column]
            if not key or key != key.strip():
                raise ValueError(
                    f"line {line} requires a nonempty ID without outer whitespace"
                )
            eligible = args.eligible_column is None or binary(
                row[args.eligible_column], line
            )
            outcome = row[args.success_column]
            success = binary(outcome, line) if eligible or outcome else None
            event = Event(instant(row[args.timestamp_column], line), eligible, success)
            if seen.setdefault(key, event) != event:
                raise ValueError(f"line {line} has conflicting facts for a repeated ID")
            count += 1
    if args.expected_rows is not None and count != args.expected_rows:
        raise ValueError(
            f"source row count mismatch (expected {args.expected_rows}, found {count})"
        )
    return seen, count


def fraction(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return dict(
        numerator=numerator,
        denominator=denominator,
        rate=numerator / denominator if denominator else None,
    )


def calculate(args: argparse.Namespace) -> dict[str, object]:
    if args.start >= args.end:
        raise ValueError("window end must follow start")
    try:
        zone = ZoneInfo(args.zone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("unknown reporting zone") from None
    events, count = read_events(args)
    outside = ineligible = 0
    events_by_day: Counter[date] = Counter()
    successes: Counter[date] = Counter()
    for event in events.values():
        day = event.instant.astimezone(zone).date()
        if not args.start <= day < args.end:
            outside += 1
        elif not event.eligible:
            ineligible += 1
        else:
            events_by_day[day] += 1
            if event.success:
                successes[day] += 1
    eligible = events_by_day.total()
    duplicates = count - len(events)
    if eligible + duplicates + outside + ineligible != count:
        raise ValueError("source row mismatch")
    if args.expected_events is not None and eligible != args.expected_events:
        raise ValueError(
            f"eligible count mismatch (expected {args.expected_events}, found {eligible})"
        )
    daily = []
    day = args.start
    while day < args.end:
        daily.append(
            dict(day=day.isoformat(), **fraction(successes[day], events_by_day[day]))
        )
        day += timedelta(days=1)
    return dict(
        zone=args.zone,
        start=args.start.isoformat(),
        end_exclusive=args.end.isoformat(),
        reconciliation=dict(
            source_rows=count,
            duplicates=duplicates,
            outside_window=outside,
            ineligible=ineligible,
            eligible=eligible,
        ),
        total=fraction(successes.total(), eligible),
        daily=daily,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument(
        "--start", type=date.fromisoformat, required=True, help="inclusive local date"
    )
    parser.add_argument(
        "--end", type=date.fromisoformat, required=True, help="exclusive local date"
    )
    parser.add_argument("--zone", required=True, help="IANA reporting time zone")
    parser.add_argument("--id-column", default="event_id")
    parser.add_argument("--timestamp-column", default="timestamp")
    parser.add_argument("--success-column", default="success")
    eligibility = parser.add_mutually_exclusive_group()
    eligibility.add_argument("--eligible-column")
    eligibility.add_argument(
        "--all-eligible", action="store_true", help="explicitly include every event"
    )
    parser.add_argument(
        "--expected-rows",
        type=int,
        help="independent source row count before filtering",
    )
    parser.add_argument(
        "--expected-events",
        type=int,
        help="independently known in-window eligible count",
    )
    args = parser.parse_args()
    try:
        print(json.dumps(calculate(args), allow_nan=False))
    except (OSError, UnicodeError, csv.Error, OverflowError):
        parser.error("cannot read source as a UTF-8 CSV with supported timestamps")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
