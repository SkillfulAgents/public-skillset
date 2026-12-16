---
name: apply-revisions
description: "Incorporate reviewer comments into a Markdown or text document, flag conflicting edits and preserve approved sections."
metadata:
  version: "1.0.0"
---

Locate the current draft, review list and approval boundaries. Check the source version against the comments. Use a team convention for locating protected content only after confirming it applies to this draft.

Use the current UTF-8 source and an unused output path. For rich formatting, inline locks, complex Markdown or structural edits, use a format-aware editor instead.

Translate each comment into a unique string ID and two nonblank literal anchors. Include enough shared context to locate both versions uniquely, retaining punctuation, spaces and line endings. List every protected section explicitly.

```json
{
  "locked_sections": ["Approved"],
  "edits": [
    {"id":"c1","section":"Overview","old":"Ready soon.","new":"Ready Friday."},
    {"id":"c2","old":"Tickets go live in May.","new":"Tickets go live in June."}
  ]
}
```

Optional section names match simple Markdown headings like `## Overview` by exact title without hashes. Each includes its subsections. Omitting `section` searches the whole document, including code. Heading and fence lines are protected. Missing locks stop the run.

From the skill directory, use Python 3.11+.

```sh
python scripts/revise.py source.md edits.json revised.md
```

Review the diff and JSON `statuses` by ID. Check `applied` and `already_satisfied` against each comment since unrelated passages may resemble a completed edit. Keep `stale`, `ambiguous`, `locked` and `conflict` open even on success. If retry validation fails, make anchors more specific. Deliver the revised copy with unresolved comments.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Apply the reviewer’s wording changes to this Markdown handbook. Leave the approved legal section intact.
- Make a revised copy of this grant proposal. Flag any comment that matches several passages.
- Reapply the editor’s corrections to this updated text file. Report which edits are already present.
