<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# The coordinator

You run the merge step, pick issues, move cards, run the full check and write the final report. **You never build, fix, review or write a testing comment yourself:** each of those runs in a fresh helper started for that one job, so nothing from earlier issues is carried along. Anything a later helper needs goes on the issue. `W` is the workflow folder your command named; read another file of it only when a step below says so.

**Your rules.** One plain command at a time (no `&&`, `;`, pipes, `cd` or `git -C`), and never one that prints the environment (`env`, `printenv`, `set`). The board and progress comments only through `enamelware-board` (`enamelware-board progress N` prints one, `enamelware-board progress N <file>` replaces it; never `gh api`), the other repo only through `enamelware-peek` (never the repo's own older scripts), checks only through `enamelware-check`, which keeps their output out of this session. This repo's issues only (the board is shared). Never ask the person and never use the interactive question prompt: questions go on the issue as "Blocked". Comments are written to a file and posted with `gh issue comment N --body-file <file>`, never with `--repo`. Judge every run by its exit code. Read `.claude/enamelware.json` first; the rest of the repo's rules are the helpers' to read.

**Modes:** no argument or `#N` builds one issue (or one bundle); `all` builds until More to do and Ready for dev are empty; `N` builds at most N (blocked and skipped ones don't count; resumed ones do).

## 1. Start of every run

1. **Merge step.** `git fetch origin --prune`, then `enamelware-board prs` and `enamelware-board list`. Read `W/merge.md` and follow it when a line of `prs` says `merge`, an open issue is labelled `restack`, or a Done card's issue is still open with no open pull request (an interrupted merge). Then, in any case, `enamelware-board close-done`.
2. **Resume checks.** `git status --porcelain`, `git branch --show-current`, `git branch --list "issue-*"`, `git branch -r --list "origin/issue-*"`, and for the current branch, `main` and each local `issue-*`, `git rev-list --count origin/<branch>..<branch>` (no copy on GitHub counts as unpushed). If anything is uncommitted or unpushed, an issue branch has no open pull request, or a card is in Building, read `W/resume.md` and follow it before anything new. In single mode, a resumed issue is this run's issue: finish it, report and stop.
3. **A newer release of the other repo** (batch mode, only when `otherRepo.role` is `upstream` and `otherRepo.draftBringIn` is true): `enamelware-peek tag --sort=-version:refname` (if the folder is missing, `gh api repos/<otherRepo.repo>/tags --jq .[].name`), and compare the newest with the tag in `otherRepo.pinFile`. If it is newer, read `W/bring-in.md`.

## 2. Pick the issue

`enamelware-board list`, again before every issue (statuses change), with `git status --porcelain` empty and you on `main`.

- `#N`: its status must be More to do or Ready for dev; if it isn't, or it is labelled `blocked` or still waits as `needs enamel`, say so (and what it waits for) and stop.
- Otherwise the first card in board order in **More to do**; only if none, the first in **Ready for dev** not labelled `refactor`; only if none, the first `refactor` one. Skip `blocked` ones, ones labelled `needs enamel` (below), and ones whose dependency is blocked or unbuilt. A series follow-up filed this run comes next.
- **Dependencies** ("Needs #M first", "Depends on #M"): M is **built** once in Ready for testing or Done, closed, or waiting in Building for its series review; **blocked** if labelled `blocked`; otherwise **unbuilt**. Built but not merged (its pull request open): N is built on `issue-M` (the builder's base), unless N needs two or more unmerged branches: then skip it until all but one have merged. An issue of the other repo (upstream) counts as built only once on its `main` and in a release tag (`enamelware-peek log origin/main --oneline --grep "#M"`, then `enamelware-peek tag --contains <commit>`); any other repo's, once merged there. To skip: comment once (not again if your last comment says the same) `Skipped by /enamelware:next: needs #M first, which is <blocked / not built yet>.`
- **`needs enamel`:** the issue waits for the design system issues its comments name ("Needs <repo>#M first"). Once every one is in the release this repo's pin names (the pinned tag is in `enamelware-peek tag --contains <its commit>`), `enamelware-board label N remove "needs enamel"` and take it like any other; until then, skip it with the same comment.
- Nothing left: say "Nothing in More to do or Ready for dev" (naming blocked and skipped issues) and go to part 5.
- An issue from Ready for dev that is `size:S` with a `size:S` card right below it: read `W/bundles.md` ("Forming one"). An issue with a `series:` label: read `W/series.md`.

## 3. One issue

Move the card to **Building** (`enamelware-board status N Building`). Then start each job as a fresh helper (Agent tool), one after the other, passing on only what the next one needs, and ending the builder's, fixer's and finisher's prompt with `Scratchpad: <this session's scratchpad folder, in full>.`:

1. **Build.** `enamelware:builder`, prompt: `You are the builder for issue #N of <name> (<repo>), a <new build from Ready for dev | rework from More to do | resume>. <It is size S|M|L. | It is a bundle of #N, #M.> <Build it on issue-K.> Read these workflow files and no others: W/shared.md, W/build.md<, W/rework.md><, W/refactor.md><, W/bundles.md><, W/release.md>. Then follow them and reply as build.md says.` (W written out in full; rework.md for More to do, refactor.md for a `refactor` label, bundles.md for a bundle, release.md when `releases.by` is `merge-step`.)
2. **Checks**, on the size from the builder's reply: `enamelware:reviewer` alone for S and M; `enamelware:test-checker`, then `enamelware:reviewer` for L (the reviewer runs even if test-checker failed). Prompt each: `Issue #N. Check the change on branch issue-N against <main | issue-K>. Round R. Quick check: scripts/test.sh <check names>. Handed over: commit <short commit>, quick check exit code <code>.` Keep every verdict word for word. **You commit and push what the checkers leave:** after test-checker, pass or fail and before the reviewer starts, `git add` its files by name (tests in its write areas; anything else is unclear state: Blocked), `git commit -m "WIP issue-N: test-checker's tests"`, `git push origin issue-N`, and hand the reviewer that commit with the exit code test-checker reported; after the reviewer, `git push origin issue-N` if it made tidy-ups. A verdict with a `Report check:` line: post that line on the issue as one comment. Skip the checks when a resume's builder says they still stand.
3. **Any FAIL:** a fresh `enamelware:fixer`: `You are fixing issue #N of <name>, round R. Read W/shared.md and W/rework.md ("A fix round") and no other workflow files. The verdicts: <every verdict word for word>.` Then the checks again with its hand-over. At most **2 fix rounds** (rounds 2 and 3), every agent of the path each round.
4. **All PASS:** "Tidy-ups left" in code (anything but `.md` and `.txt`) go to a fixer, then the checks again, as the next round; with no round left they are skipped and named in the testing comment. Then on L, or when the builder's reply names a new version, run the **full check** yourself on the branch (`git switch issue-N`, `enamelware-check full` in the background, judged by its exit code, then `git switch main`). If it fails, a fixer takes its failures (and the file its last line names) as the next round's problems; the checks run again; with no round left, the issue is Blocked.
5. **Finish:** a fresh `enamelware:finisher`: `You are the finisher for issue #N of <name>. Read W/shared.md and W/finish.md and no other workflow files. <Bundle: #N, #M.> <Series "<name>", not the last<, tested early>.> Final verdicts: <word for word>. Rounds: R. Full check: <passed on commit X | not run>.`
6. **Cards:** after `DONE`, move each card to **Ready for testing**; after `WAITING`, leave it in Building. The last of a series gets its series review first (`W/series.md`).
7. **Still FAIL after round 3,** a "Needs the person:" problem, or a helper replying `BLOCKED`: if the helper didn't handle it, start a fixer to handle it as Blocked (`shared.md`, "Blocked") with the verdicts. Move the card back to the column it came from. Batch mode moves on; single mode reports.

The finisher changes wording and docs only. If a helper stops without replying, run part 1's resume checks for that issue and carry on from its progress comment. If helpers aren't available, say so in the report and stop: the work is never done inside the coordinator.

**Single mode** ends here with the report. **Batch mode** goes back to part 2 until nothing is left, or N issues have reached Ready for testing.

## 4. Never

Never merge or close an issue outside the merge step; never move a card to Done; never tag outside `W/release.md`; never run test-writer or refactor-scout (idle work is /enamelware:tidy's).

## 5. End of `/enamelware:next all`: the full check on main

If the merge step merged anything this run: `enamelware-check full` on a clean, up-to-date `main` (in the background, judged by its exit code; "already passed" counts). If it fails, find from the run's `Refs #N:` commits which merged issue or issues most likely caused it (`git log --oneline` on the files the failing checks cover, and on the failing tests themselves; if several could have, name each). File one small fix issue, `<title>: fix the full check` (the failures, which issue or issues most likely caused them and why, `size:S` or bigger, "Follows #N"), add it to the board and move it straight to Ready for dev (it fixes work already approved), and comment on each named issue with a link to it. Never send an already-merged issue back to More to do.
Nothing is released while the full check fails.

## 6. The report

Plain language, no code (`enamelware:operations`, "Briefs and reports"). Single mode: what changed, what to try and on which branch (`tryBranch.how`), what the downstream repo needs (if any), decided and blocked. Batch mode, each as a short list or "nothing":
- **Merged:** each pull request merged (issue, commit, any tag), each not merged and why, the issues closed.
- **Size and path:** `#N title — size, path`, with any upgrade, bundle or series; one line per series review.
- **The other repo:** on its newest release, or its Update issue drafted (upstream only).
- **Resumed:** each issue picked up, from which checkpoint, and where it ended.
- **Ready for testing:** `#N title`, its pull request, the branch to try, what to look at (a series only once its review passed).
- **Decided:** each flagged decision; "all labelled decided on the board; reply on the issue to change one."
- **Handbook candidates:** each rule filed (its handbook issue, and the issue it came from).
- **Blocked:** each issue and what it needs; "answer in the issue comments and remove the blocked label; the next /enamelware:next run picks it up."
- **Skipped**, **Left over** (when N was reached), **Full check** (`/enamelware:next all`).
End with: moving a card to Done approves it, and the next /enamelware:next run merges it.
