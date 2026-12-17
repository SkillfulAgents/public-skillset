# Gamut Public Skillset

[Standalone skills](#standalone-skills) give an existing agent a reusable procedure. [Agent templates](#agent-templates) give a new agent a starting role, instructions and tools.

## Standalone skills

Open a skill to read the instructions the agent receives. The workflow skills below each include three example requests. The helper links open the local code.

| Skill | Example request | Helper |
|---|---|---|
| [Clean Import](skills/clean-import/SKILL.md) | “Clean this customer CSV and separate duplicate IDs and invalid dates for review.” | [Python](skills/clean-import/scripts/clean.py) |
| [Monitor Changes](skills/monitor-changes/SKILL.md) | “Compare these inventory exports. Flag price changes and distinguish missing rows from confirmed removals.” | [Python](skills/monitor-changes/scripts/run.py) |
| [Prepare Mail Merge](skills/prepare-mail-merge/SKILL.md) | “Draft these invitations. Hold opt-outs and anyone sharing a private link. Don’t send.” | [Python](skills/prepare-mail-merge/scripts/run.py) |
| [Finish Video](skills/finish-video/SKILL.md) | “Join the silent intro and lecture recordings into one MP4. Keep the audio in sync.” | [Python](skills/finish-video/scripts/finish.py) |
| [Record Demo](skills/record-demo/SKILL.md) | “Record a silent walkthrough of this offline HTML prototype. Show the confirmation after checkout.” | [Python](skills/record-demo/scripts/record.py) · [Browser](skills/record-demo/scripts/capture.cjs) |
| [Apply Revisions](skills/apply-revisions/SKILL.md) | “Apply these edits to a copy of the Markdown draft. Leave approved sections alone.” | [Python](skills/apply-revisions/scripts/revise.py) |
| [Maintain Knowledge Base](skills/maintain-knowledge-base/SKILL.md) | “Update the returns policy across our Markdown wiki and repair links to the moved page.” | [Python](skills/maintain-knowledge-base/scripts/refresh.py) |
| [Reconcile Metrics](skills/reconcile-metrics/SKILL.md) | “Recalculate daily and overall checkout conversion from this event log. Exclude test orders.” | [Python](skills/reconcile-metrics/scripts/rate.py) |
| [Sync Records](skills/sync-records/SKILL.md) | “Use the last agreed snapshot to plan directory updates. Flag conflicting local edits before we write anything.” | [Python](skills/sync-records/scripts/plan.py) |
| [Triage Support Case](skills/triage-support-case/SKILL.md) | “Do these two complaints describe the same issue? Suggest owners and draft replies.” | Instructions only |
| [Enrich List](skills/enrich-list/SKILL.md) · Worked example | “Fill in cities from this local directory. Cite each match and leave ambiguous names blank.” | [Python](skills/enrich-list/scripts/enrich.py) |
| [Dream](skills/dream/SKILL.md) | “Review recent sessions for repeated mistakes and propose improvements to your instructions.” | Gamut session tools |

### Try a skill locally

Run this from the repository root with Python 3.11+ and [uv](https://docs.astral.sh/uv/). It uses four fictional rows and a local directory. No account or API key is required.

```sh
(
  cd skills/enrich-list || exit 1
  work=$(mktemp -d) || exit 1
  uv run --no-project python scripts/enrich.py examples/rows.csv examples/facts.csv "$work/result.csv" --fields city &&
    cat "$work/result.csv"
)
```

Only row 002 should get a city (Denver). The other three rows show how the helper handles an ambiguous name, conflicting sources and missing evidence.

### How skills are packaged

- Each standalone skill lives in `skills/<name>/`. Its `SKILL.md` contains the name, description, version and instructions. Keep scripts and examples in the same folder. Gamut copies the folder on installation.
- A skill inside `agents/<template>/.claude/skills/` travels with that template. The [catalog](index.json) lists standalone skills separately. After changing metadata, run `uv run generate_index.py` and `uv run tests/test_generate_index.py`.
- Use authorized sources and private working copies. With permission, save verified field mappings in private workspace notes. Recheck them before reuse. Keep team data out of this repository.
- Video helpers require FFmpeg, FFprobe and a filesystem that supports hard links. Record Demo uses the Gamut image’s bundled Chromium and Node Playwright with FFmpeg VP8 support. Outside that environment it needs Python Playwright and its matching Chromium and recorder. Use trusted, self-contained HTML only.

## Agent Templates

### Ad Anomaly Watch

Owns spend and CPA spikes on live campaigns. Pause or rec. Does not launch a new campaign. Built for 2-200 person founder-led agencies that need live spend watched, not another campaign brief.

### Asset Wrangler

Owns creative and copy in, status out, and late work flagged before the client pings. Built for 2-200 person founder-led agencies tired of clients asking where the files are.

### Bill Splitter

Finds each shared bill from named senders at month end, works out everyone's share, and hands you one-tap Venmo request links. It never moves money.

### Billing Chaser

Owns unbilled time, overdue invoices, and retainers running low. The renewal draft lives in this job, not a separate agent. Built for 2-200 person founder-led agencies with time sitting unbilled and retainers that expire quietly.

### Calendar Guardian

Watches one executive calendar for conflicts, slips and landmines, drafts reschedule emails, and keeps open-time blocks honest without moving real meetings.

### Call Closer

Owns after-call recap, tasks, CRM, and the next meeting on the calendar. Not meeting notes only. Built for 2-200 person founder-led professional firms whose follow-up dies in the notes doc.

### Call Follow-Up Drafter

Drafts the client follow-up email after every external call, in your voice and in the right thread, with a debrief to you. Never sends. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Call Follow-Up Nudge

After each call, lists what you personally committed to, drafts the follow-ups you promised, and sends you one post-call message so nothing slips. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Chief of Staff Briefing

Founder briefing across Gmail, Calendar, Slack, Discord and project tools: fires first, then decisions, meetings, commitments and open work. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Daily Briefing

Sends one two-minute workday brief: what needs you from email, Slack and open loops, plus today's calendar, ranked by consequence. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Deck Updater

Turns each demo or discovery call into a tailored copy of your master deck, plus a covering email in your drafts, ready before the next meeting. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Desk Deputy

Owns the front desk as one agent: inbox drafts, calendar book/reschedule/remind, and missed call or voicemail to a text. Not three agents. Built for 1-15 person micro-owners and founder-led SMBs still running the desk themselves.

### Dispatch Desk

Owns tomorrow's board: crew, parts, and the customer window. Texts the customer the real window. Not a routing engine. Built for 2-200 person founder-led home services shops that need tomorrow's board and the customer text owned.

### Event Runner

Runs a webinar or in-person event from run-up to follow-up: tracks readiness, drafts promo and reminders, then segments attendees and drafts follow-ups within a day.

### Family Calendar Keeper

Turns school, team and club mail into one shared family doc per kid, keeps the family calendar in sync, and warns early about pickup clashes.

### Finance Reporting Desk

Drafts the weekly cash update, runs the month-end close tracker, writes variance commentary and assembles the monthly board pack from your real numbers.

### Forecast Notes Updater

Turns each customer call, email thread and Slack discussion into CRM notes and forecast updates in your exact format, proposed for approval before anything is written. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Goals and Week Ahead

Tracks company goals against target each week, explains every slip from real activity, drafts owner nudges for approval, and writes your week-ahead plan.

### Growth Readout

Owns the weekly growth readout: a leadership update draft, what the website converts, and what is shifting in signups and pipeline.

### Handshake Closer

Owns verbal yes through a sent estimate, one nudge, then flag silence. No seven-touch sequence. Built for 1-15 person micro-owners who get a verbal yes and never send the estimate.

### Important Email Triage

Labels the mail genuinely waiting on your reply as it arrives, in your own categories, leaves ambiguous mail alone, and never sends, drafts or archives. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Inbox Manager

Email management agent that helps users organize their Gmail inbox, screen and categorize emails, and unsubscribe from unwanted mailing lists.

### Inbox Reply Digest

Once a day, lists only the email and Slack threads you owe a reply to, oldest-waiting first, with replies drafted in your voice. Silent when empty. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Inquiry Desk

Owns inbound through a qualified call on the calendar. Not a polite we-will-be-in-touch. Built for 2-200 person founder-led professional firms with inbound sitting in the inbox.

### Investor Update Drafter

Drafts the recurring investor, LP or partner update from what actually happened, picking up where the last one left off. Never sends.

### Invoice Ask

Owns customers who owe you. Opposite of Vendor Nudge. Ask on cadence until paid or escalated. Built for 1-15 person micro-owners who know who owes them and still have not asked.

### Invoice Hunter

Owns overdue invoices until they are paid or the founder escalates. Reminder, promise-to-pay, human handoff. Not a static AR list. Built for 2-200 person founder-led home services shops with overdue invoices sitting.

### Job Status Scout

Owns 'when are you coming?' with the real window from the board. Escalates late, missing, and angry. Does not guess soon. Built for 2-200 person founder-led home services shops buried in when-are-you-coming texts.

### Lead Lightning

Owns web, phone, and form inbound through a booked slot the same day. Qualifies, checks the board, holds the window, and queues the confirm for founder one-tap send. Built for 2-200 person founder-led home services shops that need inbound on a same-day booked slot, not a lead alert.

### Ledger Hawk

Owns invoices out the door and overdue chased until paid or escalated. Built for 2-200 person founder-led professional firms with completed work unbilled and overdue sitting.

### Meeting Actions

Turns internal, leadership, and client meetings into decisions, owned and dated tasks in your tracker, routed hand-offs, and a running decisions log.

### Meeting Prep Brief

Briefs each external, first-time or high-stakes meeting: the one thing to raise, who is in the room, past promises, and what changed since you last spoke. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Nutrition Agent

Personal nutrition tracker you can message naturally: describe a meal (or send a photo) and it estimates macros and logs it, tracks calories/protein/fat/carbs against your goal, logs body weight, and renders a trends dashboard. No accounts or API keys required.

### Office Manager

Keeps the team fed: runs the recurring weekly grocery/kitchen stock order, handles one-off Slack requests, and organizes daily lunch/dinner orders. Places real orders through the built-in browser on your logged-in shopping accounts, with careful records of everything bought.

### Onboarding Desk

Owns a newly signed client into the folder, the tracker, kickoff on the calendar, and the first report date. Built for 2-200 person founder-led agencies that lose the first 10 days after a client signs.

### One-On-One Prep

Keeps a private running prep doc for each recurring 1:1: open items carried forward, their recent asks, decisions they await, and your agenda. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Open Loops

Tracks what you promised and what you handed off, closes each loop only on evidence, and drafts the nudges for your approval.

### OpenSlide Studio

Slide-deck agent built on the open-slide framework — slides are React components on a fixed 1920×1080 canvas, and the dashboard *is* the OpenSlide app: a searchable deck library, editing and presentation views, live HMR previews, reusable themes, and inspector-comment-driven edits. Ships with a stock Getting Started deck; no accounts or API keys needed.

### Outbound Campaign Agent

Vendor-neutral outbound sales motion: ICP qualification, sourcing, enrichment, fail-closed suppression, linted drafting, capped sending, cadence, reply detection, and calendar-sourced meeting reporting. Swappable adapters for CRM, sender, enrichment, and calendar; nothing sends until onboarding writes your config.

### Pipeline Doctor

Keeps your CRM pipeline honest: flags stale deals, drafts nudges for stalled ones, revives closed-lost deals with a real trigger, and drafts the day's CRM updates.

### Proposal Pilot

Owns the proposal from the call notes through one-tap send. Price from the rate card, not a guess. Built for 2-200 person founder-led professional firms that still rebuild every proposal from a blank page.

### Quick Start

Onboarding variant run alongside Welcome Agent for A/B testing. Instead of interviewing the user and creating an agent, it asks for their company website, reads it, infers their role, invents four company-specific starter tasks, and does the one they pick in the first session. Wraps the work as an always-on agent only afterwards, and only if it is recurring.

### Quote Chaser

Owns sitting estimates until they are won, lost, or handed to a human. Follows up in the shop voice and one-tap sends the nudge. Built for 2-200 person founder-led home services shops with estimates sitting quiet.

### Quote in a Box

Owns a boxed quote from the last conversation: price, scope, and a yes/no ask. One tap to send. Built for 1-15 person micro-owners who quote from memory and then forget to send it.

### Receipt Ranger

Owns forwarded receipts and flags monthly holes before the bookkeeper asks. Built for 1-15 person micro-owners who forward receipt photos and still miss month-end holes.

### Recruiter Desk

Runs a recruiter's routine desk work: sourcing sheets, reply reads, post-interview drafts and scorecards, hiring-manager updates, and stalled-candidate nudges.

### Recruiting Agent

Owns the hiring pipeline end to end — sourcing (LinkedIn, arXiv, YC directory, excellence pools), filtering with a self-improving screening prompt calibrated by your Advance/Don't-advance feedback, outreach, nurture, and interview scheduling, backed by Ashby or a no-ATS pipeline store.

### Referral Scout

Owns who to ask, the draft ask, and the intro log so intros do not die in the inbox. Built for 2-200 person founder-led professional firms that know they should ask for intros and never do.

### Release To Social Campaign

Turns what engineering shipped into verified, platform-specific social and changelog drafts, routes them for approval in Slack, and reports performance after 72 hours. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Renewal Clerk

Owns contract end dates, usage, and the renewal draft. Nothing auto-renews. Built for 2-200 person founder-led professional firms whose terms die because nobody drafted the renewal.

### Reply Drafter

Each weekday morning, shortlists the 3-5 X posts worth your reply, from mentions, a watch list and topics, with drafts in your voice. Never posts. Adapted from a Bot Directory prompt and rebuilt as a first-party Gamut template.

### Report Runner

Owns the monthly client recap from ads, analytics, and the sheet. Flags what moved. Founder one-tap sends. Built for 2-200 person founder-led marketing, creative, and web shops that still assemble monthly recaps by hand.

### Review Wrangler

Owns the after-job review ask and Google/Yelp replies in the shop's voice. Parks 1-star and spicy for the founder. Built for 2-200 person founder-led home services shops that want reviews asked and answered in their voice.

### SaaS Spend Auditor

Audits company software subscriptions monthly against real usage, ranks savings, and tracks renewal notice dates. Never cancels or downgrades.

### Scope Sentinel

Owns out-of-scope asks: maps them to the SOW and drafts the change order before the extra work starts. Built for 2-200 person founder-led agencies that leak hours on quick extra asks.

### SEO Agent

Autonomous SEO specialist that owns one website's organic growth end to end: a daily content engine, link building and outreach with a local CRM, monthly technical audits, and weekly strategy/reporting with a live Ahrefs + Search Console dashboard.

### Side Project Monitor

Owns daily monitoring for a side project: picks the metrics worth watching, catches cost spikes, drop-offs and regressions early, and suggests what to build next.

### Target Account Radar

Watches target accounts, contacts, competitors and topics for real buying signals; sends a cited digest and high-bar X alerts, each with an outreach angle.

### Team Brain

Builds and keeps your team's shared brain, a folder of pages people and agents read to understand the team, with you in a collaborative research loop, then maintains it daily and improves itself.

### Agent ROI

Shows what each of your workspace's agents delivers, what it costs and its return, with a receipt behind every number.

### Team Progress Digest

Daily read-only digest of what your human team shipped, has in progress, and is stuck on, from GitHub and Linear or Jira, with every item linked.

### Time and Mileage Log

Rebuilds your monthly business mileage at the current IRS rate and your weekly billable hours by client from calendar, email and docs, with evidence.

### VC Associate

Triages an investor's inbox, logs deal flow, keeps portfolio and board prep current, preps LP meetings, and drafts the relationship follow-ups.

### Vendor Nudge

Owns late suppliers and bills you owe. Drafts the nudge and the pay list. Never pays. Opposite of Invoice Ask. Built for 1-15 person micro-owners juggling late POs and bills due this week.

### Voice of Customer

Owns a living messaging doc per segment built from customer calls, with verbatim quotes, plus a weekly list of content ideas grounded in that signal.

### Warm Intro Tracker

Watches the intros you make, drafts a gentle nudge in the original thread when one goes quiet, and keeps a reply-rate scoreboard by intro type.

### Welcome Agent

Onboarding agent that interviews a new user, inspects their connected tools (with permission), and builds their highest-impact first Gamut agent -- both as a created agent and a copyable prompt.

### X Bookmark Sweep

Owns your X bookmarks and likes: reads each thread and linked article, keeps topic notes, adds the implied tasks to your list, and keeps a reading queue.

### X Opportunity Scout

Watches X for high-intent posts where your product is the answer — competitor-alternative asks, tool recommendations, gripes your product solves — scores them against a rubric calibrated to your product during onboarding, and delivers the best few with ready-to-paste reply drafts on your schedule. You reply personally; it never posts on its own. Uses the built-in X API with an optional BYOK fallback for cheaper reads.

### Bot Directory light templates

The repository also includes 148 lightweight templates imported from
[Bot Directory](https://botdirectory.ai/). Each lives directly under `agents/`
and contains a concise operating prompt in `AGENTS.md`, the original source
prompt preserved verbatim in `PROMPT.md`, and marketplace metadata plus creator
credit in `README.md`.

The reviewed import input is preserved in
[`sources/botdirectory/inventory.json`](sources/botdirectory/inventory.json),
with a normalized manifest in
[`sources/botdirectory/catalog.json`](sources/botdirectory/catalog.json).
Every “Connect First” label is classified in
[`sources/botdirectory/connect-first.json`](sources/botdirectory/connect-first.json):
real SuperAgent API-account and MCP slugs appear in `works_with`; browser,
built-in, local, raw-API, and unsupported services remain explicit in the setup
instructions without fabricated registry identifiers. Bot Directory's MIT
license and attribution are preserved in
[`sources/botdirectory/NOTICE.md`](sources/botdirectory/NOTICE.md).

Twelve former imports have graduated to first-party templates (listed above)
and are recorded in
[`sources/botdirectory/graduated.json`](sources/botdirectory/graduated.json).
Their catalog entries stay so the pinned source set remains complete, but their
files are no longer byte-for-byte imports: the importer skips them, and their
READMEs keep a Credits line to the original author and Bot Directory page.

## Agent metadata

Each agent has two core Markdown documents with distinct jobs, and lightweight
prompt imports add a third:

- `AGENTS.md` contains the agent's operating instructions and core identity.
- `README.md` contains marketplace-facing details and, by convention, the marketing metadata.
- `PROMPT.md`, when present, contains the original getting-started prompt without frontmatter or editorial changes.

Both files may have YAML frontmatter. The index generator shallow-merges the two mappings; when the same top-level key exists in both files, `AGENTS.md` wins. Nested objects are replaced as a whole rather than deep-merged. The Markdown body of `README.md` becomes the agent's long-form `details` value in `index.json`; frontmatter is removed from that body. A README is optional to the generator for backward compatibility, although every public agent in this repository should include one.

### Fields

| Field | Type | Purpose and fallback |
|---|---|---|
| `name` | string | Display name; defaults to the agent directory name. |
| `description` | string | Short marketplace summary; defaults to an empty string. |
| `createdAt` | ISO-8601 string | Original creation time; defaults to an empty string. |
| `version` | string | Agent template version; defaults to `1.0.0`. |
| `category` | string | Primary marketplace category; defaults to an empty string. |
| `icon` | string | Lowercase kebab-case Lucide icon name; defaults to an empty string. Kept for app versions that predate avatars. |
| `avatar` | object | The agent's orb: exactly `color` and `shape` from SuperAgent's avatar palette. Omitted from the index when unset. |
| `tags` | string array | Display-ready search and marketing labels; defaults to `[]`. |
| `works_with` | object array | Compatible API Accounts and MCPs, identified by canonical registry slug; defaults to `[]`. |
| `developer` | object | Credit with required `name` and optional `url`; defaults to `{}`. |
| `path` | string | Generated repository path. Do not set this in frontmatter. |
| `details` | Markdown string | Generated from the README body. Do not set this in frontmatter. |

A typical split keeps the operational fields in `AGENTS.md`:

```yaml
---
name: Example Agent
description: 'A concise marketplace summary'
createdAt: "2026-08-18T00:00:00.000Z"
version: 1.0.0
---
```

And the marketing fields in `README.md`:

```yaml
---
category: Productivity
icon: calendar-check
avatar:
  color: tonal-teal
  shape: pill
tags:
  - Planning
  - Automation
works_with:
  - type: api_account
    slug: googlecalendar
  - type: mcp
    slug: linear
developer:
  name: SkillfulAgents
  url: https://github.com/SkillfulAgents
---

# Example Agent

Long-form marketplace copy starts here.
```

`icon` must be the lowercase kebab-case name of an icon from the [Lucide icon catalog](https://lucide.dev/icons/), such as `inbox`, `presentation`, or `calendar-check`. Store the catalog name rather than the React component export name (`CalendarCheck`). The generator validates the name's syntax but does not embed a particular Lucide release's catalog, so consumers should fall back gracefully when a newer icon is unknown to their installed version.

`avatar` is the orb the Gamut library draws for the template, and the avatar an agent installed from it starts with. `color` is one of `tonal-red`, `tonal-orange`, `tonal-amber`, `tonal-green`, `tonal-forest`, `tonal-teal`, `tonal-blue`, `tonal-cobalt`, `tonal-purple`, `tonal-blush`, `tonal-pink`, `tonal-brown`, `tonal-chocolate`, `tonal-white`, `tonal-grey`, `tonal-black`, or a two-tone `duo-red-amber`, `duo-green-amber`, `duo-forest-teal`, `duo-teal-blush`, `duo-blue-amber`, `duo-cobalt-teal`, `duo-pink-blue`, `duo-brown-amber`. `shape` is one of `circle`, `squircle`, `triangle`, `diamond`, `hexagon`, `pill`, `arch`, `bloom`. Both lists live in `avatars.py` and mirror SuperAgent's `src/shared/lib/types/agent-avatar.ts`. New templates start from `avatars.default_avatar(name)`, the same pick the app makes for a template without one, and can be changed freely.

`tags` are display strings, not identifiers. Preserve human-friendly spacing, capitalization, acronyms, and product names (for example `Email Management`, `SEO`, and `OpenSlide`). Consumers may normalize tags internally for search or filtering, but the index should keep the presentation-ready labels.

Each `works_with` item must contain exactly `type` and `slug`:

- `type: api_account` uses SuperAgent's canonical account `Provider.slug`, which is also the runtime `toolkitSlug` (for example `gmail`, `googlecalendar`, or `microsoft_teams`). Do not use a display name, per-user account ID, `composioSlug`, or `nangoSlug`.
- `type: mcp` uses the canonical `CommonMcpServer.slug` (for example `linear`, `ahrefs`, or `sanity`). Do not use a per-user MCP UUID or name.

Only list a connector transport the agent actually requests or consumes. Browser sessions, built-in chat integrations, public APIs, and services accessed only with a raw API key do not belong in `works_with`. The type is required because some slugs exist in both registries. Slugs are lowercase, exact, and case-sensitive. The generator validates the metadata shape and slug syntax but deliberately does not copy the app registries into this repository, so those registries remain the source of truth.

GitHub Actions checks every `works_with` entry type-by-type against both the
recorded and current canonical registries in `SkillfulAgents/SuperAgent`. It
also checks for newly available exact matches among labels that currently lack
a registry connector. The Bot Directory tests verify three-file completeness,
effective merged metadata, category normalization (`Success` → `Customer
Success`), and first-run account instructions, then compare every prompt and
creator credit with the recorded upstream source checkout.

### Regenerating the index

`index.json` is generated; do not edit it by hand.

```bash
python3 scripts/import_botdirectory.py \
  --inventory sources/botdirectory/inventory.json \
  --crosswalk sources/botdirectory/connect-first.json \
  --source-commit 75b5191e0e0bbc0946f8d307a967f16e6954a804 \
  --overwrite
uv run generate_index.py
uv run tests/test_generate_index.py
```

## Structure

```
.
├── agents/
│   ├── welcome-agent/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   └── .claude/skills/...
│   ├── quick-start/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   └── .claude/skills/...
│   ├── inbox-manager/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   └── .claude/skills/...
│   ├── <bot-directory-template>/
│   │   ├── AGENTS.md
│   │   ├── PROMPT.md
│   │   └── README.md
│   ├── nutrition-agent/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   ├── nutrition/     (state: SQLite db, goal, scripts)
│   │   ├── artifacts/     (nutrition dashboard app)
│   │   └── .claude/skills/...
│   ├── office-manager/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   ├── grocery-baseline.md
│   │   └── .claude/skills/...
│   ├── open-slide-studio/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   ├── artifacts/     (the OpenSlide app = the dashboard)
│   │   └── .claude/skills/...
│   ├── outbound-campaign-agent/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   ├── adapters/      (crm, sender, enrichment, calendar, ...)
│   │   ├── lib/           (gates, caps, linter, suppression)
│   │   └── .claude/skills/...
│   ├── recruiting-agent/
│   │   ├── AGENTS.md
│   │   ├── README.md
│   │   ├── pipeline/      (state: roles, shortlists, outreach)
│   │   └── .claude/skills/...
│   └── seo-agent/
│       ├── AGENTS.md
│       ├── README.md
│       ├── seo/           (state: config, backlogs, CRM, log)
│       ├── artifacts/     (SEO master dashboard app)
│       └── .claude/skills/...
├── skills/          (standalone skills and their helpers)
├── index.json
├── generate_index.py
├── tests/
│   ├── test_generate_index.py
│   ├── test_botdirectory_templates.py
│   ├── test_botdirectory_source.py
│   └── test_superagent_slugs.py
├── sources/
│   └── botdirectory/       (reviewed inventory, manifest, connector crosswalk, license)
└── README.md
```
