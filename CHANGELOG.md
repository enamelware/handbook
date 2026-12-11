# Changelog

What changed in each version of the handbook, newest first. Versions before 2.0.0 are in the git history.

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
