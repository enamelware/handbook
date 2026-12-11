# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""A pull request built on another issue's branch merges without conflicts
after that one is squashed into main (enamelware-restack), and finished
branches are deleted only once main holds their files (enamelware-branch-done).

Ported from Enamel's restack test, with real git in a throwaway repo and a
bare repo as its "GitHub". Issue 1 changes a line in two work-in-progress
commits; issue 2, built on issue 1, changes the same line again. The merge
step squashes issue 1 into main as "Refs #1: ...", and main moves on.

Run: python3 -m unittest tests.test_restack
"""

import os

from tests.harness import Repo

LINES = ["one", "two", "three", "four", "five"]


class Restack(Repo):
    def setUp(self):
        super().setUp()
        self.git("switch", "--quiet", "-c", "issue-1")
        self.edit(1, "two, issue 1 draft")
        self.commit("WIP issue-1: code")
        self.edit(1, "two, issue 1 final")
        self.commit("WIP issue-1: fixes round 1")
        self.git("push", "--quiet", "-u", "origin", "issue-1")
        self.git("switch", "--quiet", "-c", "issue-2")
        self.edit(1, "two, issue 2")
        self.edit(2, "three, issue 2")
        self.commit("WIP issue-2: code")
        self.git("push", "--quiet", "-u", "origin", "issue-2")

    def lines(self, ref):
        return self.git("show", f"{ref}:page.txt").stdout.splitlines()

    def edit(self, i, text):
        with open(os.path.join(self.repo, "page.txt")) as f:
            lines = f.read().splitlines()
        lines[i] = text
        self.write("page.txt", "\n".join(lines) + "\n")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", message)

    def squash_issue_1(self, tamper=False):
        """What GitHub's squash merge does: one commit on main with issue 1's final files."""
        self.git("switch", "--quiet", "main")
        self.git("restore", "--source=origin/issue-1", "--staged", "--worktree", ".")
        if tamper:
            self.edit(4, "five, changed by hand")
        self.commit("Refs #1: issue one")
        self.edit(4, "five, main later")
        self.commit("Refs #3: something else")
        self.git("push", "--quiet", "origin", "main")

    def restack(self):
        r = self.run_bin("enamelware-restack", "2", "1")
        return r.returncode, r.stdout + r.stderr

    def assert_stopped_cleanly(self, before):
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "main")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")
        self.assertEqual(self.git("rev-parse", "issue-2").stdout, before, "issue-2 was left changed")

    def test_a_plain_merge_would_conflict(self):
        self.squash_issue_1()
        self.git("switch", "--quiet", "issue-2")
        self.assertNotEqual(self.git("merge", "--no-edit", "origin/main", check=False).returncode, 0)
        self.git("merge", "--abort")

    def test_restack_merges_cleanly_and_keeps_every_change(self):
        self.squash_issue_1()
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        self.assertEqual(self.lines("origin/issue-2"),
                         ["one", "two, issue 2", "three, issue 2", "four", "five, main later"])
        self.assertEqual(self.git("merge-base", "--is-ancestor", "origin/main", "origin/issue-2",
                                  check=False).returncode, 0)
        self.assertEqual(self.git("branch", "--show-current").stdout.strip(), "main")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_refuses_once_the_base_branch_is_gone(self):
        self.squash_issue_1()
        self.git("push", "--quiet", "origin", "--delete", "issue-1")
        self.git("fetch", "--quiet", "--prune", "origin")
        code, out = self.restack()
        self.assertEqual(code, 2)
        self.assertIn("before issue-1 is deleted", out)

    def test_refuses_before_the_base_is_merged(self):
        self.git("switch", "--quiet", "main")
        code, out = self.restack()
        self.assertEqual(code, 2)
        self.assertIn("merge issue-1 first", out)

    def test_refuses_when_the_squash_has_other_files(self):
        self.squash_issue_1(tamper=True)
        before = self.git("rev-parse", "origin/issue-2").stdout
        code, out = self.restack()
        self.assertEqual(code, 2)
        self.assertIn("differs from issue-1", out)
        self.assertEqual(self.git("rev-parse", "origin/issue-2").stdout, before)

    def test_a_failed_push_goes_back_and_can_run_again(self):
        self.squash_issue_1()
        before = self.git("rev-parse", "issue-2").stdout
        self.git("remote", "set-url", "--push", "origin", os.path.join(self.tmp, "nowhere.git"))
        code, out = self.restack()
        self.assertEqual(code, 2, out)
        self.assertIn("couldn't push issue-2", out)
        self.assert_stopped_cleanly(before)
        self.git("remote", "set-url", "--push", "origin", self.origin)
        code, out = self.restack()
        self.assertEqual(code, 0, out)

    def test_a_real_conflict_goes_back_and_a_rework_lets_it_through(self):
        self.git("switch", "--quiet", "issue-1")
        self.edit(2, "three, issue 1 late fix")
        self.commit("WIP issue-1: fixes round 2")
        self.git("push", "--quiet", "origin", "issue-1")
        self.squash_issue_1()
        before = self.git("rev-parse", "issue-2").stdout
        code, out = self.restack()
        self.assertEqual(code, 3, out)
        self.assertIn("conflicts with issue-1's final commit", out)
        self.assert_stopped_cleanly(before)
        self.git("switch", "--quiet", "issue-2")
        self.assertNotEqual(self.git("merge", "--no-edit", "origin/issue-1", check=False).returncode, 0)
        self.write("page.txt", "one\ntwo, issue 2\nthree, both\nfour\nfive\n")
        self.commit("WIP issue-2: issue-1's final commit merged")
        self.git("push", "--quiet", "origin", "issue-2")
        self.git("switch", "--quiet", "main")
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        self.assertEqual(self.lines("origin/issue-2"),
                         ["one", "two, issue 2", "three, both", "four", "five, main later"])

    def test_a_merge_that_keeps_the_commits_is_a_plain_merge(self):
        self.git("switch", "--quiet", "main")
        self.git("merge", "--quiet", "--no-ff", "--no-edit", "origin/issue-1")
        self.git("push", "--quiet", "origin", "main")
        code, out = self.restack()
        self.assertEqual(code, 0, out)
        self.git("fetch", "--quiet", "origin")
        self.assertEqual(self.lines("origin/issue-2")[1:3], ["two, issue 2", "three, issue 2"])

    def test_refuses_with_uncommitted_changes_or_bad_numbers(self):
        self.write("page.txt", "dirty\n")
        self.assertEqual(self.restack()[0], 2)
        self.assertEqual(self.run_bin("enamelware-restack", "2", "x").returncode, 2)


class BranchDone(Repo):
    which = "enamel"

    def make_branch(self, same_as_main):
        self.git("switch", "--quiet", "-c", "issue-5")
        if not same_as_main:
            self.write("page.txt", "only on the branch\n")
            self.git("commit", "--quiet", "-am", "WIP issue-5: code")
        self.git("push", "--quiet", "-u", "origin", "issue-5")
        self.git("switch", "--quiet", "main")

    def branches(self):
        self.git("fetch", "--quiet", "--prune", "origin")
        return self.git("branch", "-a", "--format=%(refname:short)").stdout.split()

    def test_deletes_a_branch_main_already_holds(self):
        self.make_branch(same_as_main=True)
        r = self.run_bin("enamelware-branch-done", "5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("issue-5", self.branches())
        self.assertNotIn("origin/issue-5", self.branches())

    def test_keeps_a_branch_with_work_main_lacks(self):
        self.make_branch(same_as_main=False)
        r = self.run_bin("enamelware-branch-done", "5")
        self.assertEqual(r.returncode, 2)
        self.assertIn("differs from main", r.stderr)
        self.assertIn("issue-5", self.branches())

    def test_refuses_while_main_has_unpushed_commits(self):
        self.make_branch(same_as_main=True)
        self.write("page.txt", "unpushed\n")
        self.git("commit", "--quiet", "-am", "Refs #9: not pushed")
        r = self.run_bin("enamelware-branch-done", "5")
        self.assertEqual(r.returncode, 2)
        self.assertIn("push main first", r.stderr)

    def test_skips_what_is_already_gone(self):
        r = self.run_bin("enamelware-branch-done", "5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("no local branch", r.stdout)
        self.assertIn("not on GitHub", r.stdout)


if __name__ == "__main__":
    import unittest
    unittest.main()
