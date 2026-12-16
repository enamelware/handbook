# Changelog

What changed in each version of the handbook, newest first. Versions before 2.0.0 are in the git history.

## 2.0.1 (16 December 2026)

Four small fixes found while using 2.0.0.

- **Enamel updates have one name.** The issue that updates an app's copy of Enamel is now called "Update Enamel to <version>" everywhere, the name Kettle Video already uses. It was "Bring in Enamel <version>".
- **An approved issue is the approval.** When an issue you approved clearly asks for a change somewhere normally protected, such as an app's copy of Enamel, the builder makes exactly that change and says so in its report, instead of stopping to ask. Everything the issue doesn't name stays protected, and the workflow's own settings files always do.
- **Fewer questions when commenting.** Comments on a repo's own issues, such as the result of a series review, no longer trigger the question meant for other repos' issues.
- **Fewer questions when progress is updated.** An issue's progress comment is now always updated through `enamelware-board`, which is already allowed. Other direct changes through GitHub's API still ask first.

**What each repo must do:** update the plugin. No settings change.

## 2.0.0 (11 December 2026)

The handbook now brings the whole workflow, not only the rules. Every Enamelware repo can run one shared copy of it instead of keeping its own.

### What moved into the plugin

- **The commands:** /enamelware:draft, /enamelware:next and /enamelware:tidy.
- **The helper agents** that build, fix, finish and check each issue.
- **The agent guard,** which keeps those helpers to safe commands and to the files they may change, and asks first before a push that names its target.
- **The workflow scripts,** such as `enamelware-board` and `enamelware-check`.

### What's different in how work runs

- **Lighter sessions:** /enamelware:next only coordinates. A fresh helper does each build, fix and review.
- **Nothing lost on a stop:** helpers save their work to GitHub as they go, so the next one carries on from there.
- **Leaner:** work stays within what was asked. Drafts don't outgrow their brief, builders add nothing extra, and ideas go in a short "Later" list.
- **Designs:** an issue can carry a snapshot of a Penpot design, which is then what gets built.
- **Gaps in Enamel and new handbook rules** are each filed as their own issue, so they don't get lost.

### What each repo must do

**Nothing changes by itself.** A repo that updates the plugin keeps its own /draft, /next and /tidy until it switches. The skills do update straight away.

To switch, follow [Adopting the plugin](https://github.com/enamelware/handbook/blob/main/docs/repo-setup.md#adopting-the-plugin) in `docs/repo-setup.md`: add the permission rules and one settings file, add a short section to `CLAUDE.md`, and delete the repo's own copies. Drafts for Kettle Video and Enamel are in [docs/v2-migration](https://github.com/enamelware/handbook/blob/main/docs/v2-migration/README.md).

**The old copies stop being updated.** Commands, agents, guards and workflow scripts kept in each repo get no more fixes: those now happen only here.
