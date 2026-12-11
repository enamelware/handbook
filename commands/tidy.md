---
description: Idle work, run only when the person starts it ("/enamelware:tidy", or "/enamelware:tidy deep" for a deeper refactor search). test-writer adds up to 2 missing tests or doc fixes, one at a time on one branch, each checked by test-checker and reviewer, on one "tests" issue in Ready for testing with its pull request open; then refactor-scout proposes up to 3 refactors as Drafted "refactor" issues.
argument-hint: "[deep]"
---

<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

Idle work: small tests and docs improvements, then refactor proposals. Never changes what the code does. Argument: $ARGUMENTS

/enamelware:next never runs this; only the person starts it. Read `${CLAUDE_PLUGIN_ROOT}/workflow/shared.md` (commands, Blocked, the progress comment, the hand-over), which applies here as written, and `.claude/enamelware.json`. Never stop to ask the person: a question or a check that still fails becomes "Blocked" (shared.md), then go on with the next part. The idle-work rules are the handbook's (`enamelware:operations`, "Sizes": tidy-ups always get the test-checker and the reviewer).

## 0. Before starting

- `git fetch origin --prune`; `git status --porcelain` must be empty and `git branch --show-current` must be `main`; then `git pull --ff-only`. If not: touch nothing and report what you found.
- **Resume first.** `gh issue list --state open --label tests --json number,title,labels`. One without `blocked`, with an `issue-T` branch and no open pull request (`enamelware-board pr T`), is unfinished: see "Resume". One whose pull request is open is waiting for the person; a `blocked` one is parked.

## A. Tests and docs (at most 2 improvements)

The write areas are test-writer's (`agents.test-writer.writes` in the settings).

1. **Propose.** Run `enamelware:test-writer` with `Propose mode: at most 2 improvements.` Keep its proposals word for word. NOTHING WORTH DOING: note it and go to part B.
2. **The run's issue.** `gh issue create --title "Tests and docs tidy-up, <YYYY-MM-DD>" --body-file <file> --label tests --label size:S` (create the `tests` label if missing). Body, plain language: **What** (idle work while nothing waited to be built: missing tests and out-of-date docs, no change to what the code does, no version change; then the proposals, numbered, each with its "What"), **Watch for** (only the write areas may change), **Done when** (**Checked automatically by Claude Code:** each proposal's "Done when", the quick check passes, nothing outside the write areas changed; **Checked by hand on each test device:** a quick smoke check). Then `enamelware-board add T` and `enamelware-board status T "Ready for testing"` (nothing to approve first), and create the progress comment (`From: idle work`).
3. **For each proposal k, in order, one at a time on one branch:**
   - The first starts from a clean, up-to-date `main` (`git switch -c issue-T`); later ones continue on `issue-T`. `git commit --allow-empty -m "WIP issue-T: improvement k plan"`, `git push -u origin issue-T`. Note the branch tip before improvement k.
   - Send `Make k. You are on branch issue-T.` to the same test-writer (SendMessage; a fresh one with the proposals pasted in if it has gone).
   - `git status --porcelain`: only files in the write areas may have changed. Anything else is unclear state: Blocked, and end part A.
   - The quick check, then stage those files, commit `WIP issue-T: improvement k code`, push, update the progress comment, and do the hand-over (shared.md).
   - **Checks**, at most 2 fix rounds: `enamelware:test-checker`, then (its files committed as `WIP issue-T: test-checker's tests` and pushed, that commit handed over with the exit code it reported) `enamelware:reviewer`, whose tidy-up commit you push; each prompted `Issue #T. Check the change on branch issue-T against main. Round R. Check only improvement k in the issue body, the change since commit <the tip before improvement k> (tests and docs only; what the code does must not change); earlier improvements on this branch already passed. Quick check: scripts/test.sh. Handed over: commit <short commit>, quick check exit code <code>.` On a FAIL, send both verdicts word for word to test-writer as `Fix.`, then quick check, commit and push `WIP issue-T: fixes round R`, hand over again, and check again. A `Report check:` line goes on T as one comment.
   - **Both PASS:** update the progress comment, go on.
   - **Still FAIL after round 3, or "Needs the person:":** take that improvement back off the branch with `git revert` on its commits (newest first; never rewriting history), push, note it for the results comment, and end part A, skipping later proposals. If nothing checked is left on the branch, handle T as Blocked (its card stays in Ready for testing).
   - Note any bug or out-of-date `CLAUDE.md` that test-writer reported. Never fix them here.
