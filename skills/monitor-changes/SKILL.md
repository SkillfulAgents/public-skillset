---
name: monitor-changes
description: "Track changes in keyed CSV or TSV snapshots of prices, stock or membership. Compare two exports for additions, changed fields and missing records. Distinguish incomplete scans from removals."
metadata:
  version: "1.0.0"
---

Locate the current export and last complete snapshot for the same population. Confirm filters, stable key and field meanings against the export guide. Missing pages or changed filters make removals uncertain. If only one snapshot exists, offer a baseline instead of a change report.

Use the last complete baseline. Verify coverage before declaring removals. Run from this folder with Python 3.11+.

```sh
python3 scripts/run.py old.csv new.csv --key id --fields price stock > delta.json
```

Use `--tsv` for tab-separated inputs. For a long-form CSV instead of JSON, add `--csv` with output redirected to a new file. It writes the key column, field, old and new. Added, removed and unconfirmed rows use those lowercase field labels with blank values. Treat cell values as text on import.

Add `--complete` only for a complete new export. Exact text values and blanks are preserved. The JSON lists added, removed and unconfirmed IDs, with changes keyed by ID then field as [old,new]. Repeated identical selected values collapse. Review conflicting repeats. Retain the baseline through partial runs and track notification receipts separately.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Compare Monday’s and Friday’s price lists by SKU. Ignore the export timestamp.
- Which courses were added or dropped between these two complete catalogs?
- Show changes in warehouse stock. The new export is partial, so flag missing products for review.
