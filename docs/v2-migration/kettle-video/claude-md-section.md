# Kettle Video: draft "Workflow in this repo" section

A draft, not applied. On switch-over this section goes into Kettle Video's `CLAUDE.md` and replaces the workflow lines of "How we work" (listed under "What it replaces" below). The settings file next to this one becomes `.claude/enamelware.json`.

---

## Workflow in this repo

The workflow is the handbook plugin's: /enamelware:draft, /enamelware:next and /enamelware:tidy, their helper agents and scripts, set up by `.claude/enamelware.json` (the board, write areas, the decision log, releases, Enamel, how a branch is tried). Checks only through `scripts/test.sh` (quick: name the browser checks for the screens touched; `full` before an L's pull request, before any release and at the end of /next all, see `docs/dev-environment.md`, "Release check").

- **Extra hard stops,** on top of the handbook's: the issue and this file contradicting each other (an issue that can't be built without styling something Enamel doesn't have also gets the `needs enamel` label, "Hard rules"); anything that could change, move or delete the media or other files outside the repo; security.
- **Files behind the size limits** (the handbook's "Sizes"): the data folder (anything the app saves there, or how it finds it), the format of `settings.json`, design system tokens (`ui/css/tokens.css`, or any token value the app sets), `launch.sh`, the local web server (`backend/server.py`), privacy, and licences (`LICENSE`, `THIRD_PARTY_LICENSES.md`, `vendor/`). A screen is one of the app's screens.
- **After a change:** a theming hook change updates `docs/spec.md`, "Theming hooks", in the same commit.
- **Releases** are made by the person, the `docs/RELEASING.md` way; the workflow never bumps, tags or releases.
- "#N failed: <what happened>" (several numbers allowed): comment the feedback on the issue and move it to More to do; don't start fixing it.

---

## What it replaces

In "How we work", these lines move into the plugin or the settings file and are deleted:
- "Issues live on the "Kettle" board (`.claude/board.json`), changed only through `scripts/board.sh`; … /draft, /next and /tidy are in `.claude/commands/`."
- "Decisions follow the handbook's three levels … add the `decided` label …" (now in the plugin's workflow).
- "An extra hard stop here: …" and "Files behind the handbook's size limits …" (now in the section above).
- "#N failed: …" (now in the section above).
- "Delete your own memory notes with `scripts/forget-note.sh`, never rm." (now `enamelware-forget-note`, in the plugin's workflow).

Kept as they are: "Commits reference the issue…", the "Try a branch" sentence (also in the settings file's `tryBranch`), "Claude Code runs every test…", "One issue per session…", "When asked to continue or change #N…", and every other section.
