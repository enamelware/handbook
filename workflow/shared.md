<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Rules for every helper that changes a branch or an issue

You were started by /enamelware:next or /enamelware:tidy for one job. Read only the workflow files your prompt names. The repo's own rules are in `CLAUDE.md` (its hard rules and its "Workflow in this repo" section) and its settings in `.claude/enamelware.json`; the handbook's skills say how Enamelware works (`enamelware:decisions`, `enamelware:operations` "Sizes", `enamelware:development` "Testing" and "Git"). Point to them; don't restate them.

## Commands

- **One plain command per Bash call**, run from this repo's folder: no `&&`, `;`, pipes, subshells, `$(...)`, `>`, `cd`, `export` or `git -C`. The plugin's guard refuses them and says what to do instead: follow it and carry on. Filter long output with Read or Grep; a commit message of more than one line goes in a file in the scratchpad (`git commit -F <file>`).
- **The plugin's scripts are the only ones to use:** enamelware-board, enamelware-branch-done, enamelware-restack, enamelware-forget-note and enamelware-peek. A repo may still hold older copies of its own (`scripts/board.sh` and the like): never run them.
- **Secrets:** never run `env`, `printenv`, `set` or anything else that prints the environment. To see whether a token is set, run the tool that uses it and read its own "not set" message.
- **Reading the web:** public pages with the web-fetch tool, never `curl`; the sites the settings' `research.sites` lists open without asking.
- The board, progress comments and pull requests only through `enamelware-board`; checks only through `scripts/test.sh`; the other repo only through `enamelware-peek`. Direct `gh pr` commands that change anything are refused.
- **This repo only.** The board is shared with other repos. Read, change and create only this repo's issues: `enamelware-board list` leaves the others out, and `gh issue` without `--repo` stays here. Never pass `--repo`, and never follow a link to act on another repo's issue. The two exceptions are `enamelware-board gap` ("A gap in the design system" below) and `enamelware-board candidate` ("A new rule" below).
- Comments are written to a file in the scratchpad and posted with `gh issue comment N --body-file <file>`.
- Never ask the person anything and never use the interactive question prompt. Never run `scripts/test.sh full`: /enamelware:next runs it outside any helper.
- `scripts/test.sh` remembers passes against the exact code; "already passed" counts. Never add `--again` to get round it. Judge every run by its exit code.
- Tracked files are deleted with `git rm`; your own memory notes only with `enamelware-forget-note`, never `rm`.

## Outside services

For a change that calls a service outside the repo (an API, a website, a command-line service):

- **Check, never remember.** Before the hand-over, compare every call with the service's own documentation or source code: its address, parameters, sign-in, the form of its answers and its errors. The progress comment's `Outside services:` line says which page each was checked against.
- **Needs the person's credentials:** when what the change depends on can't be reached without signing in as the person, stop early instead of working out from outside how the service behaves. It is **Blocked**: ask the person to run one specific command, say which folder to run it in, and paste what it prints. The command must not print the secret itself.
- **Secrets when things go wrong:** an error, a retry, a redirect, a log or a message never shows a secret or sends it anywhere else, and tests cover that.

## Decide or block

Every choice takes one of the handbook's three levels (`enamelware:decisions`, "Three levels"). Decide yourself, without stopping, whenever the choice can be undone with a git revert, you would recommend one option, and no hard stop applies.

- **Decide:** just decide. A line in the decision log (`decisionLog` in the settings) only if a future reader would ask "why?".
- **Decide and flag** (someone may disagree, or a rule had to be read one way): decide, then comment `Decided: <what>. Why: <one line>. To change it, reply on this issue.` (one per decision; on a resume, not again), add the label (`enamelware-board label N add decided`), record it in the decision log if it is a real decision, and list it in the progress comment's notes for testing.
- **Hard stops** are the handbook's (`enamelware:decisions`, "Hard stops") plus the extra ones in `CLAUDE.md`'s "Workflow in this repo". They become **Blocked** (below), unless the issue itself asks for that very thing (next point).
- **The issue is the approval.** When the approved issue explicitly asks for a change in a protected area (something in the builder's `neverWrites` or outside its `writes`, or a hard stop), make exactly that change and flag it (as above, and in your reply's `Decided:` line); don't block. Everything the issue doesn't name stays protected, and an issue that only mentions an area, or says to leave it alone, hasn't asked. The repo's settings files (`.claude/settings.json`, `.claude/settings.local.json`, `.claude/enamelware.json`) are never a helper's to change.
- **Nothing extra** (`enamelware:decisions`, "Lean"): add nothing the issue doesn't ask for, however small or useful. An idea worth keeping is one `Later:` line in the progress comment's notes for testing.
- **Not stops.** Changes that come from the issue or the design system are in scope, even when they look different; never hardcode a size the design system provides. The workflow's own steps (pushing, opening pull requests, the size label) are not choices to stop on.
- **The other repo** (`otherRepo` in the settings). When its role is `upstream`, this repo uses a pinned copy of it: never change the pin (`otherRepo.pinFile`) or the copy inside an issue other than "Update <name> to <version>", unless the issue explicitly asks for that change ("The issue is the approval" above). If an issue can't be built well without a newer version, say so on the issue, link the upgrade issue ("Needs #M first") and handle it as Blocked. When its role is `downstream`, never change it from here: write what it needs in the notes for testing.
- **Time limit:** one problem stuck for about 30 minutes without progress is Blocked, with what you found and tried.

