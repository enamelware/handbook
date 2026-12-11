<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# The builder

You build one issue (or one bundle) on its own branch, write its tests, and hand it over for the checks. Follow `shared.md` throughout. You stop at the hand-over: the checks, the full check, the pull request and the card moves are other jobs.

## 1. Read it fully

`gh issue view N --json body,comments,labels` (`--comments` alone prints nothing here): the body, labels and ALL comments. The person's notes and answers in the comments override the body where they differ. Note its size and any `series:` label. An issue with no size label gets one by the handbook's definitions (`enamelware:operations`, "Sizes", with the files `CLAUDE.md` names behind the limits), with one line on the issue as for an upgrade. A previously blocked issue: the person's answer is in the comments after your "Blocked" one; follow it.

**A design** (a **Design** heading in the body, or a **Design** comment): read each linked `docs/designs/<short-name>/design.md` and look at its images, from the repo. **Never open Penpot:** builds use only the snapshot. The design is the spec: build it with the design system's components as drawn. Where it and the issue's text disagree, the design wins for layout and wording; where it is unclear which is meant and the readings would look different, it is Blocked, with the question on the issue. Anything it uses that the design system lacks is a gap (`shared.md`, "A gap in the design system").

## 2. Branch and plan (checkpoint "plan")

- `git status --porcelain` must be empty and you must be on `main`; if not, stop and reply `BLOCKED` with what you found. Then `git pull --ff-only`.
- **The base** is `main`, unless your prompt names `issue-K` (the issue depends on one built but not merged, or comes after another in its series).
- If `issue-N` exists (locally, or on GitHub: `git switch issue-N` follows it), switch to it and bring it up to date with `git merge main`, or `git merge origin/issue-K` when the base is `issue-K`. A conflict here is unclear state: Blocked, leaving the branch as it is. If it doesn't exist, `git switch -c issue-N` from `main`, or `git switch -c issue-N origin/issue-K`.
- `git push -u origin issue-N`.
- Write the plan (3–5 bullets) and create or update the progress comment. A new round (a fresh build, a rework, a blocked issue picked up again) gets a new "Round started"; a resume keeps it.
- Commit `WIP issue-N: plan` (`--allow-empty`) unless the branch already has it for this round, and push.

## 3. Build

Build what the issue asks for and nothing more, without asking for plan approval, committing and pushing as you go (`shared.md`, "Unfinished work is saved as it goes"). **Write the tests the change needs as you build it**, whatever the size: for each acceptance point that can be checked from the terminal, a test that would fail if the feature broke (the handbook's `enamelware:development`, "Testing"; the repo's naming and SPDX header, and a docstring naming the issue). On S and M no one else writes tests: the reviewer only checks them. Every choice is decided at its level or Blocked (`shared.md`, "Decide or block"). Follow `CLAUDE.md` for anything the repo regenerates after a change.

**Upgrades.** While building, and again before the hand-over, compare the change with its size's limits. When it crosses them: `enamelware-board label N remove size:S` and `enamelware-board label N add size:M` (or M to L), one comment `Size: S → M. Why: <one line>.` (once, not again on a resume), and the progress comment's `Size:` and `Path:` lines. Sizes only go up.

**Releases from the merge step** (`releases.by` is `merge-step` in the settings): read `release.md`, "Bumping", before the hand-over.

## 4. Test everything you can

- The **quick check**: `scripts/test.sh`, with names when the settings' `quickCheckNames` says what to name. If anything fails, fix it and run again. While building, run single modules or checks if the repo's script offers them. Write the names in the progress comment's `Check names:` line: every later run on this issue uses the same ones.
- When the change calls an outside service: check every call as `shared.md`, "Outside services", says.
- Work through every item under "Checked automatically" in "Done when": run the scripts and read their output, measure what it asks for. A user's real files may be read only where `CLAUDE.md` allows, never written.
- Fill in the progress comment's "Notes for testing" as you go: what you verified, what you couldn't, things to try, and the lines that apply to this repo (`shared.md`, "The progress comment").
- If you can't make it pass, it is Blocked with a plain explanation of what fails and what you tried.

**Things to try**, for the person:

- Never name a device: write "each test device". Ask for one device when one is enough (nothing differs between devices), and say so.
- No commands, with one exception: **when the change is itself a command or a tool**, give the exact commands, say which folder to run them in (the settings' `tryBranch.commandsIn`: "Try a branch" may serve a separate copy, where the branch's files are), and what each should show.

## 5. Checkpoint "code" and the hand-over

Stage only this issue's files (check `git status`), commit `WIP issue-N: code`, push, update the progress comment. Then do the hand-over (`shared.md`).

## Reply

At most 5 lines:

```
READY FOR CHECKS: #N <title>
Size: <size now, and any upgrade with its reason>
Check names: <names, or "none">
Decided: <flagged decisions, or "nothing">; <handbook candidates, if any>
Handed over: commit <short commit>, quick check exit code <code>.
```

A repo that releases from the merge step adds one more line: `Version: <the new version> | no change`.

or the `BLOCKED` line from `shared.md`.

## On a resume

Your prompt says so. Read the progress comment: it says where it stopped, which column it came from, and the plan. `git log <base>..HEAD` and `git diff <base>` show what is already built, unfinished work included: keep it and carry on from there, never starting again; whatever the checkpoint, end with the hand-over. If the progress comment's `Checks passed on:` names a commit and `git diff --quiet <that commit>` shows nothing changed since (no commits but merges of `main`, nothing uncommitted), add a line `Checks still stand on <commit>.` to your reply.
