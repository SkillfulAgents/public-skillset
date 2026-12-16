---
name: enrich-list
description: "Enrich a CSV spreadsheet from local records or approved directory exports. Match entities, fill missing fields, cite sources and resume interrupted batches."
metadata:
  version: "0.1.0"
---

# Enrich a CSV

Look for the authorized directory, registry export or connected lookup tool covering the requested fields. Check coverage on a sample. If permitted, query only missing entities through that source and build the evidence file below, one row per source and identity. Prefer stable source IDs. Never treat a name as proof of identity. If no evidence source is available, return the gap. This helper does no web research.

Prepare private UTF-8 copies. Preserve the original row order and columns.

- Input needs a unique `row_id` and `entity` name per row. Assign stable IDs once if needed. An optional `entity_id` pins a verified identity within that name.
- Evidence needs `entity`, stable `entity_id`, a `source` locator and fresh column names for the requested fields. Leave unsupported claims blank. Matching folds case and whitespace in names and trims surrounding spaces from IDs and claims.

Run from this skill directory with Python 3.10+ and paths to the working files.

```sh
python scripts/enrich.py rows.csv facts.csv enriched.csv --fields city segment --cache .enrich-cache
```

Rerun after interruption or evidence changes. The optional cache stores private values per distinct name and pin. Keep it local to this job. The helper replaces the output only after all rows finish.

Check row IDs, field counts and unresolved rows. Each field carries a status and JSON source list. Only `matched` gets a value. Request evidence for `missing`, a verified ID for `ambiguous`, or resolution of conflicting claims for `conflict`. Import untrusted cells as text. No external lookup or CRM update is performed.

## Try the example

From this skill folder, run the command twice with the same private scratch directory in place of `/work`.

```sh
python scripts/enrich.py examples/rows.csv examples/facts.csv /work/result.csv --fields city --cache /work/elm-cache
```

Only the pinned Elm row gets Denver. The other Elm has two possible identities, Alder has conflicting claims and Aspen lacks evidence. The second run should report four cached keys.

On repeat runs, check private workspace notes for a verified mapping. Recheck access, headers and meanings against the current source before reuse. With permission, record the source role, field mapping, verification date and scope there for teammates. Omit secrets, records and private links. Leave the shared skill unchanged.

## Example requests

- Fill supplier cities from our local directory and cite the record behind each match.
- Match conference sponsors to the approved registry export. Leave ambiguous names blank.
- Resume adding industry codes to this company list from the evidence CSV. Flag conflicting claims.
