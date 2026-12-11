<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Resuming after an interruption (for the coordinator)

Read when the start-of-run checks in `coordinate.md` found uncommitted changes, unpushed commits, issue branches, or cards in Building. Each finding belongs to an issue N: `issue-N` branches by name, Building cards by number.

**Not unfinished:**
- an `issue-N` branch whose pull request is open and whose card is in Ready for testing or Done: it waits for the person, or for the merge step;
- a Building card whose progress comment says `Next: series review`: waiting, unless the person has asked to test it early (see `series.md`, "An interrupted series review");
- an issue labelled `blocked`: parked; its branch is left alone until the person removes the label;
- an issue labelled `needs enamel`: it waits for the design system; its branch is left alone until `coordinate.md` part 2 takes it up again;
- an issue labelled `tests`: idle work, which only /enamelware:tidy resumes; mention it in the report;
- an `issue-N` branch whose issue is already closed: left over by an interrupted clean-up; run `enamelware-branch-done N`, and if it refuses, leave the branch and mention it in the report.

A Building card whose progress comment names a bundle branch (`Branch: issue-N (bundle: …)`) belongs to that bundle, which is resumed as one.

**Handle what you find in this order:**

1. **Uncommitted changes on `issue-N`:** commit them as `WIP issue-N: saved after interruption` and push. N is unfinished.
2. **Uncommitted changes on `main` or any other branch, or unpushed commits on `main`** not explained by 3: the state is unclear and nothing can be built safely on top of it. Touch nothing, start nothing, and end the whole run with a plain-language report of what you found (which files or commits, on which branch) and one question for the person, with numbered options and a recommendation. This is the one case where a batch run ends early.
3. **Unpushed `Refs #` commits on `main` from one bundle** whose cards are all in Done, where `git diff --quiet main issue-N` shows the same files as `issue-N` (for a bundle cut short, as its last merged issue's `#M done` commit): the merge step stopped part way. Finish it as `merge.md` says (part 4, "A bundle").
4. **Every other unfinished issue** (a Building card, or an `issue-N` branch that isn't blocked): N is unfinished.

**For each unfinished issue N, in issue-number order:** read its progress comment.
- No progress comment and no branch, but a Building card: it stopped right at the start. Start a builder for it as a new build.
- **Unclear or broken state** (a branch that won't switch, history that doesn't match the progress comment, a merge conflict with `main`): keep the branch exactly as it is, comment once in plain language what you found, headed "Blocked", add the `blocked` label, move the card back to the column it came from (if known), switch back to `main`, and move on.
- **Otherwise** start a builder in resume mode (`build.md`, "On a resume"). If its reply says the checks still stand, skip the checks and go on to the full check (if its path has one) and the finisher. Note each resumed issue for the report.