4. **The pull request**, once part A ends with at least one improvement that passed: a one-line note per improvement in a file, `enamelware-board pr-open main T --note <file>`, then `git switch main`. Write its number in the progress comment. /enamelware:next's merge step merges it once the person moves T to Done, as one commit `Refs #T: Tests and docs: <titles>`.
5. **Results comment** on T, once (not again if already posted this run). Plain language:
   - **Made:** one line per improvement on the branch; one per improvement taken back or not made, and why.
   - **How to try it:** the settings' `tryBranch.how` with `{branch}` as `issue-T`, the pull request, and that moving the card to Done merges it.
   - **Verified automatically** (what was checked, the files changed, nothing outside the write areas) and **Not verified automatically** ("nothing" unless something couldn't be checked).
   - **Things to try:** the settings' `tidy.smokeCheck`.
   - **Checks:** for each improvement, both final verdicts word for word and the rounds.
   - **Found along the way:** bugs found by a test that failed, and anything in `CLAUDE.md` that is out of date, one line each for the person to decide on; or "nothing".
   If nothing was made and nothing is blocked, say so: there is no pull request, and moving the card to Done closes it. Then update the progress comment to its finished form.

## B. Refactor proposals (at most 3)

1. Run `enamelware:refactor-scout` with `At most 3 proposals.` Pass `model` `sonnet` on the Agent call, unless the argument is `deep`: then leave `model` out, so it runs on the model its file names. NOTHING WORTH PROPOSING: note it and finish.
2. Check each proposal again yourself: `gh issue list --state all --label refactor --json number,title,state` and `gh issue list --state open --json number,title,labels`. Drop one that repeats a refactor issue, does what an open issue already does, touches the code of a blocked issue or one being built or tested, or names no planned issue it helps, and note why.
3. File each one left: its body in a file (the scout's sections as given, then `Proposed by refactor-scout during idle work, <YYYY-MM-DD>. Refactors keep what the code does the same; /enamelware:next builds them only after every other Ready for dev issue.`), `gh issue create --title "<title>" --body-file <file> --label refactor --label <size>` (create the `refactor` label if missing), `enamelware-board add N`, `enamelware-board status N Drafted`.

## Report

Plain language, no code:
- **Tests and docs:** `#T title`: what was added or fixed, and the smoke check; or blocked and what it needs; or "nothing worth doing".
- **Refactor proposals:** `#N title (size)` each; "They are in Drafted: move the ones you want into Ready for dev; /enamelware:next builds them after all other Ready for dev issues." Or "nothing worth proposing". Mention any dropped as duplicates or overlaps.
- **Found along the way:** bugs and out-of-date `CLAUDE.md` lines, or "nothing".
- **Resumed:** one line if unfinished idle work was picked up, from which checkpoint.

## Resume

For an unfinished `tests` issue T: read the issue and its progress comment (which improvement and checkpoint). Continue that improvement on `issue-T` with a fresh test-writer (the proposals pasted in from the issue body, then `Make k. You are on branch issue-T; part of it may already be there: finish it.`), run the quick check, and both checks only if the code changed since they last passed (the progress comment's `Checks passed on:`). Then carry on with any later proposal, open the pull request (A.4), post the results comment, and go on to part B. Unclear or broken state: leave the branch exactly as it is, comment "Blocked", add the label.
