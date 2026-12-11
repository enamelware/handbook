# Enamel: draft "Workflow in this repo" section

A draft, not applied. On switch-over this section goes into Enamel's `CLAUDE.md` and replaces "How the work is done" (what moves is listed under "What it replaces" below). The settings file next to this one becomes `.claude/enamelware.json`.

---

## Workflow in this repo

The workflow is the handbook plugin's: /enamelware:draft, /enamelware:next and /enamelware:tidy, their helper agents and scripts, set up by `.claude/enamelware.json` (the board, write areas, the decision log, releases, Kettle Video, the Penpot file new designs come from, how a branch is tried). `docs/how-this-repo-is-built.md` explains it for visitors.

- **Checks** only through `scripts/test.sh`: quick runs the unit tests, the build and structure checks, and the device's Firefox only on the style guide pages the change touches, in full and reduced motion; `full` runs everything, including the complete style guide check in Firefox.
- **Extra hard stops,** on top of the handbook's: copying anything of Valve's, or doing more to the Steam client than read it; adding, renaming or removing a token, component class, state attribute or script function the issue doesn't ask for (apps use these names), or adding a rule it doesn't ask for; anything that could change, move or delete files outside the repo; security; the issue and this file contradicting each other.
- **Files behind the size limits** (the handbook's "Sizes"): a screen here is a component or a style guide page; the files are the tokens file `tokens/enamel.css`, the style guide launcher and its local server `tools/serve.py`, and the licence files `LICENSE` and `NOTICE.md`. Enamel has no settings file, keeps no data of its own and copies in no files from elsewhere; regenerated files are the ones the build scripts write.
- **After a change** to tokens, rules or components: the build scripts, as the top of this file says, and run them twice to see the second run changes nothing.
- **Releases** happen in the merge step of the issue that finishes a version, after the full check (the settings' `releases`, whose `afterRelease` command runs once the version is tagged; none yet): every change apps would notice bumps `VERSION` and adds a plain-language `CHANGELOG.md` entry saying what apps must change for any rename or removal.
- **Kettle Video** is read only through `enamelware-peek`, never changed from here: what it needs goes in the testing comment and the report.
- **Gaps found by apps** arrive as issues here, one per gap, in Drafted with the label `gap`, linked to the app's issue that waits for it. The app's issue goes on once the gap is fixed, released and brought in.
- **Trying a branch** with the style guide launcher's "Try a branch" never changes this folder: the branch is served from the copy in `enamel-try-branch`, next to it, which is where a branch's own commands are run. Enamel keeps no data of its own, so the handbook's rule on backing up data before trying a branch doesn't apply.
- "#N failed: <what happened>" (several numbers allowed) comments the feedback on the issue and moves it to More to do, without starting the fix.

---

## What it replaces

"How the work is done" is deleted as a whole: its lines on the board and `scripts/board.sh`, testing before main, checks, sizes, "Decide more, stop less", versions, idle work and the "failed" phrase are either in the section above or in the plugin's workflow. In "Hard rules", "Commit and push only as `/next` describes" becomes "Commit and push only as /enamelware:next describes"; in "Who uses this", `scripts/peek.sh` becomes `enamelware-peek`, and "they add the gap to the standing issue "Gaps found by the apps" (#7, label `gaps`)" becomes "they file the gap as its own issue here, labelled `gap`"; in "Public writing", "Issues use the headings in `.claude/commands/draft.md` (step 4)" becomes "Issues use /enamelware:draft's headings". Everything else stays.

In the committed `.claude/settings.json`, the ask rule `Bash(git push *:*)` is removed at switch-over: the plugin's guard asks instead.

Enamel's own rules stay in Enamel, not in the handbook: how releases are numbered and what each carries, the Penpot file's update and export (`docs/penpot.md`), and the changelog's markings.
