<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Mario Carabotta -->

# Releases from the merge step

Only for a repo whose settings say `"releases": {"by": "merge-step", ...}`. A repo released by the person (`"by": "person"`) never bumps, tags or releases from the workflow: its `releases.guide` says how the person does it.

## Bumping (the builder)

- When the change is one the settings' `releases.bumpWhen` describes, bump the version file (`releases.versionFile`): the next minor version for additions or visible changes, marked "breaking" for renames or removals. Add a plain-language entry to the changelog (`releases.changelog`), marked "visual" or "breaking", saying what users of the repo must change and when. A rename or removal is only allowed when the issue asks for it. Run whatever `CLAUDE.md` says regenerates the stamped version.
- **Released means tagged.** A version counts as released only once its changelog entry is complete and its tag is pushed, and only the merge step of the issue that finishes it does that, on `main`, after the full check. A version built over several issues is released by the last of them: its issue says it ships the version, and its progress comment says `Releases: <version>`; every other issue says `Releases: no`.
- A bump means the full check runs before the pull request opens, whatever the size: say `Version: <version>` in the notes for testing, so the coordinator runs it.

## Tagging (the merge step)

1. If `git ls-remote --tags origin v<version>` already shows the tag, skip this.
2. On `main`, run the full check (`enamelware-check full`, in the background, judged by its exit code): the first time the separately tested issues run together. It is never skipped.
3. **Passed:** an annotated tag on the `Refs #N:` commit just merged, named `v` plus the version, its message the settings' `releases.tagMessage` with `{version}` and `{date}` (the changelog entry's date): `git tag -a v<version> -m "<message>"`, then one plain `git push origin v<version>`. One push per tag, never forced; a pushed tag is never moved or deleted (a mistake is fixed by releasing the next version). Add `tagged v<version>` to the progress comment's `Done:`.
4. **Failed:** don't tag. Comment on the issue, headed "Full check failed", what fails, and note for the final report that the version waits until a fix passes it.
