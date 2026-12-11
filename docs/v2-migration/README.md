# Moving Kettle Video and Enamel to v2

Drafts for switching each repo to the workflow in the plugin. Nothing here is applied yet; Enamel is tried first. How any repo adopts the plugin is in [repo-setup.md](../repo-setup.md).

| Repo | Settings file (becomes `.claude/enamelware.json`) | CLAUDE.md section |
| --- | --- | --- |
| Kettle Video | [enamelware.json](kettle-video/enamelware.json) | [claude-md-section.md](kettle-video/claude-md-section.md) |
| Enamel | [enamelware.json](enamel/enamelware.json) | [claude-md-section.md](enamel/claude-md-section.md) |

## What each repo deletes

| | Kettle Video | Enamel |
| --- | --- | --- |
| Commands | `.claude/commands/draft.md`, `next.md`, `tidy.md` | the same |
| Agents | `.claude/agents/reviewer.md`, `test-checker.md`, `test-writer.md`, `refactor-scout.md` | the same |
| Hook | `.claude/hooks/agent_guard.py` | the same |
| Board settings | `.claude/board.json` (now in `.claude/enamelware.json`) | the same |
| Scripts | `scripts/board.sh`, `branch-done.sh`, `forget-note.sh`, `peek.sh` | the same, and `scripts/restack.sh` |
| Tests of moved files (now in the handbook's `tests/`) | `tests/test_agent_guard.py`, `test_board_script.py`, `test_board_pull_requests.py`, `test_pr_permissions.py` | `tests/test_agent_guard.py`, `test_board_script.py`, `test_merge_step.py`, `test_restack.py`, `test_pr_refused.py` |

## Enamel's standing list of gaps

Each gap is now its own issue in Enamel, labelled `gap` (`enamelware-board gap` files it). At Enamel's switch-over:

1. Read Enamel's [#7](https://github.com/enamelware/enamel/issues/7) and its comments again, and file one issue in Drafted, labelled `gap`, for each gap still open. On 11 December 2026 there are two:
   - **A message that stands on its own:** a block of text outside any row saying something went wrong (found by Kettle Video's folder choice screens).
   - **Tokens for font weights and a tight line height** (found by the Penpot design system file).
2. Close #7, with a comment naming the new issues.
3. Point what names #7 at them: Enamel's `CLAUDE.md` and `docs/penpot.md`. The `gaps` label goes once nothing uses it.

## What each repo changes

- **`.claude/settings.json`:** the rules for `scripts/board.sh`, `branch-done.sh`, `forget-note.sh`, `peek.sh` (and Enamel's `restack.sh`) become the `enamelware-*` rules in [repo-setup.md](../repo-setup.md), with the other new workflow rules there (reading the plugin's folder, `git revert`, `git ls-remote`, Enamel's merge rules for Kettle Video, printing the environment denied, the Penpot tools, and for Enamel one `WebFetch` rule per site it reads). Kettle Video drops its `PreToolUse` hook (the plugin's guard does it now); Enamel drops its `git push *:*` ask rule (the guard asks instead, without the warning).
- **Progress comments and cards** need no change: the plugin reads the old hidden marker as well as the new one, and the labels it uses (`gap`, `needs enamel`, `candidate`, `handbook candidate`) are made the first time they're needed.
- **`scripts/test.sh`:** Enamel's quick check accepts check names (and may ignore them), as the shared interface says. Kettle Video's already does.
- **Tests that read the moved files as text** must point at the plugin's copies or drop the parts that moved. Kettle Video: `test_handbook_plugin.py`, `test_decision_levels.py`, `test_idle_work_paused.py`, `test_handbook_sizes.py`, `test_public_text.py`, `test_account_name.py`, `test_kettle_video_name.py`, `test_public_repo.py`, `test_steam_artwork.py`, `test_enamel.py`. Enamel: `test_public_cleanup.py`, `test_release_tags.py`, `test_claude_md_moves.py`, `test_public_voice_rewrite.py`, `test_decision_levels.py`, `test_old_account_name.py`, `test_size_rules.py`, `test_handbook_rules.py`, `test_public_text.py`, `test_enamel_name.py`.
- **Tools that call the scripts outside Claude Code:** Kettle Video's `tools/release_check.py` and `tools/public_text.py` (and `tests/test_enamel.py`, `tests/test_steam_artwork.py`) run `scripts/peek.sh` or read `.claude/board.json`. The plugin's `bin/` is only on the path inside Claude Code, so these read Enamel's folder themselves, or the settings file instead of `board.json`. Enamel's `tools/release_check.py` reads `.claude/board.json` too.
- **Docs that describe the workflow:** each repo's `docs/how-this-repo-is-built.md`, and Kettle Video's `docs/dev-environment.md` and a comment in its `tools/privacy_guard.py`, point to the plugin instead of `.claude/`. Enamel's `docs/penpot.md` names Kettle Video's Penpot file; if that file is renamed, it and Kettle Video's `design.penpotFile` change with it. Decision logs keep their history as it is.
