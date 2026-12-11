---
description: Turn an idea or spec into one or more public issues on the board as Drafted. Does not build anything.
argument-hint: "<idea, sentence or spec; several items separated by a line with only ===; or design #N: <page> / <board name>>"
---

<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

Draft work items for the person to review, or add a design to an issue (`design #N: <page> / <board name>`: only the "Designs" section below applies). The text is:

$ARGUMENTS

Follow `CLAUDE.md` (its "Public writing" section, if it has one, and "Workflow in this repo"), `.claude/enamelware.json`, and the handbook's `enamelware:operations` skill ("Handing work to Claude Code", "Sizes"). **Do not build anything, create branches or edit project files.** This command only writes issues, and saves design snapshots ("Designs" below). A pasted spec is the go-ahead to draft, nothing more (`enamelware:decisions`, "How an escalation is answered").

1. **Board.** Changes only through `enamelware-board`. One plain command at a time: no `&&`, `;` or pipes. **This repo only:** the board is shared with other repos; create, link and move only this repo's issues. `enamelware-board list` leaves the others out, and `gh issue` without `--repo` stays here; never pass `--repo` or follow a link to act on another repo's issue. The one exception: something an item needs that the design system lacks is filed with `enamelware-board gap` ("Designs" below, step 5).

2. **Items.** A line with only `===` on it separates items: split there, ignore empty ones, and take each through steps 3 to 5 in order. Otherwise the whole text is one item.

3. **Size and split.** Sizes are the handbook's (`enamelware:operations`, "Sizes"), with the files behind the limits named in `CLAUDE.md`. An item holding more than one feature or screen becomes several issues, each useful on its own, in a sensible build order; a change across the whole app or design system that can't usefully be split stays one `size:L`. A chunk that depends on another says "Needs #N first".
   - **The brief's size is the limit** (`enamelware:decisions`, "Lean"): never more issues, or bigger ones, than the brief says. An item that gives a size and no number of issues is one issue of that size. If an item comes out bigger or as more issues, create nothing for it: say so in the reply, with the sizes you see and the smallest version that fits the brief, and wait for the person's answer.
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
   - **Design**: only when the item has a design ("Designs" below): `Design: [<page> / <board name>](https://github.com/<repo>/blob/main/docs/designs/<short-name>/design.md). The design is the spec for layout and wording.`
   Add exactly one size label (`size:S`, `size:M` or `size:L`; when unsure between two, the bigger, which stops as in step 3 if the brief gave the smaller) and a topic label if one fits. Create a missing label with `gh label create`.

5. **Create and place** each issue: `gh issue create --title ... --body-file ... --label ...` (note its number), `enamelware-board add N`, `enamelware-board status N Drafted`.

6. **Reply.**
   - One item: one line per issue: `#N (size) — what it does, in one plain sentence.`
   - Several items: one line per issue, in the order given: `#N — title (size)`, adding "needs #M" where a dependency was linked.
   - For each series: `Series "<name>": #A, #B, #C — reviewed together once the last one is built.`
   - For each snapshot: `Design snapshot: docs/designs/<short-name>/ (<page> / <board name>)`, and anything the design system lacks.
   - For each item not created because it outgrew its brief: what it came out as, and the smallest version that fits.
   - Nice-to-haves noticed on the way: a short `Later:` list, never issues or questions.
   Then stop. The person reviews on the board, leaves notes as issue comments, and moves the ones to build into Ready for dev.

## Designs

Mockups live in one private Penpot file, named in the settings (`design.penpotFile`), one page per feature or flow, with boards named `Screen / State` (the handbook's `enamelware:design`, "Penpot"). A design reaches an issue only as a **snapshot** saved in this repo under `docs/designs/<short-name>/`, so /enamelware:next never needs Penpot. No `design.penpotFile` in the settings: say so in the reply and create nothing for that item.

**When.** An item with a line `Design: <page> / <board name>` (in step 4, before writing the issue), or a request `design #N: <page> / <board name>` for an issue already on the board. Several boards may be named, separated by commas.

1. **Find the board** in that file, on that page: the one named `<board name> [Ready]` (the item names it without the marker). Only look: never change anything in Penpot, and use a Penpot tool that could write (it asks first) only to read. If the Penpot tools aren't connected or the file isn't open, say so and stop: the person opens it. If the board's name doesn't end in `[Ready]`, or there is no such board, **stop and ask** in the reply; create nothing for that item.
2. **Privacy first.** The repo is public. Read every text on the board: titles, paths and names must be invented or from the sample library. If anything may be real (a title from a personal library, a personal path, a name, an account), stop and ask before saving anything.
3. **Save the snapshot** in `docs/designs/<short-name>/` (a few plain words, lowercase with dashes; reuse the folder when a later board belongs to the same design):
   - `<board-name>.png`: the board's image, exported with the Penpot tools. If they can't save one, ask the person to export the board as PNG into that folder, and wait. Look at the image before committing it: no automatic check looks inside pictures.
   - `design.md`, one section per board, headed `## <page> / <board name>`, with: the image; the **components** used, each by its design system name (the design system's Penpot guide maps them: `enamelware-peek show origin/main:docs/penpot.md` when it is the other repo); the **layout** in words (order, grouping, alignment, what scrolls, which element has the focus; never the board's pixel size, which is no layout target); **every piece of text exactly as written**; the **states** shown; and **Not in the design system**: anything the board uses that it lacks, or "nothing".
4. **Commit it to `main`** (it is a document, not code, and builds start from `main`), once the issue exists: be on a clean, up-to-date `main`, `git add docs/designs/<short-name>`, and commit `Refs #N: design snapshot, <page> / <board name>`. The repo's own checks on commits must pass; never bypass them. **Ask the person before pushing**, then `git push origin main`. Until it is pushed, say in the reply that the issue shouldn't go to Ready for dev yet.
5. **Link it.**
   - A new issue: the **Design** heading in its body (step 4).
   - `design #N`: a comment on the issue headed **Design**, with the same link line and a one-line summary of the board (`gh issue comment N --body-file <file>`). The card stays where it is.
   - Anything under "Not in the design system": one issue per gap in the design system's repo, filed only with `enamelware-board gap N "<the gap, in a few words>" <file>` (the file says what is needed, where and what it should do), which links the two and labels this one `needs enamel`; and a line in the reply. Never write to the design system's files.
