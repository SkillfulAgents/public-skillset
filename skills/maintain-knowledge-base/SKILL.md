---
name: maintain-knowledge-base
description: "Update repeated wording or fix broken links across Markdown knowledge base pages, wikis and handbooks. Stage changes for review."
metadata:
  version: "0.1.0"
---

Find the current docs root, approved change and publication exclusions in the project guide. Check a page and its backlinks. For hosted wikis, work from an authorized Markdown export, verify link targets and flag unsupported embeds. With only rich text, propose edits in the native editor instead of converting the wiki blindly.

From this skill directory run Python 3.11+ against the original tree and a new sibling directory. Repeat options for multiple rules. Paths in options are relative to the tree root.

```sh
python scripts/refresh.py /work/docs /work/changes --exclude archive --move old.md guide/new.md --claim 'Wait 5 days.' 'Wait 7 days.'
```

Each claim matches an exact full line. Each move retargets simple relative inline links to an existing page, preserving fragments and queries. Skips fenced code, single-line inline code in links, quoted lines, front matter and images. Exclude private and historical folders explicitly. Use a Markdown parser for complex nesting, multiline markup, reference links and HTML.

Add `--patch` to also write `changes/update.patch` for review from the parent of the docs folder. Use `git apply --check` there before considering any changes.

Review `changes/manifest.json` (changed paths mapped to claim and link counts) and sample diffs. Check authority and audience before propagating claims. Unlisted wording stays untouched. Verify source versions before separately authorized publication.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Replace the approved returns policy line throughout our Markdown help center. Skip the archive.
- Repair relative links after the installation guide moved. Preserve links to individual headings.
- Stage the new office hours across campus handbooks. Show the patch before anyone publishes it.
