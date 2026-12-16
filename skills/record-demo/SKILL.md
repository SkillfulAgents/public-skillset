---
name: record-demo
description: "Record a silent screen walkthrough of an offline browser prototype or self-contained HTML demo. Replay clicks and verify visible results."
metadata:
  version: "1.0.0"
---

# Record a local walkthrough

Look for a trusted local demo build and the scenario to demonstrate. Check for remote assets, login or network calls before recording. Inspect the page for unique selectors and choose a visible success state for each action. If only a live app exists, explain the missing offline fixture or use an independently authorized capture tool. Never substitute a simulation without telling the user.

Use fictional data, inline assets and no external services. The helper executes page scripts in Chromium. Only run trusted HTML.

Gamut uses its bundled Chromium and Node Playwright through [capture.cjs](scripts/capture.cjs). Outside Gamut, use Python Playwright with its matching Chromium and recorder (`python -m playwright install chromium --only-shell`). Both paths require Python 3.11+, FFmpeg with libx264 and FFprobe. The bundled path also needs VP8 encoding.

From the skill directory, save a JSON plan with unique selectors for the actions and their visible results.

```json
[{"show":"#review","hold":1},{"click":"#confirm","show":"#saved","hold":2}]
```

```sh
python scripts/record.py /work/demo.html /work/plan.json -o /work/walkthrough.mp4
```

Each step optionally clicks, waits up to five seconds for the target to appear in the viewport, then holds for 0.25–20 seconds (default one). Keep actions in one tab. The output is a silent 1280×720 recording without a mouse pointer. Use a new destination on a filesystem with hard links.

Review playback for readable text, complete transitions and the promised result. Deliver the file and rerun plan, noting any missing interactions.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Record checkout in this offline store prototype. Hold on the order confirmation for two seconds.
- Show the filter panel opening and the results changing in this self-contained HTML dashboard.
- Capture the reservation flow in this local museum demo. Wait for the receipt before ending.

## Try the dashboard example

From this skill folder, run the following command with an unused output path.

```sh
python3 scripts/record.py examples/dashboard.html examples/steps.json -o /tmp/ticket-demo.mp4
```

Check that May shows 1,100 tickets, the filter opens, and June shows 1,700. The [plan](examples/steps.json) waits for the changed total in the [offline dashboard](examples/dashboard.html).
