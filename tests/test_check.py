# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""enamelware-check runs the repo's checks and prints only the exit code, one
line and the failures; the full output stays out of the session, in git's own
folder.

Run: python3 -m unittest tests.test_check
"""

import os
import unittest

from tests.harness import Repo


class Check(Repo):
    def script(self, body):
        self.write("scripts/test.sh", "#!/bin/sh\n" + body)
        os.chmod(os.path.join(self.repo, "scripts", "test.sh"), 0o755)

    def test_a_pass_is_two_lines(self):
        self.script("seq 500\necho \"args: $*\"\necho all passed\n")
        r = self.run_bin("enamelware-check", "quick", "home_check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "exit code: 0\nsummary: all passed\n")
        with open(os.path.join(self.repo, ".git", "enamelware-check.log")) as f:
            self.assertIn("args: quick home_check", f.read())
        self.assertEqual(self.git("status", "--porcelain", "--", ".git").stdout, "")

    def test_a_failure_keeps_the_exit_code_and_names_what_failed(self):
        self.script("seq 5000\necho 'FAIL: test_x (tests.test_y)' >&2\nseq 5000\necho done\nexit 7\n")
        r = self.run_bin("enamelware-check", "full")
        self.assertEqual(r.returncode, 7)
        self.assertIn("exit code: 7", r.stdout)
        self.assertIn("FAIL: test_x", r.stdout)
        self.assertIn("enamelware-check.log", r.stdout)
        self.assertLess(len(r.stdout), 1000)

    def test_a_failure_that_names_nothing_shows_the_end(self):
        self.script("seq 5000\necho it stopped here\nexit 1\n")
        r = self.run_bin("enamelware-check")
        self.assertIn("it stopped here", r.stdout.split("failures:")[1])
        self.assertLess(len(r.stdout), 1000)

    def test_no_checks_to_run(self):
        self.assertEqual(self.run_bin("enamelware-check").returncode, 2)


if __name__ == "__main__":
    unittest.main()
