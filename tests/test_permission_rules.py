# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""The permission rules docs/repo-setup.md gives every repo.

Ported from Kettle Video's and Enamel's settings tests (shared settings and
pull requests refused): no ask or deny rule catches a read-only command, the
workflow scripts run by their stable names without asking, `git -C` still
asks, and every way to change a pull request directly is denied while
reading them and the board script stay allowed. Rules are matched the way
Claude Code reads them: a "*" matches anything, with or without the space
before it.

Run: python3 -m unittest tests.test_permission_rules
"""

import fnmatch
import json
import os
import re
import unittest

from tests.harness import ROOT

with open(os.path.join(ROOT, "docs", "repo-setup.md"), encoding="utf-8") as f:
    BLOCKS = re.findall(r"```json\n(.*?)```", f.read(), re.S)
RULES = next(json.loads(b) for b in BLOCKS if '"allow"' in b)
SWITCH = next(json.loads(b) for b in BLOCKS if "enabledPlugins" in b)


def bash_rules(kind):
    return [r[5:-1] for r in RULES.get(kind, []) if r.startswith("Bash(")]


def matches(command, rule):
    return fnmatch.fnmatchcase(command, rule) or fnmatch.fnmatchcase(command, rule.replace(" *", "*"))


def decision(command):
    """deny beats ask, ask beats allow; None when no rule matches."""
    for kind in ("deny", "ask", "allow"):
        if any(matches(command, rule) for rule in bash_rules(kind)):
            return kind
    return None


READ_ONLY = [
    "git log --oneline -5", "git log -p -- backend/parser.py", "git log main..issue-14", "git show HEAD:CLAUDE.md",
    "git show --stat HEAD~1", "git status", "git status --short", "git diff", "git diff main...issue-14",
    "git diff --stat -- docs/", "gh issue view 14", "gh issue view 14 --json body,comments", "gh issue list",
    "gh issue list --state open --label blocked", "ls", "ls -la docs", "cat CLAUDE.md", "grep -rn tile ui/",
    "enamelware-board list", "enamelware-board prs", "enamelware-peek log --oneline -3",
    "enamelware-peek diff --stat HEAD~1", "enamelware-peek tag --list",
]

WORKFLOW = [
    "scripts/test.sh", "scripts/test.sh quick home_check", "scripts/test.sh full", "enamelware-board status 5 Building",
    "enamelware-board progress 5", "enamelware-board progress 5 progress.md", "gh issue comment 5 --body-file review.md",
    "enamelware-board pr-open main 5 --note note.md", "enamelware-board pr-merge 12 message.md",
    "enamelware-branch-done 5", "enamelware-check", "enamelware-check full", "enamelware-after-release 0.16.0", "enamelware-restack 6 5", "enamelware-forget-note old.md",
    "git switch -c issue-5", "git merge origin/issue-4", "git merge --no-ff --no-commit issue-5",
    "git push -u origin issue-5", "git push origin main", "git revert abc1234", "git ls-remote --tags origin v0.15.0",
]

CHANGING_PULL_REQUESTS = [
    "gh pr create --head issue-5 --base main --title x --body-file b.md", "gh pr create", "gh pr merge 42 --squash",
    "gh pr edit 42 --base main", "gh pr close 42", "gh pr reopen 42", "gh pr ready 42", "gh pr review 42 --approve",
    "gh pr comment 42 --body hi", "gh pr checkout 42", "gh pr lock 42", "gh pr unlock 42", "gh pr revert 42",
    "gh pr update-branch 42", "gh api repos/enamelware/x/pulls -X POST -f title=x",
    "gh api -X PATCH repos/enamelware/x/pulls/42 -f base=main", "gh api repos/enamelware/x/pulls/42/merge --method PUT",
    "gh api --method PUT repos/enamelware/x/pulls/42/merge", "gh api repos/enamelware/x/pulls -F title=x",
    "gh api repos/enamelware/x/pulls --input body.json",
    "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
]

READING_PULL_REQUESTS = [
    "gh pr list --head issue-5 --state all", "gh pr view 42 --json title,body", "gh pr diff 42",
    "gh api repos/enamelware/x/pulls/42", "gh api repos/enamelware/x/pulls --jq '.[].number'",
]

ASKS = [
    "git -C ../enamel log", "git push --force origin main", "git push origin --delete issue-5", "git reset --hard HEAD~1",
    "git branch -D issue-5", "rm -rf tests", "git rm -rf .", "git clean -fd", "gh issue close 5",
    "gh issue comment 5 --repo someone/else --body x", "gh api -X DELETE repos/x/y/issues/1",
    "gh api -X PATCH repos/x/y/issues/comments/1 -F body=@progress.md", "pip install requests",
    "curl https://example.invalid",
]


class Rules(unittest.TestCase):
    def test_no_ask_or_deny_rule_catches_a_read_only_command(self):
        for command in READ_ONLY:
            with self.subTest(command=command):
                self.assertIn(decision(command), ("allow", None))

    def test_the_workflow_runs_without_asking(self):
        for command in WORKFLOW:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "allow")

    def test_changing_a_pull_request_directly_is_denied(self):
        for command in CHANGING_PULL_REQUESTS:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "deny")

    def test_reading_pull_requests_stays_allowed(self):
        for command in READING_PULL_REQUESTS:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "allow")

    def test_printing_the_environment_is_denied(self):
        for command in ("env", "printenv", "printenv TOKEN", "set", "export", "export -p", "declare -x"):
            with self.subTest(command=command):
                self.assertEqual(decision(command), "deny")

    def test_penpots_reading_tools_are_allowed_and_its_writing_ones_ask(self):
        for server in ("mcp__penpot__", "mcp__claude_ai_Penpot_MCP__"):
            for tool in ("high_level_overview", "penpot_api_info", "export_shape"):
                self.assertIn(server + tool, RULES["allow"])
            for tool in ("execute_code", "submit_feedback"):
                self.assertIn(server + tool, RULES["ask"])

    def test_risky_commands_still_ask(self):
        for command in ASKS:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "ask")

    def test_scripts_are_named_by_stable_names_only(self):
        for rule in RULES["allow"] + RULES["ask"] + RULES["deny"]:
            self.assertNotIn("plugins/cache", rule)
            self.assertNotIn("scripts/board.sh", rule)
            self.assertNotIn(":*", rule, "a colon rule warns; the guard asks about colon pushes instead")

    def test_the_switch_turns_the_plugin_on(self):
        self.assertEqual(SWITCH["enabledPlugins"], {"enamelware@enamelware": True})
        self.assertEqual(SWITCH["extraKnownMarketplaces"]["enamelware"]["source"]["repo"], "enamelware/handbook")


if __name__ == "__main__":
    unittest.main()
