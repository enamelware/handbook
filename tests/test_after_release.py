# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""enamelware-after-release runs the settings' "releases.afterRelease" command
with the version, only on main and only for a released version; a failure is
reported and the tag stays.

Run: python3 -m unittest tests.test_after_release
"""

import json
import os
import unittest

from tests.harness import Repo


class AfterRelease(Repo):
    which = "enamel"

    def setUp(self):
        super().setUp()
        self.write("after.py", "import os, sys\nopen(os.environ['RAN'], 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
                               "print('said something')\nsys.exit(int(os.environ.get('CODE', 0)))\n")
        self.ran = os.path.join(self.tmp, "ran.txt")
        self.env["RAN"] = self.ran
        self.use("python3 after.py --attach")
        self.git("tag", "-a", "v0.16.0", "-m", "Enamel 0.16.0")
        self.git("push", "--quiet", "origin", "v0.16.0")
        self.tags = self.remote_tags()

    def use(self, command):
        self.settings["releases"]["afterRelease"] = command
        self.write(".claude/enamelware.json", json.dumps(self.settings))
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "settings")
        self.git("push", "--quiet", "origin", "main")

    def remote_tags(self):
        return self.git("ls-remote", "--tags", "origin").stdout

    def after(self, version="0.16.0"):
        return self.run_bin("enamelware-after-release", version)

    def runs(self):
        if not os.path.exists(self.ran):
            return []
        with open(self.ran) as f:
            return f.read().splitlines()

    def test_the_command_gets_the_version(self):
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.runs(), ["--attach 0.16.0"])
        self.assertNotIn("said something", r.stdout)

    def test_no_command_is_nothing_to_do(self):
        for command in ("", "  "):
            self.use(command)
            r = self.after()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("nothing to run", r.stdout)
        self.assertEqual(self.runs(), [])

    def test_enamels_draft_settings_leave_it_empty(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "docs", "v2-migration", "enamel", "enamelware.json")) as f:
            releases = json.load(f)["releases"]
        self.assertEqual(releases["afterRelease"], "")
        self.assertIn("tools/penpot_export.py", releases["afterReleaseNote"])

    def test_a_failure_is_reported_and_the_tag_stays(self):
        self.env["CODE"] = "5"
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn("exit code 5", r.stderr)
        self.assertIn("v0.16.0 stays released", r.stderr)
        self.assertIn("said something", r.stderr)
        self.assertEqual(self.remote_tags(), self.tags)

    def test_a_command_that_cannot_run_is_a_failure(self):
        self.use("no-such-command")
        self.assertEqual(self.after().returncode, 1)

    def test_only_released_versions(self):
        self.git("tag", "v0.17.0")  # a tag that never reached GitHub
        for version in ("0.17.0", "0.18.0", "v0.16.0", "--help", ""):
            self.assertEqual(self.after(version).returncode, 2, version)
        self.assertEqual(self.runs(), [])

    def test_a_tag_that_is_not_on_main_is_not_a_release(self):
        self.git("switch", "--quiet", "-c", "issue-9")
        self.git("commit", "--quiet", "--allow-empty", "-m", "WIP issue-9: code")
        self.git("tag", "-a", "v0.17.0", "-m", "x")
        self.git("push", "--quiet", "origin", "v0.17.0")
        self.git("switch", "--quiet", "main")
        self.assertEqual(self.after("0.17.0").returncode, 2)
        self.assertEqual(self.runs(), [])

    def test_only_on_a_clean_up_to_date_main(self):
        self.git("switch", "--quiet", "-c", "issue-9")
        self.assertIn("only on main", self.after().stderr)
        self.git("switch", "--quiet", "main")
        self.write("page.txt", "changed\n")
        self.assertIn("uncommitted", self.after().stderr)
        self.git("commit", "--quiet", "-am", "not pushed")
        self.assertIn("differs from GitHub", self.after().stderr)
        self.assertEqual(self.runs(), [])

    def test_a_tag_moved_or_deleted_by_the_command_is_reported(self):
        self.write("untag.py", "import subprocess\nsubprocess.run(['git', 'push', '--quiet', 'origin', '--delete', 'v0.16.0'])\n")
        self.use("python3 untag.py")
        r = self.after()
        self.assertEqual(r.returncode, 3)
        self.assertIn("refs/tags/v0.16.0", r.stderr)

    def test_nothing_runs_through_a_shell(self):
        self.use("python3 after.py one; touch " + os.path.join(self.tmp, "made"))
        self.after()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "made")))


if __name__ == "__main__":
    unittest.main()
