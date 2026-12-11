<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Reworks and fix rounds (for the builder and the fixer)

Two jobs change a branch that already exists. Follow `shared.md` throughout.

## Sent back after testing (an issue from More to do)

Read with `build.md`. The person tried the branch and moved the card back.

- Find when it last left Building (the last "Ready for testing" comment) and list each point of the person's feedback since then, separately: every one must be addressed. Write them in the progress comment's plan.
- The rework continues on the same branch, and its fixes go to the same pull request, which stays open.
- **Labelled `restack`** (the merge step couldn't move it onto `main`): K is in the progress comment's `Restack:` line. Instead of `git merge main` (which would show false conflicts): `git merge origin/issue-K`, resolve the conflicts keeping both issues' tested changes, commit `WIP issue-N: issue-K's final commit merged`, push, then `enamelware-restack N K`. If it still conflicts, the clash is with the rest of `main`: `git merge origin/main`, resolve, commit, push, and run it again. Then `enamelware-board label N remove restack`, drop the `Restack:` line, and `enamelware-branch-done K` unless another open issue labelled `restack` still names `issue-K`.
- Add one line per feedback point to "Notes for testing": `Feedback: <point> — <what changed, or why nothing needed to>`.

## A fix round (the checks failed)

Your prompt gives the round R and every verdict word for word.

- Read the issue and its progress comment (check names, plan), then switch to `issue-N` (`git pull --ff-only`).
- Fix every numbered problem and add nothing else, committing and pushing after each (`shared.md`, "Unfinished work is saved as it goes"): the code for a code problem, a test only if the test itself is wrong. A problem starting "Needs the person:" is a hard stop: Blocked, with the verdicts.
- Make any "Tidy-ups left" that the verdicts list. A PASS whose tidy-ups left are in code comes here too: those are then the numbered problems.
- If the full check failed, its failures are the numbered problems.
- Quick check, then commit and push `WIP issue-N: fixes round R`, update the progress comment (and its notes for testing, if what you verified changed), and do the hand-over.
- Reply in at most 5 lines, or the `BLOCKED` line from `shared.md`:

```
READY FOR CHECKS: #N <title>
Size: <size now, and any upgrade with its reason>
Check names: <names, or "none">
Decided: <flagged decisions, or "nothing">; <handbook candidates, if any>
Handed over: commit <short commit>, quick check exit code <code>.
```

A repo that releases from the merge step (`releases.by` is `merge-step`) adds one more line: `Version: <the new version> | no change`.
