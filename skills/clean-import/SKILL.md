---
name: clean-import
description: "Clean CSV data before import. Remove duplicates, validate IDs and dates, and separate rows with conflicts for review."
metadata:
  version: "1.0.0"
---

Check the destination import template against the incoming headers. Find its exact key, required columns, date format and duplicate rules. If the source differs, normalize a copy only when the conversion is unambiguous.

Use when the destination accepts exact text IDs and identical valid rows may collapse. Confirm key, required fields and date policy. Preserve the source. For ambiguous formats or conversions, resolve the mapping first.

From this skill directory, pass two unused output paths and actual column names to the Python 3.11+ helper.

```sh
python scripts/clean.py input.csv clean.csv rejected.csv --key id --required name date --date date
```

The input must fit in memory. Use comma-delimited UTF-8 with unique headers, no NULs and at most 1,048,576 characters per field. Headers `reason` and `source_record` are reserved.

- Keys are required, case-sensitive and untrimmed. Whitespace-only values count as blank. Both optional flags accept multiple columns. Dates must be YYYY-MM-DD or blank unless required.
- Any difference within an ID holds the entire group, even if one version is invalid. Keep the first identical valid row. Review output includes every excluded record with reasons and its one-based source record number.
- On success, reconcile JSON counts. Source rows must equal accepted + duplicates + rejected. The review file contains duplicates + rejected. Check IDs and dates in the destination parser. Preview as literal text since formula-like values remain intact.

Deliver both files and counts. The helper performs no live import.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Prepare our supplier list for import. Keep 001 and 1 as separate vendor IDs.
- Check the student roster for impossible enrollment dates. Return the rejected rows with reasons.
- Collapse identical donor records. If two rows disagree on the same ID, set both aside.
