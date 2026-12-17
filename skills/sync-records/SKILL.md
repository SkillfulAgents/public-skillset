---
name: sync-records
description: "Compare source and destination records to plan updates by ID, preserve local edits and flag conflicting changes across lists or directories. CSV dry run only."
metadata:
  version: "1.0.0"
---

# Plan a record sync

Find the authoritative source, destination export and last verified agreement for the same scope. Check the shared identifier and which system owns each field. If column names differ, align private copies without changing IDs. Never infer ownership or a baseline from a more recent timestamp.

Use complete UTF-8 snapshots. Select only source-owned fields. Compare strings exactly, including case, whitespace and leading zeros. Use the last agreed values as baseline, or just its header when unknown. All three files need the key and selected columns.

Run from this skill directory with Python 3.11+ and private working paths.

```sh
python scripts/plan.py source.csv baseline.csv destination.csv --key customer_id --fields city stage --output plan.json
```

The helper replaces the local plan and prints counts. Omitting `--output` prints the full private plan. It never writes records or plans deletions. Identical source duplicates collapse. Resolve other duplicates before proceeding.

Hold conflicts for review, including missing previously shared records and disagreements without a baseline. Allow `--allow-clears` only if all proposed blank replacements are intended.

For separately authorized writes, insert only if absent. Patch only `values` with a version check and matching `expected` fields. After a timeout or concurrent change, read the destination again and replan before retrying. Confirm applied writes disappear from the plan. Advance the baseline only for verified agreements.

On repeat runs, check private workspace notes for a verified mapping. Recheck access, headers and meanings against the current source before reuse. With permission, record the source role, field mapping, verification date and scope there for teammates. Omit secrets, records and private links. Leave the shared skill unchanged.

## Example requests

- Plan the depot changes from the fleet register. Preserve local dispatch edits.
- Compare the registrar roster with advising records. Flag any address that both teams changed.
- Our directory update stopped halfway. Use the new export to show which changes still need applying.
