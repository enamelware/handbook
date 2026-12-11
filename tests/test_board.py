# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""enamelware-board acts only on this repo's cards and pull requests.

Ported from Kettle Video's board and pull request tests and Enamel's board
and merge step tests, run once with each repo's settings file. The board is
shared: the other repo's cards (some with the same numbers) and draft cards
are never listed or moved; a card just added is found through the issue
itself; pull requests merge only when every card they refer to is in Done,
in order, never past a restack; and issues close only through close-done.

Run: python3 -m unittest tests.test_board
"""

import unittest

from tests.harness import Repo, card, pr


def board_card(item_id, number, owner="enamelware"):
    return {"id": item_id, "project": {"number": number, "owner": {"login": owner}}}


class BoardCases:
    def setUp(self):
        super().setUp()
        self.set_state({
            "board": {"items": [
                card("K1", self.other, 3, "More to do", "Other: picker"),
                card("K2", self.other, 7, "Ready for dev", "Other: action bar"),
                card("D1", None, None, "Ready for dev", "A draft note"),
                card("M1", self.this, 52, "Ready for dev", "Refactor", ["refactor", "size:S"]),
                card("M2", self.this, 51, "Ready for dev", "Fix a test", ["bug", "size:S"]),
                card("K3", self.other, 51, "Building", "Other issue with the same number"),
                card("M3", self.this, 48, "Ready for testing", "Series 4/4"),
                card("M4", self.this, 40, "Done", "Merged the old way"),
                card("M5", self.this, 41, "Done", "Waits for its merge"),
                card("K4", self.other, 42, "Done", "Other repo's done card"),
            ]},
            "issue_cards": {
                f"{self.this}#60": [board_card("X0", 2), board_card("M9", 1)],
                f"{self.this}#61": [board_card("X1", 2)],
                f"{self.this}#62": [board_card("X2", 1, owner="someone-else")],
                f"{self.other}#63": [board_card("K9", 1)],
            },
            "prs": [pr(9, "issue-41")],
        })

    def board(self, *args):
        r = self.run_bin("enamelware-board", *args)
        return r.returncode, r.stdout, r.stderr

    def edited_cards(self):
        return [c[c.index("--id") + 1] for c in self.calls() if c[:2] == ["project", "item-edit"]]

    def test_list_shows_only_this_repos_issues(self):
        code, out, err = self.board("list")
        self.assertEqual(code, 0, err)
        rows = [line.split("\t") for line in out.splitlines()]
        self.assertEqual([r[0] for r in rows], ["52", "51", "48", "40", "41"])
        self.assertEqual(rows[0], ["52", "Ready for dev", "refactor,size:S", "Refactor"])

    def test_list_asks_for_every_card(self):
        self.board("list")
        call = self.calls()[0]
        self.assertEqual(call[call.index("--limit") + 1], "1000")

    def test_status_moves_this_repos_card_not_the_other_with_the_same_number(self):
        code, out, err = self.board("status", "51", "Building")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.edited_cards(), ["M2"])
        option = self.calls()[-1][self.calls()[-1].index("--single-select-option-id") + 1]
        self.assertEqual(option, self.settings["board"]["statusOptions"]["Building"])

    def test_an_unknown_column_is_refused(self):
        code, _, err = self.board("status", "51", "Shipped")
        self.assertEqual(code, 2)
        self.assertIn('no column called "Shipped"', err)

    def test_another_repos_issue_is_not_on_the_board(self):
        code, _, err = self.board("status", "7", "Building")
        self.assertNotEqual(code, 0)
        self.assertIn("not on the board", err)
        self.assertEqual(self.edited_cards(), [])

    def test_a_card_the_list_does_not_show_yet_is_found_through_the_issue(self):
        code, _, err = self.board("status", "60", "Building")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.edited_cards(), ["M9"])

    def test_cards_on_other_boards_only_are_not_on_this_board(self):
        for n in ("61", "62", "63"):
            code, _, err = self.board("status", n, "Building")
            self.assertNotEqual(code, 0, n)
            self.assertIn("not on the board", err)
        self.assertEqual(self.edited_cards(), [])

    def test_no_network_on_the_issue_lookup_says_not_on_the_board(self):
        state = self.state(); state["offline"] = True; self.set_state(state)
        code, _, err = self.board("status", "60", "Building")
        self.assertNotEqual(code, 0)
        self.assertIn("not on the board", err)

    def test_add_and_label_name_this_repo(self):
        self.assertEqual(self.board("add", "70")[0], 0)
        self.assertEqual(self.board("label", "70", "add", "decided")[0], 0)
        add, label = self.calls()
        self.assertIn(f"https://github.com/{self.this}/issues/70", add)
        self.assertEqual(label[label.index("--repo") + 1], self.this)

    def test_bad_numbers_and_labels_are_refused(self):
        self.assertEqual(self.board("add", "7; rm")[0], 2)
        self.assertEqual(self.board("label", "7", "add", "bad$label")[0], 2)
        self.assertEqual(self.calls(), [])

    def test_close_done_closes_only_this_repos_issues_without_an_open_pull_request(self):
        code, out, err = self.board("close-done")
        self.assertEqual(code, 0, err)
        closed = [c[2] for c in self.calls() if c[:2] == ["issue", "close"]]
        self.assertEqual(closed, ["40"])
        self.assertIn("#41 left open: its pull request #9 is not merged yet", out)

    def test_close_done_names_the_merged_pull_request(self):
        state = self.state(); state["prs"] = [pr(9, "issue-41", state="merged"), pr(8, "issue-40", state="merged")]
        self.set_state(state)
        self.board("close-done")
        comments = {c[2]: c[c.index("--comment") + 1] for c in self.calls() if c[:2] == ["issue", "close"]}
        self.assertEqual(comments["41"], "Merged into main by /enamelware:next, from pull request #9.")
        self.assertEqual(comments["40"], "Merged into main by /enamelware:next, from pull request #8.")

    def test_progress_comment_is_edited_in_place(self):
        state = self.state()
        state["comments"] = {"51": [{"id": 5, "body": "a note"}, {"id": 6, "body": "<!-- kettle-progress -->\nold"}]}
        self.set_state(state)
        code, out, _ = self.board("progress", "51")
        self.assertEqual(code, 0)
        self.assertIn("old", out)
        self.write("progress.md", "<!-- kettle-progress -->\nnew\n")
        self.assertEqual(self.board("progress", "51", "progress.md")[0], 0)
        self.assertIn("repos/%s/issues/comments/6" % self.this, self.calls()[-1])
        state = self.state()
        self.assertEqual([c["body"] for c in state["comments"]["51"]], ["a note", "<!-- enamelware-progress -->\nnew\n"],
                         "the old marker becomes the new one, in the same comment")
        self.write("bad.md", "no marker\n")
        self.assertEqual(self.board("progress", "51", "bad.md")[0], 2)


    def test_both_progress_markers_are_read_and_only_one_comment_is_kept(self):
        for marker in ("<!-- kettle-progress -->", "<!-- enamelware-progress -->"):
            with self.subTest(marker=marker):
                state = self.state()
                state["comments"] = {"52": [{"id": 4, "body": "a note"}, {"id": 8, "body": marker + "\nwhere it was"}]}
                self.set_state(state)
                code, out, _ = self.board("progress", "52")
                self.assertEqual(code, 0)
                self.assertIn("where it was", out)
                self.write("progress.md", "<!-- enamelware-progress -->\nwhere it is\n")
                self.assertEqual(self.board("progress", "52", "progress.md")[0], 0)
                self.assertEqual(len(self.state()["comments"]["52"]), 2)

    def test_a_new_progress_comment_gets_the_new_marker(self):
        self.write("progress.md", "<!-- kettle-progress -->\nstarted\n")
        self.assertEqual(self.board("progress", "52", "progress.md")[0], 0)
        self.assertEqual(self.state()["comments"]["52"][0]["body"], "<!-- enamelware-progress -->\nstarted\n")

    def test_merging_an_issue_without_a_progress_comment_posts_one_short_comment(self):
        self.assertNotEqual(self.board("progress", "40")[0], 0, "there is none")
        for _ in range(2):  # safe to repeat
            code, out, err = self.board("merged", "40", "abc1234")
            self.assertEqual(code, 0, err)
        self.assertEqual([c["body"] for c in self.state()["comments"]["40"]], ["**Merged**\n\nMerged into main as abc1234."])

    def test_merging_an_issue_with_a_progress_comment_posts_nothing(self):
        for marker in ("<!-- kettle-progress -->", "<!-- enamelware-progress -->"):
            state = self.state(); state["comments"] = {"40": [{"id": 3, "body": marker + "\nx"}]}; self.set_state(state)
            code, out, _ = self.board("merged", "40", "abc1234")
            self.assertEqual(code, 0)
            self.assertIn("update that one", out)
            self.assertEqual(len(self.state()["comments"]["40"]), 1)

    def test_merged_needs_a_commit(self):
        self.assertEqual(self.board("merged", "40", "soon")[0], 2)


class PullRequestCases:
    def setUp(self):
        super().setUp()
        self.set_state({
            "board": {"items": [
                card("A", self.this, 1, "Done"), card("B", self.this, 2, "Ready for testing"),
                card("C", self.this, 3, "Done"), card("D", self.this, 4, "Done"),
                card("E", self.this, 5, "Done"), card("F", self.this, 6, "Ready for testing"),
                card("G", self.this, 7, "Done", labels=["restack"]),
                card("H", self.other, 2, "Done"),
            ]},
            "prs": [
                pr(11, "issue-1"),
                pr(12, "issue-2"),
                pr(13, "issue-3", base="issue-1"),
                pr(14, "issue-4", refs=[4, 6]),
                pr(17, "issue-7"),
                pr(18, "feature-x", refs=[5]),
            ],
        })

    def prs(self):
        r = self.run_bin("enamelware-board", "prs")
        self.assertEqual(r.returncode, 0, r.stderr)
        return {int(line.split("\t")[0]): line.split("\t") for line in r.stdout.splitlines()}

    def merge_file(self, text="Refs #1: the first issue\n\nCo-Authored-By: Example\n"):
        self.write("msg.txt", text)
        return "msg.txt"

    def test_only_done_cards_into_main_are_ready_to_merge(self):
        rows = self.prs()
        self.assertEqual(rows[11][4], "merge")
        self.assertEqual(rows[12][4], "waits: #2 Ready for testing")
        self.assertEqual(rows[13][4], "waits for #1")
        self.assertEqual(rows[14][4], "waits: #6 Ready for testing")
        self.assertEqual(rows[17][4], "waits: #7 restack onto main")
        self.assertNotIn(18, rows, "a hand-made branch is never touched")

    def test_pr_finds_the_issues_own_pull_request_and_a_bundles(self):
        r = self.run_bin("enamelware-board", "pr", "6")
        self.assertTrue(r.stdout.startswith("14\tissue-4"), r.stdout)
        r = self.run_bin("enamelware-board", "pr", "9")
        self.assertEqual(r.stdout, "")

    def push_branch(self, n):
        self.git("switch", "--quiet", "-c", f"issue-{n}")
        self.write("page.txt", f"changed by issue {n}\n")
        self.git("commit", "--quiet", "-am", f"WIP issue-{n}: code")
        self.git("push", "--quiet", "-u", "origin", f"issue-{n}")
        self.git("switch", "--quiet", "main")

    def test_merge_squashes_a_done_card_and_points_the_one_built_on_it_at_main(self):
        self.push_branch(1)
        r = self.run_bin("enamelware-board", "pr-merge", "11", self.merge_file())
        self.assertEqual(r.returncode, 0, r.stderr)
        merge = [c for c in self.calls() if c[:2] == ["pr", "merge"]][0]
        self.assertIn("--squash", merge)
        self.assertEqual(merge[merge.index("--subject") + 1], "Refs #1: the first issue")
        self.assertEqual(merge[merge.index("--body") + 1], "Co-Authored-By: Example")
        self.assertIn("--match-head-commit", merge)
        self.assertEqual([p["baseRefName"] for p in self.state()["prs"] if p["number"] == 13], ["main"])
        self.assertFalse([c for c in self.calls() if c[:2] == ["issue", "close"]], "only close-done closes")

    def test_merge_never_touches_a_card_outside_done_or_a_waiting_one(self):
        for p in ("12", "13", "14", "17", "18"):
            r = self.run_bin("enamelware-board", "pr-merge", p, self.merge_file("Refs #2: x\n"))
            self.assertEqual(r.returncode, 2, p)
        self.assertFalse([c for c in self.calls() if c[:2] == ["pr", "merge"]])

    def test_merge_refuses_when_githubs_branch_is_not_the_local_one(self):
        self.push_branch(1)
        self.git("switch", "--quiet", "issue-1")
        self.write("page.txt", "not pushed\n")
        self.git("commit", "--quiet", "-am", "WIP issue-1: local only")
        self.git("switch", "--quiet", "main")
        r = self.run_bin("enamelware-board", "pr-merge", "11", self.merge_file())
        self.assertEqual(r.returncode, 2)
        self.assertIn("push it first", r.stderr)

    def test_merge_needs_a_refs_subject(self):
        self.push_branch(1)
        r = self.run_bin("enamelware-board", "pr-merge", "11", self.merge_file("Fixes #1\n"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("Refs #N", r.stderr)

    def test_retarget_refuses_before_the_base_is_merged(self):
        r = self.run_bin("enamelware-board", "pr-retarget", "issue-1")
        self.assertEqual(r.returncode, 2)
        self.assertIn("no merged pull request yet", r.stderr)

    def test_open_writes_refs_never_closes_and_adds_the_repos_try_line(self):
        self.write("note.md", "One plain sentence.\n")
        r = self.run_bin("enamelware-board", "pr-open", "issue-1", "5", "--note", "note.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        create = [c for c in self.calls() if c[:2] == ["pr", "create"]][0]
        self.assertEqual(create[create.index("--base") + 1], "issue-1")
        self.assertEqual(create[create.index("--head") + 1], "issue-5")
        body = create[create.index("--body") + 1]
        self.assertTrue(body.startswith("Refs #5\n\nOne plain sentence."), body)
        line = self.settings["tryBranch"].get("pullRequestLine")
        if line:
            self.assertIn(line.replace("{branch}", "issue-5"), body)
        else:
            self.assertNotIn("Try", body)

    def test_open_a_bundle_lists_every_issue(self):
        self.run_bin("enamelware-board", "pr-open", "main", "5", "8")
        create = [c for c in self.calls() if c[:2] == ["pr", "create"]][0]
        self.assertTrue(create[create.index("--body") + 1].startswith("Refs #5\nRefs #8"))

    def test_open_is_safe_to_repeat(self):
        r = self.run_bin("enamelware-board", "pr-open", "main", "1")
        self.assertEqual(r.returncode, 0)
        self.assertIn("(already open)", r.stdout)
        self.assertFalse([c for c in self.calls() if c[:2] == ["pr", "create"]])

    def test_open_refuses_other_bases_closing_words_and_itself(self):
        self.write("note.md", "Closes #5\n")
        for args in (["develop", "5"], ["issue-5", "5"], ["main", "5", "--note", "note.md"]):
            self.assertEqual(self.run_bin("enamelware-board", "pr-open", *args).returncode, 2, args)
        self.assertFalse([c for c in self.calls() if c[:2] == ["pr", "create"]])


class Gaps(Repo):
    """An app that needs something its design system lacks files it there and waits."""

    which = "kettle-video"
    SYSTEM = "enamelware/enamel"

    def setUp(self):
        super().setUp()
        self.set_state({"board": {"items": [card("M1", self.this, 51, "Building"),
                                            card("E1", self.SYSTEM, 9, "Ready for dev")]}})
        self.write("gap.md", "What it is: a message that stands on its own.\n")

    def gap(self, title="A message on its own", n="51"):
        return self.run_bin("enamelware-board", "gap", n, title, "gap.md")

    def edits(self):
        return [c for c in self.calls() if c[:2] == ["project", "item-edit"]]

    def test_one_issue_in_the_design_systems_repo_in_drafted_linked_both_ways(self):
        r = self.gap()
        self.assertEqual(r.returncode, 0, r.stderr)
        filed = self.state()["issues"]
        self.assertEqual([(i["repo"], i["title"], i["labels"]) for i in filed], [(self.SYSTEM, "A message on its own", ["gap"])])
        self.assertIn("a message that stands on its own", filed[0]["body"])
        self.assertIn(f"{self.this}#51", filed[0]["body"])
        self.assertIn("ADDED-500", self.edits()[0])
        self.assertIn(self.settings["board"]["statusOptions"]["Drafted"], self.edits()[0])
        self.assertIn(f"{self.SYSTEM}#500", self.state()["comments"]["51"][0]["body"])
        label = [c for c in self.calls() if c[:2] == ["issue", "edit"]][0]
        self.assertEqual(label[2:], ["51", "--repo", self.this, "--add-label", "needs enamel"])

    def test_running_it_again_files_nothing_twice(self):
        self.gap()
        r = self.gap(title="a message on its own")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already filed", r.stdout)
        self.assertEqual(len(self.state()["issues"]), 1)
        self.assertEqual(len(self.state()["comments"]["51"]), 1)

    def test_one_issue_per_gap(self):
        self.gap()
        self.gap(title="A wider badge")
        self.assertEqual(len(self.state()["issues"]), 2)
        self.assertEqual(len(self.state()["comments"]["51"]), 2)

    def test_a_gap_already_on_its_way_keeps_its_column(self):
        state = self.state()
        state["issues"] = [{"repo": self.SYSTEM, "number": 9, "title": "A message on its own", "labels": ["gap"]}]
        self.set_state(state)
        self.assertEqual(self.gap().returncode, 0)
        self.assertEqual(self.edits(), [])

    def test_the_design_system_is_the_one_the_settings_name(self):
        import json
        self.settings["designSystem"]["repo"] = "someone/else"
        self.write(".claude/enamelware.json", json.dumps(self.settings))
        self.gap()
        self.assertEqual(self.state()["issues"][0]["repo"], "someone/else")

    def test_refused_without_a_file_or_a_number(self):
        self.assertEqual(self.gap(n="x").returncode, 2)
        self.assertEqual(self.run_bin("enamelware-board", "gap", "51", "t", "none.md").returncode, 2)
        self.assertEqual(self.calls(), [])


class CandidateCases:
    """A rule other repos would need too is filed in the handbook, whichever repo found it."""

    def setUp(self):
        super().setUp()
        self.write("rule.md", "Why: a test left files behind.\n")

    def candidate(self, rule="Tests clean up after themselves"):
        return self.run_bin("enamelware-board", "candidate", "51", rule, "rule.md")

    def test_one_issue_in_the_handbook_linked_both_ways(self):
        r = self.candidate()
        self.assertEqual(r.returncode, 0, r.stderr)
        filed = self.state()["issues"]
        self.assertEqual([(i["repo"], i["title"], i["labels"]) for i in filed],
                         [("enamelware/handbook", "Handbook candidate: Tests clean up after themselves", ["candidate"])])
        self.assertIn(f"{self.this}#51", filed[0]["body"])
        self.assertIn("(handbook candidate, handbook#500)", r.stdout)
        self.assertIn("enamelware/handbook#500", self.state()["comments"]["51"][0]["body"])
        label = [c for c in self.calls() if c[:2] == ["issue", "edit"]][0]
        self.assertEqual(label[2:], ["51", "--repo", self.this, "--add-label", "handbook candidate"])
        self.assertFalse([c for c in self.calls() if c[0] == "project"], "never on the board")

    def test_one_already_filed_is_reused_even_when_closed(self):
        self.candidate()
        state = self.state(); state["issues"][0]["state"] = "closed"; self.set_state(state)
        r = self.candidate()
        self.assertIn("already filed", r.stdout)
        self.assertEqual(len(self.state()["issues"]), 1)
        self.assertEqual(len(self.state()["comments"]["51"]), 1)


class KettleVideoCandidates(CandidateCases, Repo):
    which = "kettle-video"


class EnamelCandidates(CandidateCases, Repo):
    which = "enamel"


class TheDesignSystemItself(Repo):
    which = "enamel"

    def test_files_no_gaps_on_itself(self):
        self.write("gap.md", "x\n")
        r = self.run_bin("enamelware-board", "gap", "5", "t", "gap.md")
        self.assertEqual(r.returncode, 2)
        self.assertIn("this repo is the design system", r.stderr)


class KettleVideoBoard(BoardCases, Repo):
    which = "kettle-video"


class EnamelBoard(BoardCases, Repo):
    which = "enamel"


class KettleVideoPullRequests(PullRequestCases, Repo):
    which = "kettle-video"


class EnamelPullRequests(PullRequestCases, Repo):
    which = "enamel"


class NoSettings(Repo):
    def test_says_plainly_when_the_settings_file_is_missing(self):
        self.git("rm", "--quiet", ".claude/enamelware.json")
        r = self.run_bin("enamelware-board", "list")
        self.assertEqual(r.returncode, 2)
        self.assertIn("repo-setup.md", r.stderr)


if __name__ == "__main__":
    unittest.main()
