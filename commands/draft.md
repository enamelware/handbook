---
description: Turn an idea or spec into one or more public issues on the board as Drafted. Does not build anything.
argument-hint: <idea, sentence or spec; several items separated by a line with only ===>
---

<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

Draft work items for the person to review. The text is:

$ARGUMENTS

Follow `CLAUDE.md` (its "Public writing" section, if it has one, and "Workflow in this repo"), `.claude/enamelware.json`, and the handbook's `enamelware:operations` skill ("Handing work to Claude Code", "Sizes"). **Do not build anything, create branches or edit project files.** This command only writes issues. A pasted spec is the go-ahead to draft, nothing more (`enamelware:decisions`, "How an escalation is answered").

1. **Board.** Changes only through `enamelware-board`. One plain command at a time: no `&&`, `;` or pipes. **This repo only:** the board is shared with other repos; create, link and move only this repo's issues. `enamelware-board list` leaves the others out, and `gh issue` without `--repo` stays here; never pass `--repo` or follow a link to act on another repo's issue.

2. **Items.** A line with only `===` on it separates items: split there, ignore empty ones, and take each through steps 3 to 5 in order. Otherwise the whole text is one item.

3. **Size and split.** Sizes are the handbook's (`enamelware:operations`, "Sizes"), with the files behind the limits named in `CLAUDE.md`. An item holding more than one feature or screen becomes several issues, each useful on its own, in a sensible build order; a change across the whole app or design system that can't usefully be split stays one `size:L`. A chunk that depends on another says "Needs #N first".
   - **Series.** An item split into several issues is a series: create a label `series: <short name>` (a few plain words) with `gh label create`, add it to each, and start each body with `Series: #A, #B, #C (this is 2 of 3).` Create the issues first, then add the lines with `gh issue edit --body-file`. Each is built on top of the one before; when the last is built, /enamelware:next reviews the whole series once, and the cards wait in Building until it passes, then go to Ready for testing together, to be tested and merged in order.
   - **Dependencies between items** ("depends on the item above"): mention each in the other: "Needs #N first" and "Needed by #M". If an item depends on a later one, or the wording is unclear, create everything first, then add the lines. If it is unclear which item is meant, say so in the reply instead of guessing.

4. **Write each issue as a public ticket**: plain language for the person, no code or jargon, in the repo's project voice, nothing private, examples invented. Public text says "each test device", never names the person's devices. These headings:
   - **Problem**: what is missing or wrong today, for the people who use this repo's work.
   - **Why it matters**: who it affects and why it is worth doing.
   - **Proposal**: what changes, as they would see it.
   - **Watch for**: risks, edge cases, and anything that touches a hard stop (the handbook's `enamelware:decisions`, "Hard stops", and the extra ones in `CLAUDE.md`). When the repo releases from the merge step (`releases.by` is `merge-step`) and the change is one `releases.bumpWhen` describes, say it bumps the version, adds a plain-language changelog entry, and what users of this repo must change. When `otherRepo.role` is `downstream`, say what that repo would need to do.
   - **Done when**, in two parts:
     - **Checked automatically by Claude Code**: tests, scripts and their output, measurements, anything doable from a terminal.
     - **Checked by hand on each test device**: only what needs a person (how it looks, controller use, the real device). Never commands, unless the issue builds a command or a tool: then trying it. "Nothing visible yet" when there is nothing to see.
   Add exactly one size label (`size:S`, `size:M` or `size:L`; when unsure between two, the bigger) and a topic label if one fits. Create a missing label with `gh label create`.

5. **Create and place** each issue: `gh issue create --title ... --body-file ... --label ...` (note its number), `enamelware-board add N`, `enamelware-board status N Drafted`.

6. **Reply.**
   - One item: one line per issue: `#N (size) — what it does, in one plain sentence.`
   - Several items: one line per issue, in the order given: `#N — title (size)`, adding "needs #M" where a dependency was linked.
   - For each series: `Series "<name>": #A, #B, #C — reviewed together once the last one is built.`
   Then stop. The person reviews on the board, leaves notes as issue comments, and moves the ones to build into Ready for dev.