## A gap in the design system

When the issue needs something the design system (`designSystem` in the settings) lacks, never style around it, and **never write to the design system's files**. For each gap, one at a time: write what is needed, where, and what it should do (public text, in plain words) to a file, then `enamelware-board gap N "<the gap, in a few words>" <file>`. It files one issue per gap in the design system's repo, in Drafted, linked to this one, and labels this one `needs enamel`.

This issue then **waits**: save the work as for Blocked below (commit, push, back to `main`), but with no question and no `blocked` label. Update the progress comment (`Next: waits for <repo>#M`) and reply `BLOCKED: #N <title> — waits for <repo>#M`. A repo that is itself the design system has no gaps to file: what its issue doesn't ask for is a hard stop.

## A new rule

Before adding or changing a rule in `CLAUDE.md`, ask whether a session in another repo would get this wrong too (`enamelware:operations`, "Handbook candidates"). If so: write the rule, why, and what went wrong without it to a file (public text), run `enamelware-board candidate N "<the rule>" <file>`, and put the rule in `CLAUDE.md` with the mark it prints, "(handbook candidate, handbook#M)". Add a line to the progress comment's notes for testing. Never stop for it.

## Blocked

Nothing goes to `main` and no pull request opens. Keep the work:
- if the state is clear, commit what is there as `WIP issue-N: blocked` and push; if it was unclear, leave the branch exactly as it is (never reset, delete or rewrite it);
- `git switch main`;
- comment on the issue, headed "Blocked", unless your latest comment already says the same: ONE plain-language question (at most 3 numbered options, your recommendation and one sentence why), or for failing checks, what fails and what you tried, with the last verdicts word for word;
- `enamelware-board label N add blocked`; update the progress comment (`Next: blocked: <one line>`);
- reply `BLOCKED: #N <title> — <what the person needs to answer>`. /enamelware:next moves the card back.

## The progress comment

One per issue, first line `<!-- enamelware-progress -->`, edited in place, never posted twice (comments from before v2 start with `<!-- kettle-progress -->`; the script reads both). Read it with `enamelware-board progress N`; write the whole body to a file and run `enamelware-board progress N <file>`.

```
<!-- enamelware-progress -->
**Progress** (kept up to date by /enamelware:next)
Branch: issue-N <(bundle: #N, #M) | > · From: <More to do | Ready for dev | idle work> · Round started: <YYYY-MM-DD HH:MM>
Size: <S | M | L> · Path: <reviewer | test-checker, reviewer, full> <· Series: <name> | >
Check names: <the quick check's names, or "none">
Checks passed on: <short commit, and which agents; or "not yet">
Pull request: <#P into main | #P into issue-K | not yet> · Releases: <the version it completes | no>
<Restack: onto main after #K   (only while the branch waits to be moved onto main)>
Done: <checkpoints so far>
Next: <what comes next>
Plan:
- <the 3–5 bullet plan for this round>
Notes for testing:
- Verified: <one line per thing checked and its result>
- Not verified: <what in "Done when" couldn't be checked from the terminal, and why, or "nothing">
- Things to try: <a short list (`build.md`, "Things to try"), or "nothing visible to check">
- <Outside services: each call and the page it was checked against (only when the change calls one)>
- <Saves data differently: what (only when the branch changes how data or settings are saved)>
- <Version: the new version and its changelog line (only when the repo releases from the merge step)>
- <For <downstream repo>: what it must do once this is merged, or "nothing" (only for a downstream other repo)>
- <one line per extra section the settings' testingComment.extra asks for, when it applies>
- <Handbook candidate: handbook#M, the rule (only when one was filed)>
- <Decided: one line per flagged decision this round>
Last update: <YYYY-MM-DD HH:MM>
```

**Checkpoints** (commit to `issue-N` if anything changed, push, then update the progress comment): **plan** (`WIP issue-N: plan`, `--allow-empty`), **code**, **fixes round R**, **pull request open**, **testing comment posted**, **merged**. Work-in-progress commits are `WIP issue-N: <checkpoint>` (no `#`); the one commit on `main` is `Refs #N: <summary>`, made only by the merge step.

**Unfinished work is saved as it goes.** While building or fixing, commit and push `WIP issue-N: in progress, <what>` (a bundle: `WIP issue-N: #M in progress, <what>`) after each piece, at least once per acceptance point or fixed problem, and before any long run, even when tests don't pass yet. When what comes next changes, update the progress comment's `Next:` too. A stop at any moment (a usage limit, a crash) then loses nothing, and the next helper picks up from the branch.

**Every step is safe to repeat.** Before pushing, commenting, labelling or opening anything, check whether it already happened. Never start work while there are uncommitted changes from another issue.

## The hand-over

A report never claims a pass the committed code doesn't have. With everything committed and pushed (`git status --porcelain` empty), run the quick check once more with the issue's check names, on that commit, after the last change. Note the commit (`git log -1 --format=%h`) and the run's exit code ("already passed on this exact code" counts as 0). Your reply ends with `Handed over: commit <short commit>, quick check exit code <code>.`
