---
name: prepare-mail-merge
description: "Prepare personalized email drafts from a contact list and a template with private links. Hold opt-outs, duplicate identities and shared URLs. No sending."
metadata:
  version: "0.1.0"
---

Locate the approved recipient export, link ownership record, suppression policy and template. Check one allowed and one excluded row against the policy where available. Resolve multiple consent fields or unclear meanings before drafting. For a renamed CSV, append `--columns ref address display claim consent --flags yes no` using the actual headers in ID, email, name, link, flag order. Values mean allowed then suppressed and match exactly. Extra columns are ignored only in mapped mode.

By default use UTF-8 `id,email,name,link,suppressed` rows with 0/1 suppression, approved exact links and plain text including {name} and {link}. Use a private output file. From this folder run with Python 3.11+.

```sh
python3 scripts/run.py list.csv template.txt > result.json
```

The JSON contains drafts with id, email, body and holds keyed by ID. Identical replays collapse. Suppression covers the case-insensitive mailbox across IDs. Shared literal links, multiple mailboxes for one ID and conflicting duplicates require review. Confirm aliases, link ownership, validity and consent separately. Do not send.

On repeat runs, check private workspace notes for a verified mapping. Recheck access, headers and meanings against the current source before reuse. With permission, record the source role, field mapping, verification date and scope there for teammates. Omit secrets, records and private links. Leave the shared skill unchanged. For example, a note might say “Admissions · roster export · verified 2026-05-01 · consent yes allows, no suppresses.” If the policy changes, discard the old mapping.

## Example requests

- Draft conference invitations with each attendee’s ticket link. Hold any link shared by two people.
- Personalize the volunteer shift reminders. Exclude opted-out addresses across the entire roster.
- Prepare membership renewal drafts using the approved template. Keep conflicting addresses out of the batch.
