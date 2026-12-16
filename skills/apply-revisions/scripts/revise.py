"""Apply unambiguous literal replacements to a new UTF-8 document."""

import argparse
import json
import os
import re
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

Span = tuple[int, int]


@dataclass(frozen=True)
class Match:
    key: str
    span: Span
    replacement: str
    satisfied: bool
    original: str
    scope: Span


def layout(text: str) -> tuple[dict[str, list[Span]], list[Span]]:
    """Index simple ATX headings outside fenced code. Protect structural lines."""
    sections: dict[str, list[Span]] = {}
    protected = []
    stack: list[tuple[int, str, int]] = []
    fence = ""
    pos = 0
    # Markdown headings start after CR, LF or CRLF. Unicode separators
    # inside a protected paragraph must never end a locked section.
    for line in StringIO(text, newline=""):
        end = pos + len(line)
        raw = line.rstrip("\r\n")
        marker = re.match(r" {0,3}(`{3,}|~{3,})", raw)
        if marker and not fence:
            fence = marker[1]
            protected.append((pos, end))
        elif fence:
            if (
                marker
                and marker[1].startswith(fence)
                and not raw[marker.end() :].strip()
            ):
                protected.append((pos, end))
                fence = ""
        elif m := re.fullmatch(r" {0,3}(#{1,6})(?:[ \t]+(.*))?", raw):
            level = len(m[1])
            while stack and stack[-1][0] >= level:
                _, title, start = stack.pop()
                sections.setdefault(title, []).append((start, pos))
            title = re.sub(r"[ \t]+#+[ \t]*$", "", m[2] or "").strip()
            stack.append((level, title, end))
            protected.append((pos, end))
        pos = end
    for _, title, start in stack:
        sections.setdefault(title, []).append((start, pos))
    return sections, protected


def overlaps(a: Span, b: Span) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def literal_match(text: str, region: Span, old: str, new: str) -> Span | str:
    # An expansion like "red" to "dark red" must not expand again on retry.
    # Count a substring within its full match once, but preserve other matches.
    found = None
    for needle in sorted({old, new}, key=len, reverse=True):
        start = region[0]
        while (index := text.find(needle, start, region[1])) >= 0:
            stop = index + len(needle)
            if found is None:
                found = (index, stop)
            elif index < found[0] or stop > found[1]:
                return "ambiguous"
            start = index + 1
    return found or "stale"


def valid_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def revise(text: str, plan: dict) -> tuple[str, dict[str, str]]:
    if (
        not isinstance(plan, dict)
        or plan.keys() - {"locked_sections", "edits"}
        or not isinstance(plan.get("edits"), list)
    ):
        raise ValueError("Expected edits and optional locked_sections")
    sections, protected = layout(text)
    locks = plan.get("locked_sections", [])
    if not isinstance(locks, list):
        raise ValueError("Expected an array of locked section titles")
    guards = protected.copy()
    for title in locks:
        if not valid_text(title) or title not in sections:
            raise ValueError("Missing or invalid locked section")
        guards.extend(sections[title])

    statuses: dict[str, str] = {}
    matches = []
    for edit in plan["edits"]:
        if (
            not isinstance(edit, dict)
            or edit.keys() - {"id", "old", "new", "section"}
            or not all(valid_text(edit.get(k)) for k in ("id", "old", "new"))
        ):
            raise ValueError("Expected nonempty id, old, new and optional section")
        key = edit["id"]
        if key in statuses:
            raise ValueError("Duplicate edit id")
        if "section" in edit and not valid_text(edit["section"]):
            raise ValueError("Expected a nonempty section title")
        scope = (
            sections.get(edit["section"], []) if "section" in edit else [(0, len(text))]
        )
        if len(scope) != 1:
            statuses[key] = "ambiguous" if scope else "stale"
            continue
        span = literal_match(text, scope[0], edit["old"], edit["new"])
        if isinstance(span, str):
            statuses[key] = span
            continue
        satisfied = text[slice(*span)] == edit["new"]
        if not satisfied and any(overlaps(span, g) for g in guards):
            statuses[key] = "locked"
            continue
        matches.append(Match(key, span, edit["new"], satisfied, edit["old"], scope[0]))
        statuses[key] = "already_satisfied" if satisfied else "applied"

    # A scoped replacement can leave just one occurrence of a formerly
    # ambiguous global anchor. Treat the already resolved occurrence as a
    # second candidate so retries never silently redirect the global edit.
    for m in matches:
        if not m.satisfied and any(
            other.satisfied
            and m.original == other.original
            and not overlaps(m.span, other.span)
            and overlaps(m.scope, other.span)
            for other in matches
        ):
            statuses[m.key] = "ambiguous"
    matches = [m for m in matches if statuses[m.key] != "ambiguous"]

    # Resolve overlaps before applying anything, including competing requests
    # that would undo another reviewer's already-satisfied requirement.
    for i, m in enumerate(matches):
        for n in matches[:i]:
            if m.satisfied and n.satisfied:
                continue
            if overlaps(m.span, n.span) and (m.span, m.replacement) != (
                n.span,
                n.replacement,
            ):
                statuses[m.key] = statuses[n.key] = "conflict"
    changes = {m.span: m.replacement for m in matches if statuses[m.key] == "applied"}
    pieces = []
    cursor = 0
    for (start, end), replacement in sorted(changes.items()):
        pieces.extend((text[cursor:start], replacement))
        cursor = end
    pieces.append(text[cursor:])
    output = "".join(pieces)
    if [output[slice(*s)] for s in layout(output)[1]] != [
        text[slice(*s)] for s in protected
    ]:
        raise ValueError("Edit changes Markdown heading or fence structure")
    return output, statuses


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "plan", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        original = args.source.read_bytes()
        text = original.decode("utf-8-sig")
        plan = json.loads(args.plan.read_bytes(), object_pairs_hook=unique_fields)
        edited, statuses = revise(text, plan)
        # Adjacent replacements can expose a fresh target on retry.
        if edited != text:
            retry, verified = revise(edited, plan)
            if retry != edited or any(
                verified[key] != "already_satisfied"
                for key, status in statuses.items()
                if status in ("applied", "already_satisfied")
            ):
                raise ValueError(
                    "Revisions no longer resolve uniquely on retry. Use more precise anchors."
                )
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        result = edited.encode(encoding)
        if args.source.read_bytes() != original:
            raise ValueError("Source changed during the revision")
        with args.output.open("xb") as out:
            out.write(result)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({"statuses": statuses}))


if __name__ == "__main__":
    os.umask(0o077)
    main()
