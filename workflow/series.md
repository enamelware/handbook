<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Series

The rules are the handbook's (`enamelware:operations`, "Sizes", "Series"); this is how the coordinator carries them out. Issues /enamelware:draft split from one feature share a label `series: <name>` and link to each other. Each is built on its own size's path, **on top of the one before**: its base is the previous issue's branch (the builder's prompt names `issue-K`), and its pull request goes into that branch.

- **Not the last one:** once its finisher replies `WAITING`, the card **stays in Building**. It counts as built for dependencies.
- **The last one** (every other issue in the series has its pull request open, or is merged or closed): once its finisher replies, run the **series review** before moving any card.
  - Start the `enamelware:reviewer` agent with: `Series review: "<name>", issues #A, #B, #C. Check the combined change on branch issue-<last> against main.`
  - **A series that holds a `size:L` issue** also gets the full check in this review: run `enamelware-check full` yourself on the last branch (`git switch issue-<last>`, in the background, judged by its exit code; it says "already passed" if it ran on this exact code), then `git switch main`. A failure counts as a FAIL of the review, with what failed as its numbered problems.
  - **PASS:** move every card in the series to Ready for testing together, post on each issue `Series review passed: <the verdict word for word>. Test them in order: #A first, then #B, then #C; each branch holds the ones before it.`, and set each progress comment's `Next:` to the person's testing. They merge in order: each pull request waits for the one it is built on.
  - **FAIL:** file one small follow-up issue in the series: title `<name>: fixes from the series review`, body with What / Watch for / Done when (the numbered problems, plus any "Tidy-ups left"), labels `size:S` (or bigger, by the handbook's sizes) and the series label, a line linking the series; then `enamelware-board add F` and `enamelware-board status F "Ready for dev"` (it goes straight there: it only fixes work already approved for building). Comment on every series issue `Series review found problems; fixes in #F. The cards move to Ready for testing once it passes.` #F is the next issue to take, built on the last branch; once its pull request opens it is the last of the series, so the review runs again over everything.
  - **Still FAIL after two follow-ups:** the last follow-up is Blocked with the verdict word for word (start a fixer to post it, or post it yourself as `shared.md`, "Blocked", says); the cards stay in Building.
  - Tidy-ups left from a passing series review go in the report, not into a new issue.
- **An interrupted series review:** a Building card whose progress comment says `Next: series review` is waiting, unless every issue in its series has its pull request open or is merged or closed: then run the review now.
