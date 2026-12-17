"""Stage updated prose lines and relative Markdown links in a new review tree."""

import argparse
import difflib
import json
import os
import posixpath
import re
import shutil
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote

# Match only inline links with simple labels. Leave code, images and remote URLs alone.
TOKEN = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)|(?<![!\\])\[[^\[\]\n]*\]\((?P<path>[^:?#()\s<>\\]+)(?=[?#\s)])"
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def path_key(value: str) -> str:
    if (
        not value
        or value.startswith("/")
        or "\\" in value
        or ".." in value.split("/")
        or value == "."
    ):
        raise ValueError(
            "Supply paths relative to the document root without .. components"
        )
    return str(PurePosixPath(value))


def rules(pairs: list[list[str]], paths: bool = False) -> dict[str, str]:
    result = {}
    for old, new in pairs:
        if paths:
            old, new = path_key(old), path_key(new)
        if old in result or any(
            not s.strip() or "\r" in s or "\n" in s for s in (old, new)
        ):
            raise ValueError(
                "Use unique sources and nonempty, single-line replacements"
            )
        result[old] = new
    if set(result) & set(result.values()):
        raise ValueError("Avoid chained or cyclic migrations")
    return result


def update(
    raw: bytes, name: str, claims: dict[str, str], moves: dict[str, str]
) -> tuple[bytes, dict[str, int]]:
    base = posixpath.dirname(name)
    counts = {"claims": 0, "links": 0}
    codec = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"

    def rewrite(match: re.Match[str]) -> str:
        href = match["path"]
        if not href or href.startswith("/"):
            return match[0]
        decoded = unquote(href)
        target = moves.get(posixpath.normpath(posixpath.join(base, decoded)))
        if not target:
            return match[0]
        counts["links"] += 1
        return match[0][: -len(href)] + quote(
            posixpath.relpath(target, base), safe="/._-"
        )

    chunks = []
    front = False
    fence = ""
    for n, line in enumerate(raw.decode(codec).splitlines(keepends=True)):
        text = line.rstrip("\n\r")
        if n == 0 and text == "---":
            front = True
        elif front:
            if text in ("---", "..."):
                front = False
        elif fence:
            close = text.lstrip(" ")
            if (
                len(text) - len(close) <= 3
                and len(close.rstrip()) >= len(fence)
                and set(close.rstrip()) == {fence[0]}
            ):
                fence = ""
        elif mark := FENCE.match(text):
            fence = mark[1]
        elif not text.startswith(("    ", "\t")) and not text.lstrip().startswith(">"):
            if text in claims:
                counts["claims"] += 1
                line = claims[text] + line[len(text) :]
            line = TOKEN.sub(rewrite, line)
        chunks.append(line)
    if front or fence:
        raise ValueError(f"Unterminated front matter or code fence in {name}")
    return "".join(chunks).encode(codec), counts


def stage(args: argparse.Namespace) -> None:
    source = args.source.resolve(strict=True)
    out = args.output.resolve()
    if (
        not source.is_dir()
        or out.is_relative_to(source)
        or os.path.lexists(args.output)
    ):
        raise ValueError(
            "Choose an existing input directory and a new output outside it"
        )
    claims = rules(args.claim)
    moves = rules(args.move, True)
    if not claims and not moves:
        raise ValueError("Specify at least one --move or --claim")
    exclusions = [PurePosixPath(path_key(item)) for item in args.exclude]
    pages = {}
    for path in source.rglob("*"):
        rel = path.relative_to(source)
        if any(rel.is_relative_to(ex) for ex in exclusions):
            continue
        if path.is_symlink():
            raise ValueError(f"Review symlink before processing {rel}")
        if path.is_file() and path.suffix.lower() == ".md":
            pages[rel.as_posix()] = path
    if set(moves.values()) - pages.keys():
        raise ValueError("Each destination must be an existing in-scope Markdown page")
    patch = []
    manifest = {}
    out.mkdir(mode=0o700)
    try:
        for name, path in sorted(pages.items()):
            original = path.read_bytes()
            data, counts = update(original, name, claims, moves)
            if any(counts.values()):
                dest = out / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                manifest[name] = counts
                if args.patch:
                    target = f"{source.name}/{name}".encode()
                    if any(chr(c) in '\t\r\n"\\' for c in target):
                        raise ValueError("Use simple patch paths")
                    for line in difflib.diff_bytes(
                        difflib.unified_diff,
                        original.splitlines(True),
                        data.splitlines(True),
                        b"a/" + target + b"\t",
                        b"b/" + target + b"\t",
                    ):
                        patch.append(line)
                        if not line.endswith(b"\n"):
                            patch.append(b"\n\\ No newline at end of file\n")
        if args.patch:
            (out / "update.patch").write_bytes(b"".join(patch))
        (out / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    except BaseException:
        shutil.rmtree(out)
        raise
    print(
        json.dumps(
            {
                "scanned": len(pages),
                "changed": len(manifest),
                **{
                    k: sum(m[k] for m in manifest.values()) for k in ["claims", "links"]
                },
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patch", action="store_true")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--exclude", action="append", default=[], metavar="PATH")
    parser.add_argument(
        "--move", action="append", nargs=2, default=[], metavar=("OLD_PATH", "NEW_PATH")
    )
    parser.add_argument(
        "--claim",
        action="append",
        nargs=2,
        default=[],
        metavar=("OLD_LINE", "NEW_LINE"),
    )
    try:
        stage(parser.parse_args())
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
