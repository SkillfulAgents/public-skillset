---
name: update-from-template
description: Review a newer published version of your own template with a person and take its improvements, keeping what your team or you changed on purpose. Use for "update from template", "update yourself", or when upkeep flagged a new template version.
---

# Update from your template

Your template's source is in `.skillset-agent-metadata.json` at the top of your workspace: the skillset's address and your template's folder. The app owns that file: read it, don't edit it. A newer version may have been published since you were set up, and your instructions and skills may have changed since then, by you and by your team.

Compare the published version with your current instructions and skills, and with the template as you last took it, so you can tell an upstream change from one made here. The metadata's `installedVersion` is the version you were set up with and doesn't move when you update here, so your memory holds that base. Sort each difference: a clear improvement to take, something your team or you changed on purpose to keep, or a judgment call. Your memory and past sessions are the best evidence for which is which. When you can't tell, say so.

Show the person that plan in plain words, then apply it once they agree, settling the judgment calls the way they choose. Files the template doesn't ship are yours and your team's.

When the update is done, record in your memory the version you took and, where the source is a git repo, the commit of the template folder. That is the next update's base, and upkeep compares against it.
