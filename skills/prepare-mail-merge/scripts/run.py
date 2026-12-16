"""Prepare plain-text drafts only. Shared or incomplete identities go to review."""

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from string import Formatter


FIELDS = ("id", "email", "name", "link", "suppressed")


def merge(
    source: Path,
    template: Path,
    columns: list[str] | None = None,
    flags: tuple[str, str] = ("0", "1"),
):
    if len(set(flags)) != 2 or any(not f.strip() for f in flags):
        raise ValueError("Expected distinct nonblank allowed and suppressed values")
    body = template.read_text(encoding="utf-8")
    slots = [name for _, name, _, _ in Formatter().parse(body) if name is not None]
    if set(slots) != {"name", "link"} or "{" in body.replace("{name}", "").replace(
        "{link}", ""
    ):
        raise ValueError("Template must use only {name} and {link}")
    identities = defaultdict(set)
    mailboxes = defaultdict(set)
    links = defaultdict(set)
    suppressed = set()
    with source.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, strict=True)
        headers = rows.fieldnames or []
        names = columns if columns is not None else FIELDS
        if (
            len(set(headers)) != len(headers)
            or any(not h.strip() for h in headers)
            or len(names) != len(FIELDS)
            or len(set(names)) != len(FIELDS)
            or not set(names).issubset(headers)
            or (columns is None and len(headers) != len(FIELDS))
            or any(
                key in headers and key != name
                for key, name in zip(FIELDS, names, strict=True)
            )
        ):
            raise ValueError("Check headers and mappings")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError("Check row width")
            key, address, name, link, flag = (row[k] for k in names)
            if not key.strip() or flag not in flags or key != key.strip():
                raise ValueError("Invalid ID or suppression flag")
            box = address.strip().casefold()
            if flag == flags[1]:
                if not box:
                    raise ValueError("Missing suppressed address")
                suppressed.add(box)
            mailboxes[box].add(key)
            links[link.strip()].add(key)
            identities[key].add((address, name, link, box))
    drafts = []
    holds = {}
    for key, variants in identities.items():
        if len(variants) != 1:
            holds[key] = "conflict"
            continue
        address, name, link, box = next(iter(variants))
        if box in suppressed:
            reason = "suppressed"
        elif (
            any(
                not v.strip() or v.strip() != v or not v.isprintable()
                for v in (address, name, link)
            )
            or box.count("@") != 1
            or any(not x for x in box.split("@"))
            or any(c.isspace() for c in address)
        ):
            reason = "invalid"
        elif len(mailboxes[box]) != 1:
            reason = "shared mailbox"
        elif len(links[link]) != 1:
            reason = "shared link"
        else:
            drafts.append(
                dict(id=key, email=address, body=body.format(name=name, link=link))
            )
            continue
        holds[key] = reason
    return dict(drafts=drafts, holds=holds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("template", type=Path)
    parser.add_argument(
        "--columns", nargs=5, metavar=("ID", "EMAIL", "NAME", "LINK", "FLAG")
    )
    parser.add_argument("--flags", nargs=2, metavar=("ALLOWED", "SUPPRESSED"))
    args = parser.parse_args()
    if args.columns and not args.flags:
        parser.error("Specify both flag values when mapping columns")
    try:
        print(
            json.dumps(
                merge(
                    args.source,
                    args.template,
                    args.columns,
                    tuple(args.flags) if args.flags else ("0", "1"),
                )
            )
        )
    except (csv.Error, ValueError, OSError) as exc:
        sys.exit(str(exc))
