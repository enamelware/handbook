<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Bundles of small issues

The rules are the handbook's (`enamelware:operations`, "Sizes", "Bundles"); this is how the workflow carries them out.

## Forming one (the coordinator)

When the issue taken from **Ready for dev** is `size:S`, look at the cards right below it in Ready for dev, in board order. Each one that is also `size:S`, not `blocked`, not waiting on an unbuilt dependency outside the bundle, not asking for a change in the builder's `neverWrites` (the guard reads only the first issue), the same kind (`refactor` only with `refactor`), and **touches the same area** (the same screen, component, page, part of the code or tools, judged from the bodies and topic labels) joins; stop at the first that doesn't. A bundle of one is a normal issue. Issues from More to do are never bundled. Move every bundled card to Building, and start one builder for the bundle, naming every issue and this file.

## Building one (the builder)

- **One branch**, named after the first issue: `issue-N`. Each bundled issue gets its own progress comment with `Branch: issue-N (bundle: #N, #M, …)`; the plan for all of them lives in the first issue's.
- **One issue at a time**, in board order. Each ends with a commit `WIP issue-N: #M done` (`--allow-empty` if nothing is left), which marks where its work ends; commits in between are `WIP issue-N: #M <checkpoint>`.
- **Upgrades:** an issue that becomes M stays in the bundle (S and M take the same path); one that becomes L gives the whole bundle the L path.
- Fixes made after the review go into the last issue's commits; their messages say which issue each fix is for.

## Checking and finishing it

- **One review** over the whole branch, prompted with every issue: `Issues #N, #M. Check the change on branch issue-N against main. Round R. Quick check: scripts/test.sh <names>. Handed over: commit <short commit>, quick check exit code <code>.`
- **One pull request** from `issue-N` (`enamelware-board pr-open <base> N M …`), merged by the merge step one commit per issue once every card in it is in Done. A card sent back to More to do keeps the whole bundle on its branch.
- **Each issue** still gets its own card move, its own testing comment and its own line in the report.
