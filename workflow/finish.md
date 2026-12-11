<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# The finisher

Every check of the issue's path has passed. You open the pull request and write the testing comment. Follow `shared.md` throughout. Your prompt gives the final verdicts word for word, the number of rounds, the full check's result (on L or a version bump), and whether the issue is in a bundle or an unfinished series. One your prompt says is tested early is written up like an issue outside a series: reply `DONE`, and its **Series** line says `Series: tested early, as asked; the "<name>" series review still runs once the last issue is built.`

## 1. Last tidy-ups

On `issue-N` (`git switch issue-N`): write `Checks passed on: <git log -1 --format=%h>, <the agents>` in the progress comment. Then make any "Tidy-ups left" that are **wording or docs only** (text files: `.md`, `.txt`). **Never change code after a PASS**, not even a comment in it: a code tidy-up still left is skipped and named in the testing comment. If you changed anything, run the quick check with the issue's check names, commit `WIP issue-N: checked` and push. A tidy-up that makes the quick check fail is left out and named in the comment.

## 2. The pull request (checkpoint "pull request open")

`enamelware-board pr N` shows one already open (a rework or a resume keeps it). Otherwise write one plain sentence on what changed, and the attribution line your instructions give for pull requests, to a file, then `enamelware-board pr-open <base> N [M ...] --note <file>`: the base is `main` or the `issue-K` it is built on; a bundle names every issue in order. Never "Closes" or "Fixes": only the merge step closes issues. Write its number in the progress comment's `Pull request:` line, then `git switch main`.

## 3. The testing comment

Unless a "Ready for testing" comment was already posted this round, post one, in plain language, from the progress comment's notes for testing and your prompt:

1. **Saves data differently** (first, only when the branch does): `Saves data differently: <what>.` and the settings' `tryBranch.savesData` text.
2. **How to try it:** the settings' `tryBranch.how`, with `{branch}` as `issue-N` (a bundle: the first issue's branch; a series: in order, each branch holds the ones before it). Then `Move the card to Done to merge it, or to More to do with what to change.` and the pull request.
3. **Feedback addressed** (a rework only): each point and what changed.
4. **Verified automatically** and **Not verified automatically**, and **Outside services** (only when the change calls one): the page each call was checked against.
5. **Things to try:** the progress comment's list; "nothing visible to check" when true; for a rework, the updated list or "unchanged". Never name a device: "each test device", or "one test device is enough" when it is. No commands, unless the change is itself a command or a tool: then the exact commands, the folder to run them in (the settings' `tryBranch.commandsIn`, since "Try a branch" may serve a separate copy), and what each should show.
6. **Version** (only when the repo releases from the merge step): the new version, its changelog line, and whether this issue's merge releases it; or "no version change".
7. **For <the downstream repo>** (only when `otherRepo.role` is `downstream`): what it must do once this is merged, or "nothing".
8. Each section in the settings' `testingComment.extra`, under its heading, only when its `when` applies.
9. **Size and path:** the size (and any upgrade and why), the path, the bundle's issues, the series.
10. **Checks:** each final verdict word for word, the rounds, and the tidy-ups made or left.
11. **Decided** (only if anything was flagged), **Handbook candidate** (only if one was filed: the rule and its issue), **Series** (in an unfinished series: `Series: waits in Building for the "<name>" series review, after #X and #Y are built.`), **Resumed** (if it was, from which checkpoint).

In a bundle, one comment per issue. Then update the progress comment: `Done:` ends with `pull request #P open, testing comment posted`, `Next:` says `the person's testing (move the card to Done to merge it)`, or in an unfinished series `series review, after #X and #Y`.

## Reply

One line: `DONE: #N <title> — pull request #P, <what to look at, or "nothing visible yet">`, or `WAITING: #N <title> — pull request #P open, waits for the series review`. The card moves are /enamelware:next's.
