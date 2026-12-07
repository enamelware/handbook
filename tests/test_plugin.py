# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""The plugin's shape: what it ships, how its files are written, and the
limits v2 set for the /next coordinator.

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
        self.assertEqual(names, ["enamelware-board", "enamelware-branch-done", "enamelware-forget-note",
                                 "enamelware-peek", "enamelware-restack"])
        for f in files("bin"):
            self.assertTrue(os.access(os.path.join(ROOT, f), os.X_OK), f)

    def test_the_code_licence_is_there(self):
        self.assertIn("MIT License", read("LICENSE-CODE"))
        self.assertIn("Copyright (c) 2026 Mario Carabotta", read("LICENSE-CODE"))
        self.assertIn("[MIT License](LICENSE-CODE)", read("README.md"))

    def test_version(self):
        manifest = json.loads(read(".claude-plugin", "plugin.json"))
        self.assertEqual(manifest["version"], "2.0.0")
        self.assertEqual(manifest["license"], "CC-BY-4.0 AND MIT")

    def test_commands_and_agents(self):
        self.assertEqual(files("commands", ".md"), ["commands/draft.md", "commands/next.md", "commands/tidy.md"])
        self.assertEqual(files("agents", ".md"), ["agents/refactor-scout.md", "agents/reviewer.md",
                                                  "agents/test-checker.md", "agents/test-writer.md"])

    def test_every_code_file_carries_the_mit_header(self):
        for f in CODE:
            with self.subTest(file=f):
                head = read(f)[:600]
                self.assertIn("SPDX-License-Identifier: MIT", head)
                self.assertIn("Copyright (c) 2026 Mario Carabotta", head)


class Agents(unittest.TestCase):
    def front(self, name):
        return read("agents", name + ".md").split("---")[1]

    def test_no_hooks_of_their_own(self):
        for name in ("reviewer", "test-checker", "test-writer", "refactor-scout"):
            self.assertNotIn("hooks:", self.front(name), name)

    def test_models(self):
        self.assertIn("model: sonnet", self.front("test-writer"))
        self.assertIn("model: opus", self.front("refactor-scout"))
        self.assertNotIn("model:", self.front("reviewer"))
        self.assertNotIn("model:", self.front("test-checker"))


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
                  "agents/reviewer.md"):
            self.assertNotIn("scripts/test.sh full", read(f), f)
        self.assertIn("Never run `scripts/test.sh full`", read("workflow", "shared.md"))


class Wording(unittest.TestCase):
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
              "agents.refactor-scout.code", "releases.by", "otherRepo.folder", "otherRepo.role", "tryBranch.how",
              "fullCheckFails", "tidy.smokeCheck"]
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
            self.assertIn(settings["fullCheckFails"], ("fix-issue", "more-to-do"))
            self.assertIn("{branch}", settings["tryBranch"]["how"])

    def test_releases_from_the_merge_step_say_how(self):
        for path in SETTINGS.values():
            with open(path) as f:
                releases = json.load(f)["releases"]
            needed = ["guide"] if releases["by"] == "person" else ["versionFile", "changelog", "tagMessage", "bumpWhen"]
            for key in needed:
                self.assertIn(key, releases)


if __name__ == "__main__":
    unittest.main()
