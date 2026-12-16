---
name: reconcile-metrics
description: "Verify conversion, completion or success rates from event logs. Recalculate daily and overall results with the correct eligibility rules and reporting time zone."
metadata:
  version: "0.1.0"
---

# Reconcile event rates

Find the metric definition and a complete event export. Confirm the unit counted, success and exclusion codes, window and reporting zone against a sample. Use column flags for aliases. Convert labels to 0/1 in a copy only with a verified mapping. Aggregated percentages alone cannot establish the denominator.

Confirm one event represents one trial. For a person-level metric, first establish the attribution rule and reduce to one row per person. Check source coverage and the reporting zone.

Run from the skill folder with Python 3.11+ and IANA time zone data. Use absolute input paths.

```sh
python3 scripts/rate.py /path/events.csv --start 2026-03-07 --end 2026-03-10 --zone America/Los_Angeles --eligible-column eligible
```

The UTF-8 CSV needs a stable `event_id`, offset `timestamp` such as `2026-03-08T09:30:00Z`, and `success` (0 or 1, blank allowed for excluded rows). Map other headers with `--id-column`, `--timestamp-column` and `--success-column`. Supply the 0/1 eligibility field when applicable. Omitting it counts every event. Use `--all-eligible` only when intentionally ignoring eligibility.

Use independent counts if available. `--expected-rows` checks the raw export and `--expected-events` checks distinct eligible events in the window. Resolve conflicting IDs at the source.

Report counts, rate, zone, exclusive end date and reconciliation. Use the pooled total. A null day has no eligible events.

On repeat runs, check private workspace notes for a verified mapping. Recheck access, headers and meanings against the current source before reuse. With permission, record the source role, field mapping, verification date and scope there for teammates. Omit secrets, records and private links. Leave the shared skill unchanged.

## Example requests

- Recalculate daily and overall checkout conversion from these events. Exclude test transactions.
- Verify our course pass rate per attempt. Count repeated event IDs once.
- Check the on-time delivery rate using the depot’s time zone. Flag days with no eligible deliveries.
