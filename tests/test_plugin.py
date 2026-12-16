# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""The plugin's shape: what it ships, how its files are written, and the
limits v2 set for the /enamelware:next coordinator.

- Every script in bin/ runs by a stable name, and every code file (bin/,
  lib/, hooks, commands, agents, workflow, tests) carries the MIT SPDX header.
- The agents carry no hooks of their own (a plugin's agents can't), and the
  idle-work agents keep their models.
- What the coordinator loads on every run (commands/next.md and
  workflow/coordinate.md) stays at a quarter of Kettle Video's next.md before
  v2 (56,720 characters) or less, and no helper is told to read the whole
  workflow.
- Every workflow file the commands point to exists, and every one is pointed to.
- The files say "the person", never "the owner" or "the designer", and name
  no device: public text says "each test device".
- Both repos' settings files have what the scripts and the workflow read.

Run: python3 -m unittest tests.test_plugin
"""

import json
import os
import re
import unittest

from tests.harness import ROOT, SETTINGS

KETTLE_VIDEO_NEXT_BEFORE = 56720  # characters in Kettle Video's .claude/commands/next.md at v1


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def files(folder, ending=""):
    path = os.path.join(ROOT, folder)
    return sorted(os.path.join(folder, n) for n in os.listdir(path) if n.endswith(ending) and n != "__pycache__")


WORKFLOW_TEXT = files("commands", ".md") + files("agents", ".md") + files("workflow", ".md")
CODE = files("bin") + files("lib") + ["hooks/agent_guard.py"] + WORKFLOW_TEXT + files("tests", ".py")


class Shipped(unittest.TestCase):
    def test_scripts_run_by_stable_names(self):
        names = [os.path.basename(f) for f in files("bin")]
        self.assertEqual(names, ["enamelware-after-release", "enamelware-board", "enamelware-branch-done", "enamelware-check", "enamelware-forget-note",
                                 "enamelware-peek", "enamelware-restack"])
        for f in files("bin"):
            self.assertTrue(os.access(os.path.join(ROOT, f), os.X_OK), f)

    def test_the_code_licence_is_there(self):
        self.assertIn("MIT License", read("LICENSE-CODE"))
        self.assertIn("Copyright (c) 2026 Mario Carabotta", read("LICENSE-CODE"))
        self.assertIn("[MIT License](LICENSE-CODE)", read("README.md"))

    def test_version(self):
        manifest = json.loads(read(".claude-plugin", "plugin.json"))
        self.assertEqual(manifest["version"], "2.0.1")
        self.assertEqual(manifest["license"], "CC-BY-4.0 AND MIT")
        marketplace = json.loads(read(".claude-plugin", "marketplace.json"))
        self.assertEqual(marketplace["version"], manifest["version"])
        self.assertIn("## %s (" % manifest["version"], read("CHANGELOG.md"))

    def test_commands_and_agents(self):
        self.assertEqual(files("commands", ".md"), ["commands/draft.md", "commands/next.md", "commands/tidy.md"])
        self.assertEqual(files("agents", ".md"), ["agents/builder.md", "agents/finisher.md", "agents/fixer.md", "agents/refactor-scout.md",
                                                  "agents/reviewer.md", "agents/test-checker.md", "agents/test-writer.md"])

    def test_every_code_file_carries_the_mit_header(self):
        for f in CODE:
            with self.subTest(file=f):
                head = read(f)[:800]
                self.assertIn("SPDX-License-Identifier: MIT", head)
                self.assertIn("Copyright (c) 2026 Mario Carabotta", head)


class Agents(unittest.TestCase):
    def front(self, name):
        return read("agents", name + ".md").split("---")[1]

    def test_no_hooks_of_their_own(self):
        for name in ("builder", "fixer", "finisher", "reviewer", "test-checker", "test-writer", "refactor-scout"):
            self.assertNotIn("hooks:", self.front(name), name)

    def test_models(self):
        self.assertIn("model: sonnet", self.front("test-writer"))
        self.assertIn("model: opus", self.front("refactor-scout"))
        self.assertNotIn("model:", self.front("reviewer"))
        self.assertNotIn("model:", self.front("test-checker"))


    def tools(self, name):
        return re.search(r"^tools: (.*)$", self.front(name), re.M).group(1).split(", ")

    def test_an_agent_told_to_use_a_skill_has_the_skill_tool(self):
        for name in ("builder", "fixer", "finisher", "reviewer", "test-checker", "test-writer", "refactor-scout"):
            self.assertIn("Skill", self.tools(name), name)

    def test_the_checking_agents_can_search(self):
        for name in ("reviewer", "test-checker", "test-writer", "refactor-scout"):
            self.assertLessEqual({"Grep", "Glob", "Bash"}, set(self.tools(name)), name)
            for words in ("Grep and Glob", "git grep -n", "git ls-files", "git log -G", "`grep -rn"):
                self.assertIn(words, read("agents", name + ".md"), name)

    def test_the_ones_that_check_outside_services_can_read_the_web(self):
        for name in ("builder", "fixer", "reviewer"):
            self.assertIn("WebFetch", self.tools(name), name)

    def test_every_job_next_starts_is_a_named_agent_the_guard_knows(self):
        started = set(re.findall(r"`enamelware:([a-z-]+)`", read("workflow", "coordinate.md")))
        self.assertLessEqual({"builder", "fixer", "finisher", "reviewer", "test-checker"}, started)
        self.assertNotIn("general-purpose", "".join(read(f) for f in WORKFLOW_TEXT))
        guard = read("hooks", "agent_guard.py")
        for f in files("agents", ".md"):
            self.assertIn('"%s"' % os.path.basename(f)[:-3], guard, f)


class Designs(unittest.TestCase):
    """Brought in from Kettle Video: designs reach issues as snapshots, never as Penpot itself."""

    def test_draft_takes_snapshots_for_every_repo(self):
        draft = read("commands", "draft.md")
        for words in ("## Designs", "`design.penpotFile`", "[Ready]", "docs/designs/<short-name>/", "Ask the person before pushing"):
            self.assertIn(words, draft)
        self.assertNotIn("Kettle Video", draft)

    def test_builds_and_reviews_never_open_penpot(self):
        for f in ("workflow/build.md", "agents/reviewer.md"):
            self.assertRegex(read(f), r"(?i)never open Penpot", f)


class Coordinator(unittest.TestCase):
    def test_what_it_loads_every_run_is_a_quarter_of_next_md_or_less(self):
        size = len(read("commands", "next.md")) + len(read("workflow", "coordinate.md"))
        self.assertLessEqual(size, KETTLE_VIDEO_NEXT_BEFORE // 4)

    def test_every_workflow_file_is_pointed_to_and_exists(self):
        pointed = set()
        for f in WORKFLOW_TEXT:
            pointed |= set(re.findall(r"\bW/([a-z-]+\.md)", read(f)))
            pointed |= set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/workflow/([a-z-]+\.md)", read(f)))
        for name in pointed:
            self.assertTrue(os.path.exists(os.path.join(ROOT, "workflow", name)), name)
        self.assertEqual(sorted(pointed | {"coordinate.md"}), sorted(os.listdir(os.path.join(ROOT, "workflow"))))

    def test_the_command_points_to_the_coordinator_through_the_plugin_root(self):
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/workflow/coordinate.md", read("commands", "next.md"))

    def test_the_full_check_never_runs_inside_a_helper(self):
        for f in ("workflow/build.md", "workflow/rework.md", "workflow/finish.md", "agents/test-checker.md",
                  "agents/reviewer.md", "agents/builder.md", "agents/fixer.md", "agents/finisher.md"):
            self.assertNotIn("scripts/test.sh full", read(f), f)
        self.assertIn("Never run `scripts/test.sh full`", read("workflow", "shared.md"))


    def test_the_coordinator_never_runs_the_checks_with_their_full_output(self):
        for f in ("workflow/coordinate.md", "workflow/merge.md", "workflow/release.md", "workflow/series.md"):
            self.assertNotRegex(read(f), r"[Rr]un `?scripts/test\.sh", f)


class Trials(unittest.TestCase):
    """What the trials showed the workflow must say."""

    def test_enamel_updates_have_one_name(self):
        for f in WORKFLOW_TEXT + ["docs/repo-setup.md"]:
            self.assertNotIn("Bring in", read(f), f)
        for f in ("workflow/bring-in.md", "workflow/shared.md", "docs/repo-setup.md"):
            self.assertIn("Update <name> to <version>", read(f), f)

    def test_an_issue_that_asks_for_a_protected_change_approves_it(self):
        self.assertIn("**The issue is the approval.**", read("workflow", "shared.md"))
        for f in ("agents/builder.md", "agents/fixer.md"):
            self.assertIn('"The issue is the approval"', read(f), f)

    def test_the_coordinator_comments_without_asking(self):
        for f in ("workflow/coordinate.md", "workflow/series.md", "workflow/merge.md"):
            self.assertIn("enamelware-board progress N <file>", read(f), f)
            self.assertRegex(read(f), r"gh issue comment N --body-file <file>`, (never with|without) `--repo`", f)
        for f in WORKFLOW_TEXT:
            self.assertNotRegex(read(f), r"gh issue comment [^`]*--repo|gh api [^`]*(-X|PATCH)", f)

    def test_the_coordinator_commits_and_pushes_what_the_checkers_leave(self):
        coordinate = read("workflow", "coordinate.md")
        self.assertIn("before the reviewer starts", coordinate)
        self.assertIn("if it made tidy-ups", coordinate)
        self.assertNotIn("push the reviewer's tidy-up", read("workflow", "finish.md"))

    def test_unfinished_work_is_saved_as_it_goes(self):
        self.assertIn("**Unfinished work is saved as it goes.**", read("workflow", "shared.md"))
        for name in ("build.md", "rework.md"):
            self.assertIn('"Unfinished work is saved as it goes"', read("workflow", name))

    def test_one_issue_of_a_series_can_be_tested_early(self):
        for f in ("workflow/series.md", "workflow/coordinate.md", "workflow/finish.md", "skills/operations/SKILL.md"):
            self.assertRegex(read(f), r"(test|tested) early", f)

    def test_lean(self):
        decisions = read("skills", "decisions", "SKILL.md")
        for words in ("## Lean", "lean organisation", "current release goal", "the smallest version", '"Not now"', '"Later" list',
                      "than the brief's size", "nothing the issue doesn't ask for", "make planned work easier"):
            self.assertIn(words, decisions)
        for f in ("commands/draft.md", "workflow/shared.md", "agents/refactor-scout.md"):
            self.assertIn('`enamelware:decisions`, "Lean"', read(f), f)
        self.assertIn("create nothing for it", read("commands", "draft.md"))

    def test_the_fixer_gets_its_reply_format_where_it_is_told_to_read(self):
        fix = read("workflow", "rework.md").split("## A fix round")[1]
        self.assertIn("READY FOR CHECKS: #N", fix)
        self.assertIn("Handed over: commit", fix)
        self.assertNotIn("build.md", fix)

    def test_argument_hints_are_quoted(self):
        for f in files("commands", ".md"):
            self.assertRegex(read(f), r'(?m)^argument-hint: "[^"]*"$', f)

    def test_both_migration_drafts_remove_the_colon_push_rule(self):
        for which in ("kettle-video", "enamel"):
            self.assertIn("`Bash(git push *:*)` is removed", read("docs", "v2-migration", which, "claude-md-section.md"))


class Wording(unittest.TestCase):
    def test_the_commands_go_by_their_plugin_names(self):
        for f in WORKFLOW_TEXT + files("bin") + ["README.md", "docs/repo-setup.md", "docs/tools.md"] + [
                os.path.join(d, "SKILL.md") for d in files("skills")]:
            text = read(f).replace("Its own commands keep their old names (/next next to", "")
            self.assertNotRegex(text, r"(?<![\w:/.}*-])/(next|draft|tidy)(?![\w./-])", f)

    def test_the_person_never_the_owner_or_the_designer(self):
        pages = ["docs/repo-setup.md", "docs/v2-migration/README.md",
                 "docs/v2-migration/kettle-video/claude-md-section.md", "docs/v2-migration/enamel/claude-md-section.md"]
        for f in WORKFLOW_TEXT + pages:
            with self.subTest(file=f):
                self.assertNotRegex(read(f).lower(), r"\bthe (owner|designer)\b")

    def test_no_device_is_named(self):
        for f in WORKFLOW_TEXT:
            with self.subTest(file=f):
                self.assertNotRegex(read(f), r"Steam Deck|Nova|Retroid|Armada|SteamOS")


class SettingsFiles(unittest.TestCase):
    NEEDED = ["name", "repo", "board.owner", "board.projectNumber", "board.projectId", "board.statusFieldId",
              "decisionLog", "agents.reviewer.writes", "agents.test-checker.writes", "agents.test-writer.writes",
              "agents.refactor-scout.code", "agents.finisher.writes", "research.sites", "tryBranch.commandsIn", "releases.by", "otherRepo.folder", "otherRepo.role", "tryBranch.how",
              "tidy.smokeCheck", "design.penpotFile", "designSystem.repo"]
    COLUMNS = {"Drafted", "Ready for dev", "Building", "More to do", "Ready for testing", "Done"}

    def test_both_have_what_is_read(self):
        for which, path in SETTINGS.items():
            with open(path) as f:
                settings = json.load(f)
            for key in self.NEEDED:
                value = settings
                for part in key.split("."):
                    value = value.get(part) if isinstance(value, dict) else None
                self.assertIsNotNone(value, f"{which}: {key}")
            self.assertEqual(set(settings["board"]["statusOptions"]), self.COLUMNS, which)
            self.assertIn(settings["releases"]["by"], ("person", "merge-step"))
            self.assertNotIn("fullCheckFails", settings, "one behaviour for every repo")
            self.assertIn("{branch}", settings["tryBranch"]["how"])

    def test_every_site_to_read_has_its_permission_rule_listed(self):
        for path in SETTINGS.values():
            with open(path) as f:
                for site in json.load(f)["research"]["sites"]:
                    self.assertIn(f"`WebFetch(domain:{site})`", read("docs", "repo-setup.md"))

    def test_releases_from_the_merge_step_say_how(self):
        for path in SETTINGS.values():
            with open(path) as f:
                releases = json.load(f)["releases"]
            needed = ["guide"] if releases["by"] == "person" else ["versionFile", "changelog", "tagMessage", "bumpWhen"]
            for key in needed:
                self.assertIn(key, releases)


if __name__ == "__main__":
    unittest.main()
