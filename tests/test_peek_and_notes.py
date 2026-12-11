# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""enamelware-peek reads the other repo named in the settings, read-only, and
enamelware-forget-note deletes only a plain memory note of this project.

Ported from both repos' peek tests (Kettle Video reads Enamel, Enamel reads
Kettle Video) and their memory-note scripts.

Run: python3 -m unittest tests.test_peek_and_notes
"""

import os

from tests.harness import Repo


class PeekCases:
    def setUp(self):
        super().setUp()
        folder = self.settings["otherRepo"]["folder"]
        self.neighbour = os.path.join(self.tmp, folder)
        self.git("init", "--quiet", "--initial-branch=main", self.neighbour, cwd=self.tmp)
        with open(os.path.join(self.neighbour, "VERSION"), "w") as f:
            f.write("0.15.0\n")
        self.git("add", "VERSION", cwd=self.neighbour)
        self.git("commit", "--quiet", "-m", "Release 0.15.0", cwd=self.neighbour)
        self.git("tag", "v0.15.0", cwd=self.neighbour)
        self.tags_before = self.git("tag", cwd=self.neighbour).stdout

    def peek(self, *args):
        return self.run_bin("enamelware-peek", *args)

    def test_reads_the_neighbour_named_in_the_settings(self):
        r = self.peek("show", "v0.15.0:VERSION")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "0.15.0")
        self.assertIn("Release 0.15.0", self.peek("log", "--oneline", "-1").stdout)

    def test_tag_always_lists(self):
        r = self.peek("tag", "--sort=-version:refname")
        self.assertEqual(r.stdout.split(), ["v0.15.0"])
        r = self.peek("tag", "v9.9.9")  # with --list in front, only a pattern: creates nothing
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.git("tag", cwd=self.neighbour).stdout, self.tags_before)

    def test_refuses_anything_but_read_only_commands(self):
        for args in (["commit"], ["push"], ["checkout", "main"], ["config", "x", "y"], ["tag", "-d", "v0.15.0"],
                     ["log", "--output=x"], ["log", "--out=x"], ["diff", "--ext-diff"], ["diff", "--no-index", "/", "/"]):
            r = self.peek(*args)
            self.assertEqual(r.returncode, 2, args)
        self.assertEqual(self.git("tag", cwd=self.neighbour).stdout, self.tags_before)
        self.assertFalse(os.path.exists(os.path.join(self.repo, "x")))

    def test_a_missing_neighbour_says_how_to_get_it(self):
        os.rename(self.neighbour, self.neighbour + "-moved")
        r = self.peek("log")
        self.assertEqual(r.returncode, 2)
        self.assertIn("git clone https://github.com/" + self.settings["otherRepo"]["repo"], r.stderr)


class KettleVideoPeek(PeekCases, Repo):
    which = "kettle-video"


class EnamelPeek(PeekCases, Repo):
    which = "enamel"


class NoOtherRepo(Repo):
    def test_a_repo_without_another_repo_says_so(self):
        import json
        path = os.path.join(self.repo, ".claude", "enamelware.json")
        settings = dict(self.settings); settings.pop("otherRepo")
        with open(path, "w") as f:
            json.dump(settings, f)
        r = self.run_bin("enamelware-peek", "log")
        self.assertEqual(r.returncode, 2)
        self.assertIn("reads no other repo", r.stderr)


class ForgetNote(Repo):
    def setUp(self):
        super().setUp()
        real = os.path.realpath(self.repo)
        name = "".join(c if c.isalnum() else "-" for c in real)
        self.folder = os.path.join(self.tmp, ".claude", "projects", name, "memory")
        os.makedirs(self.folder)
        for note in ("old-fact.md", "MEMORY.md"):
            with open(os.path.join(self.folder, note), "w") as f:
                f.write("x\n")

    def test_deletes_a_plain_note(self):
        r = self.run_bin("enamelware-forget-note", "old-fact.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.folder, "old-fact.md")))
        self.assertIn("MEMORY.md", r.stdout)

    def test_refuses_the_index_paths_and_other_files(self):
        os.symlink(os.path.join(self.repo, "page.txt"), os.path.join(self.folder, "link.md"))
        for name in ("MEMORY.md", "../x.md", "/etc/passwd", ".hidden.md", "notes.txt", "a..b.md", "link.md", "missing.md"):
            self.assertEqual(self.run_bin("enamelware-forget-note", name).returncode, 2, name)
        self.assertTrue(os.path.exists(os.path.join(self.folder, "MEMORY.md")))
        self.assertTrue(os.path.exists(os.path.join(self.repo, "page.txt")))


if __name__ == "__main__":
    import unittest
    unittest.main()
