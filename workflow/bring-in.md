<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Drafting an "Update" issue

Only for a repo whose settings say `otherRepo.role` is `upstream` and `otherRepo.draftBringIn` is `true`, when the other repo's newest release tag is newer than the one in `otherRepo.pinFile`.

1. Look for an issue already: `gh issue list --state all --search "Update <name> to <version> in:title" --json number,title,state` (`<name>` is `otherRepo.name`). If one exists, note it for the report and stop.
2. Read the changelog of every version newer than the pin (`enamelware-peek show <tag>:CHANGELOG.md`).
3. Create one issue, written as /enamelware:draft writes public tickets (its headings, project voice, nothing private, "each test device", never a device's name): title `Update <name> to <version>` (the newest version covers all the newer ones), the label `otherRepo.bringInLabel` if set, and a size label by the handbook's definitions. The Problem and Proposal summarise each changelog entry newer than the pin in plain language: what changes, whether anything was renamed or removed, and what the other repo says this repo must do. The Proposal names the copy's folder and the pin file as what changes (that is what lets the builder write there). "Done when": the copy matches the new tag, the pin names it, and this repo follows the changes.
4. `enamelware-board add N`, then `enamelware-board status N Drafted`. Never upgrade there and then, nor inside another issue: the person moves it to Ready for dev like any other.
5. Note it for the final report: `<tag> is out: drafted #N Update <name> to <version>` (or `already drafted as #N`).
