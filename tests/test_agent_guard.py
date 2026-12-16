# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""The agent guard (hooks/agent_guard.py) keeps each helper agent in its lane
and asks first before a push that names its target with a colon.

Ported from Kettle Video's and Enamel's guard tests. The guard is run the way
Claude Code runs a plugin hook: the tool call as JSON on stdin, the agent
named by its "agent_type" ("enamelware:reviewer" and so on), and the project
folder holding one of the two repos' settings files, which give the write
areas. Calls from the main session or any other agent only get the push check.

Run: python3 -m unittest tests.test_agent_guard
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

from tests.harness import GIT_ENV, ROOT, SETTINGS

GUARD = os.path.join(ROOT, "hooks", "agent_guard.py")
ALL_ROLES = ("reviewer", "test-checker", "test-writer", "refactor-scout")  # the checking agents: an allow-list
BUILDERS = ("builder", "fixer", "finisher")  # any plain command goes on to the permission rules
EVERY_AGENT = ALL_ROLES + BUILDERS


def guard(call, project, role=None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project, **GIT_ENV)
    args = [sys.executable, GUARD] + ([role] if role else [])
    r = subprocess.run(args, input=call if isinstance(call, str) else json.dumps(call),
                       capture_output=True, text=True, env=env, timeout=10)
    return r


class Project(unittest.TestCase):
    which = "kettle-video"

    def setUp(self):
        self.project = tempfile.mkdtemp(prefix="enamelware-guard-")
        self.addCleanup(shutil.rmtree, self.project, True)
        os.makedirs(os.path.join(self.project, ".claude"))
        shutil.copy(SETTINGS[self.which], os.path.join(self.project, ".claude", "enamelware.json"))
        with open(SETTINGS[self.which]) as f:
            self.settings = json.load(f)
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main", self.project],
                       env=dict(os.environ, **GIT_ENV), check=True)

    def call(self, role, tool, tool_input, agent_type=None):
        agent = agent_type if agent_type is not None else f"enamelware:{role}"
        return guard({"tool_name": tool, "tool_input": tool_input, "cwd": self.project,
                      "agent_type": agent}, self.project)

    def bash(self, role, command):
        return self.call(role, "Bash", {"command": command}).returncode

    def write(self, role, path):
        return self.call(role, "Write", {"file_path": path, "content": "x"}).returncode


READ_ONLY_ALLOWED = [
    "git status", "git status --porcelain", "git status --short --branch", "git diff", "git diff main",
    "git diff main --stat", "git diff main -- tests/test_parser.py", "git diff --cached --name-only",
    "git diff -U10 main", "git log", "git log main..HEAD", "git log --oneline -5", "git log -n 3 --format=%h",
    'git log --format="%h %s" main..HEAD', "git log -1 --format=%h issue-5", "git show HEAD",
    "git show main:CLAUDE.md", "gh issue view 30", "gh issue view 30 --comments",
    "gh issue view 30 --json body,comments", "gh issue view 30 --json title,body,comments,labels",
    "enamelware-peek log --oneline -5", "enamelware-peek show v0.15.0:VERSION",
    "enamelware-peek tag --sort=-version:refname", "enamelware-peek tag --list",
]

REFUSED_FOR_ALL = [
    "git diff --output=/tmp/x", "git log --output=/tmp/x", "git diff --out=/tmp/x", "git diff --output /tmp/x",
    "git diff -po", "git diff --ext-diff", "git diff --textconv", "git diff --no-index /etc/passwd README.md",
    "git -c diff.external=sh diff", "git -C /tmp status", "git -C ../enamel log", "git commit -m x", "git push",
    "git checkout main", "git restore CLAUDE.md", "git status; rm -rf tests", "git status && git push",
    "git log | head", "git diff > out.txt", "git diff $(echo --output=x)", "git diff `echo --output=x`",
    "git diff $OPT", "git diff {--output=x,main}", "git diff \\--output=x", "git diff -*",
    'git log --format="%h" "unclosed', "gh issue view 30 --web", "gh issue view 30 --json body --jq .body",
    "gh issue view 30 --json body,assignees", "gh issue view abc", "gh issue comment 30 --body x",
    "gh issue edit 30 --add-label blocked", "gh api repos/x/y/issues/30", "enamelware-peek log --output=x",
    "enamelware-peek push", "enamelware-board status 3 Done", "scripts/peek.sh log", "find . -name x",
    "cat CLAUDE.md", "python3 -c 'print(1)'", "",
]

QUOTED = [
    "git log --grep='a.*b|c?[d]{2}'", "git log --grep='one; two && three > four'", 'git log --grep="(a|b)$"',
    "git log --grep='$HOME `x` $(y)'", 'git log --grep="say \\"hi; you\\""', "git log --grep=it\"'\"s", "git diff -- 'tests/*.py'",
    "git show 'HEAD~1:a b.md'", "git show HEAD~1",
]
NOT_REALLY_QUOTED = [
    'git log --grep="$HOME"', 'git log --grep="$(date)"', 'git log --grep="`date`"', 'git log --grep="$1"',
    'git log --grep="$[1+1]"', "git log --grep='a'*", "git log --grep='a'; date", "git log --grep='a' | cat",
    "git log --grep='a'\\''; date'", "git log --grep=$'a'", "git diff -- ~/x", 'git log --grep="a" > "b"',
    "git log '--output=x'",
]

SEARCHES = [
    "ls", "ls docs", "ls -la docs tests", "ls -R", "ls --color=never", "ls -- docs", "grep -rn tile",
    "grep -rn tile .", "grep -rnE 'a.*b|c; d$' docs tests", 'grep -rn "a (b) > c" .', "grep -rn -A 3 -B2 tile docs",
    "grep -rnA3 tile docs", "grep -rn --include='*.py' --exclude-dir=.git tile .", "grep -rn -e one -e two docs",
    "grep -rln '/etc/passwd' .", "grep -rn -- '--output' docs", "grep -5 tile README.md",
    "git grep tile", "git grep -n 'a|b' -- docs", "git grep -n -e tile main:docs", "git grep -li --untracked tile '*.py'",
    "git ls-files", "git ls-files 'tests/*.py'", "git ls-files -o --exclude-standard", "git ls-files -- docs",
    "git log -G 'tile.*focus' --oneline", "git log -Gtile", "git log -S 'a; b' -- docs", "git log -G tile -i --stat",
]
SEARCHES_REFUSED = [
    "ls ..", "ls /etc", "ls ~", "ls ~/.ssh", "ls docs; ls tests", "ls *.md", "ls docs | head",
    "grep -rn tile ..", "grep -rn tile /etc", "grep -rn tile ~/.ssh", "grep -rn x docs/../..",
    "grep -rn -e x /etc/passwd", "grep -rf /etc/passwd .", "grep -f patterns .", "grep --file=x .", "grep -R tile .",
    "grep --filter='*:cat' x .", "grep --pager=less x .", "grep -rn a* .", "grep -rn a .; ls", "grep -rn a . > out.txt",
    "grep -rn $X .", 'grep -rn "$X" .', "grep -rn x $(ls)", "grep", "grep -n", "grep -A x y docs", "egrep x docs",
    "git grep -O tile", "git grep -Oless tile", "git grep --open-files-in-pager=less tile", "git grep --no-index x /etc",
    "git grep --ext-grep x", "git grep -f x", "git grep tile | head", "git ls-files -X /etc/passwd",
    "git ls-files --exclude-from=/etc/passwd", "git ls-files /etc", "git -C .. grep tile", "git -C .. ls-files",
    "git log -G", "git log -G --output=x", "git status -Gx", "rg tile", "find . -delete",
]

ISSUE_LISTS_ALLOWED = [
    "gh issue list", "gh issue list --state open", "gh issue list --state all --label refactor --limit 200",
    "gh issue list --state open --json number,title,labels,body --limit 100",
]
ISSUE_LISTS_REFUSED = [
    "gh issue list --web", "gh issue list --json number,assignees", "gh issue list --json number --jq .[]",
    "gh issue list --state merged", "gh issue list --label", "gh issue list --limit lots",
    "gh issue list --repo someone/else", "gh issue list --search x",
]

TEST_RUNNERS = [
    "scripts/test.sh", "scripts/test.sh quick", "scripts/test.sh quick home_shell_check held_key_check",
    "scripts/test.sh home_shell_check", "scripts/test.sh --again", "scripts/test.sh full",
    "scripts/test.sh full --again", "scripts/test.sh unit tests.test_parser", "scripts/test.sh check held_key_check",
    "scripts/test.sh checks", "scripts/test.sh guide", "scripts/test.sh all",
    "python3 -m unittest discover -s tests -t .", "python3 -m unittest tests.test_parser",
    "python3 tests/held_key_check.py", "python3 -m unittest discover -s tests -p 'test_*.py'",
]


class GuardCases:
    def test_read_only_commands_are_allowed_for_every_agent(self):
        for role in ALL_ROLES:
            for command in READ_ONLY_ALLOWED:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 0)

    def test_everything_else_is_refused_for_every_agent(self):
        for role in ALL_ROLES:
            for command in REFUSED_FOR_ALL:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 2)

    def test_a_quoted_pattern_is_one_argument(self):
        for role in ALL_ROLES:
            for command in QUOTED:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 0)
            for command in NOT_REALLY_QUOTED:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 2)

    def test_every_agent_searches_the_repo_and_only_the_repo(self):
        os.makedirs(os.path.join(self.project, "docs"))
        os.symlink("/etc", os.path.join(self.project, "docs", "out"))
        for role in ALL_ROLES:
            for command in SEARCHES:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 0)
            for command in SEARCHES_REFUSED + ["ls docs/out", "grep x docs/out/passwd"]:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 2)

    def test_only_test_writer_and_scout_list_issues(self):
        for command in ISSUE_LISTS_ALLOWED:
            for role in ALL_ROLES:
                with self.subTest(role=role, command=command):
                    expected = 0 if role in ("test-writer", "refactor-scout") else 2
                    self.assertEqual(self.bash(role, command), expected)
        for command in ISSUE_LISTS_REFUSED:
            self.assertEqual(self.bash("test-writer", command), 2, command)

    def test_the_scout_never_runs_tests(self):
        for command in TEST_RUNNERS:
            for role in ALL_ROLES:
                with self.subTest(role=role, command=command):
                    self.assertEqual(self.bash(role, command), 2 if role == "refactor-scout" else 0)
        for command in ("scripts/test.sh; rm x", "scripts/test.sh $X", "scripts/test.sh full > log"):
            self.assertEqual(self.bash("test-checker", command), 2, command)

    def test_write_areas_come_from_the_settings(self):
        for role in ("reviewer", "test-checker", "test-writer"):
            areas = self.settings["agents"][role]["writes"]
            for area in areas:
                inside = os.path.join(area, "new_file.py") if "." not in area else area
                with self.subTest(role=role, area=area):
                    self.assertEqual(self.write(role, os.path.join(self.project, inside)), 0)
            for outside in ("CLAUDE.md", ".claude/settings.json", ".claude/enamelware.json", "vendor/x.css",
                            "../elsewhere.txt", "/etc/passwd", "tests/../CLAUDE.md"):
                if outside.split("/")[0] in areas:
                    continue
                with self.subTest(role=role, outside=outside):
                    self.assertEqual(self.write(role, outside), 2)

    def test_a_link_inside_an_area_pointing_out_is_refused(self):
        os.makedirs(os.path.join(self.project, "tests"))
        os.symlink("/etc", os.path.join(self.project, "tests", "out"))
        self.assertEqual(self.write("test-checker", "tests/out/passwd"), 2)

    def test_the_scout_writes_nothing(self):
        for path in ("tests/x.py", "README.md", "notes.md"):
            self.assertEqual(self.write("refactor-scout", path), 2)

    def test_reviewer_commits_tidy_ups_only_on_an_issue_branch(self):
        env = dict(os.environ, **GIT_ENV)
        git = lambda *a: subprocess.run(["git", *a], cwd=self.project, env=env, check=True, capture_output=True)
        git("commit", "--quiet", "--allow-empty", "-m", "start")
        self.assertEqual(self.bash("reviewer", 'git commit -m "WIP issue-4: reviewer tidy-ups"'), 2, "on main")
        git("switch", "--quiet", "-c", "issue-4")
        self.assertEqual(self.bash("reviewer", 'git commit -m "WIP issue-4: reviewer tidy-ups"'), 0)
        self.assertEqual(self.bash("reviewer", "git add tests/test_x.py"), 0)
        self.assertEqual(self.bash("reviewer", "git add CLAUDE.md"), 2)
        self.assertEqual(self.bash("reviewer", "git add -A"), 2)
        self.assertEqual(self.bash("reviewer", 'git commit -m "Refs #4: done"'), 2)
        self.assertEqual(self.bash("reviewer", 'git commit --amend -m "WIP issue-4: x"'), 2)
        for role in ("test-checker", "test-writer", "refactor-scout"):
            self.assertEqual(self.bash(role, 'git commit -m "WIP issue-4: x"'), 2, role)


ELSEWHERE = ["git -C /tmp status", "git -C ../enamel log", "git -c x=y -C .. log", "git --git-dir=../x/.git log",
             "git --work-tree .. status", "timeout 60 git -C .. log", "GIT_PAGER=cat git -C .. log"]
CHAINED = ["git status && git log", "git status; git log", "git log | head", "git status || git log", "git status & git log",
           "git status\ngit log", "(git status)", "(cd docs && ls)", "git log $(git rev-parse HEAD)", "git log `date`",
           'git commit -m "$(cat message)"', "bash -c 'git status; git log'", "sh -c ls", "eval ls",
           "for x in 1 2; do ls; done", "git log > out.txt", "scripts/test.sh 2>&1", "cat <<EOF\nx\nEOF",
           "timeout 60 bash -lc ls"]
ENVIRONMENT = ["env", "printenv", "printenv PENPOT_ACCESS_TOKEN", "set", "export", "export -p", "declare -x",
               "env FOO=1 python3 x.py", "echo $PENPOT_ACCESS_TOKEN", 'printf "%s" "$TOKEN"', "cat /proc/self/environ",
               "python3 -c 'import os; print(os.environ)'", "node -e 'console.log(process.env)'", "command env"]


class EveryAgent(Project):
    """What every agent /enamelware:next starts is refused, with the allowed way named."""

    def refusal(self, role, command):
        r = self.call(role, "Bash", {"command": command})
        self.assertEqual((r.returncode, r.stdout), (2, ""), f"{role}: {command}")
        return r.stderr

    def test_git_c_is_refused_and_the_allowed_way_named(self):
        for role in EVERY_AGENT:
            for command in ELSEWHERE:
                with self.subTest(role=role, command=command):
                    said = self.refusal(role, command)
                    self.assertIn("Run git plainly", said)
                    self.assertIn("enamelware-peek", said)

    def test_chained_commands_are_refused_and_the_allowed_way_named(self):
        for role in EVERY_AGENT:
            for command in CHAINED:
                with self.subTest(role=role, command=command):
                    self.assertRegex(self.refusal(role, command),
                                     "its own Bash call|Write tool|one plain command per Bash call")

    def test_an_inline_script_is_pointed_to_edit_and_write(self):
        for role in EVERY_AGENT:
            for command in ("python3 - <<'EOF'\nprint(1)\nEOF", "cat > x.py <<EOF\nit's\nEOF", "bash -c 'ls; ls'",
                            "python3 -c 'print(1)' > x", "python3 -c 'print(1)' | head"):
                with self.subTest(role=role, command=command):
                    self.assertRegex(self.refusal(role, command), "Edit tool .* Write tool")
        for role in ALL_ROLES:
            self.assertRegex(self.refusal(role, "python3 -c 'print(1)'"), "Edit tool .* Write tool")
        for role in BUILDERS:
            self.assertEqual(self.bash(role, "python3 -c 'print(1)'"), 0, "a plain one still goes to the rules")

    def test_nothing_prints_the_environment(self):
        for role in EVERY_AGENT:
            for command in ENVIRONMENT:
                with self.subTest(role=role, command=command):
                    self.assertIn("not set", self.refusal(role, command))

    def test_the_refusal_lists_what_the_role_may_do_from_its_real_permissions(self):
        said = {role: self.refusal(role, "git status && ls") for role in EVERY_AGENT}
        for role in EVERY_AGENT:
            self.assertIn(f"The {role} may run", said[role])
            areas = self.settings["agents"].get(role, {}).get("writes", [])
            for area in areas:
                self.assertIn("this repo" if area == "." else area, said[role])
        for role in ALL_ROLES:
            self.assertIn("git grep", said[role])
            self.assertEqual("gh issue list" in said[role], role in ("test-writer", "refactor-scout"), role)
            self.assertEqual("scripts/test.sh" in said[role], role != "refactor-scout", role)
            self.assertEqual("git commit" in said[role], role == "reviewer", role)
        self.assertIn("writes no files", said["refactor-scout"])
        self.assertIn("this repo", said["fixer"])


class Builders(Project):
    ALLOWED = ["git status", "git switch -c issue-5", "git push -u origin issue-5", "scripts/test.sh quick a_check",
               'git commit -m "WIP issue-5: one; two & three | four"', "python3 tools/build.py --out x",
               'git commit -m "WIP issue-5: plan" --allow-empty', "git commit -F /tmp/message.txt", "ls docs",
               "grep -C 3 git README.md", "enamelware-board progress 5", "enamelware-peek log --oneline -3",
               'gh issue comment 5 --body-file notes.md', "PYTHONPATH=. python3 tools/x.py", "rm old.txt", "cat a#b.md",
               "ls  # what is here; and there", 'git commit -m "WIP issue-5: code\n\nCo-Authored-By: Example"',
               "curl https://example.invalid"]

    def test_plain_commands_go_on_to_the_permission_rules(self):
        for role in BUILDERS:
            for command in self.ALLOWED:
                with self.subTest(role=role, command=command):
                    r = self.call(role, "Bash", {"command": command})
                    self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)

    def test_old_scripts_cd_and_colon_pushes_are_refused_with_the_way_to_go(self):
        for role in BUILDERS:
            for command, said in (("scripts/board.sh list", "enamelware-board"), ("./scripts/peek.sh log", "enamelware-peek"),
                                  ("bash scripts/restack.sh 2 1", "enamelware-restack"), ("cd docs", "already runs"),
                                  ("git push origin issue-5:main", "git push origin issue-N")):
                r = self.call(role, "Bash", {"command": command})
                self.assertEqual((r.returncode, r.stdout), (2, ""), command)
                self.assertIn(said, r.stderr)

    def test_the_builder_and_fixer_write_the_repo_but_not_what_is_kept_from_them(self):
        for role in ("builder", "fixer"):
            for path in ("backend/x.py", "CLAUDE.md", "docs/x.md", os.path.join(self.project, "ui", "x.js")):
                self.assertEqual(self.write(role, path), 0, path)
            for path in (".claude/settings.json", ".claude/enamelware.json", ".git/config", "vendor/x.css", "ENAMEL_PIN",
                         "../elsewhere.txt", "/etc/passwd", os.path.expanduser("~/.bashrc"), ""):
                self.assertEqual(self.write(role, path), 2, path)

    def on_issue(self, body, branch="issue-5", code=0):
        """Puts the project on a branch, with a stand-in gh that only knows issue 5."""
        subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/" + branch], cwd=self.project, check=True)
        folder = tempfile.mkdtemp(prefix="enamelware-gh-")
        self.addCleanup(shutil.rmtree, folder, True)
        gh = os.path.join(folder, "gh")
        with open(gh, "w") as f:
            f.write("#!%s\nimport sys\nif sys.argv[1:] != ['issue', 'view', '5', '--json', 'title,body']: sys.exit(1)\n"
                    "print(%r)\nsys.exit(%d)\n" % (sys.executable, json.dumps({"title": "x", "body": body}), code))
        os.chmod(gh, 0o755)
        patched = unittest.mock.patch.dict(os.environ, PATH=folder + os.pathsep + os.environ["PATH"])
        patched.start()
        self.addCleanup(patched.stop)

    def test_the_issue_opens_what_it_names_and_nothing_else(self):
        self.on_issue("Replace `vendor/enamel/` with the new tag and write it in ENAMEL_PIN. See .claude/enamelware.json.")
        for role in ("builder", "fixer"):
            for path in ("vendor/enamel/tokens.css", "vendor/enamel/a/b.css", "ENAMEL_PIN"):
                self.assertEqual(self.write(role, path), 0, path)
            for path in ("vendor/other/x.css", "vendor/x.css", "vendor/enamel/../other.css", ".claude/enamelware.json",
                         ".claude/settings.json", ".git/config", "../vendor/enamel/x.css"):
                self.assertEqual(self.write(role, path), 2, path)
        for role in ("finisher", "test-checker"):
            self.assertEqual(self.write(role, "vendor/enamel/README.md"), 2, role)

    def test_an_issue_that_names_one_file_opens_only_that_file(self):
        self.on_issue("Fix vendor/enamel/tokens.css, whatever the vendor says.")
        self.assertEqual(self.write("builder", "vendor/enamel/tokens.css"), 0)
        for path in ("vendor/enamel/other.css", "vendor/x.css", "ENAMEL_PIN"):
            self.assertEqual(self.write("builder", path), 2, path)

    def test_no_readable_issue_opens_nothing(self):
        self.on_issue("Change vendor/ please.", code=1)
        self.assertEqual(self.write("builder", "vendor/x.css"), 2)
        self.on_issue("Change vendor/ please.", branch="main")
        self.assertEqual(self.write("builder", "vendor/x.css"), 2)

    def test_the_finisher_writes_text_only_and_stages_nothing_else(self):
        for path in ("docs/x.md", "README.md"):
            self.assertEqual(self.write("finisher", path), 0, path)
            self.assertEqual(self.bash("finisher", f"git add {path}"), 0, path)
        for path in ("backend/x.py", "docs/site.js", "docs/page.html", "CLAUDE.md", "ui/x.md"):
            self.assertEqual(self.write("finisher", path), 2, path)
            self.assertEqual(self.bash("finisher", f"git add {path}"), 2, path)
        for command in ("git add -A", "git add .", "git commit -am x", "git commit --amend", "git commit --all -m x"):
            self.assertEqual(self.bash("finisher", command), 2, command)

    def test_the_scratchpad_is_for_the_builders_only(self):
        path = os.path.join(tempfile.gettempdir(), "claude-1000", "a-project", "a-session", "scratchpad", "note.md")
        for role in BUILDERS:
            self.assertEqual(self.write(role, path), 0, role)
        for role in ALL_ROLES:
            self.assertEqual(self.write(role, path), 2, role)
        self.assertEqual(self.write("builder", os.path.join(tempfile.gettempdir(), "note.md")), 2)
        self.assertEqual(self.write("builder", path + "/../../note.md"), 2)

    def test_without_settings(self):
        os.remove(os.path.join(self.project, ".claude", "enamelware.json"))
        self.assertEqual(self.write("fixer", "x.py"), 0)
        self.assertEqual(self.write("finisher", "README.md"), 0)
        self.assertEqual(self.write("finisher", "x.py"), 2)


class KettleVideoGuard(GuardCases, Project):
    which = "kettle-video"


class EnamelGuard(GuardCases, Project):
    which = "enamel"


class WhoIsCalling(Project):
    def test_the_role_comes_from_the_agent_type(self):
        self.assertEqual(self.call("x", "Bash", {"command": "cat x"}, agent_type="enamelware:reviewer").returncode, 2)

    def test_the_main_session_and_other_agents_are_not_limited(self):
        for agent in ("", "general-purpose", "Explore", "other-plugin:reviewer", "reviewer", "test-checker"):
            with self.subTest(agent=agent):
                r = self.call("x", "Bash", {"command": "cat x"}, agent_type=agent)
                self.assertEqual((r.returncode, r.stdout), (0, ""))
                r = self.call("x", "Write", {"file_path": "CLAUDE.md"}, agent_type=agent)
                self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_no_settings_means_only_test_checker_writes_and_only_in_tests(self):
        os.remove(os.path.join(self.project, ".claude", "enamelware.json"))
        self.assertEqual(self.write("test-checker", "tests/x.py"), 0)
        self.assertEqual(self.write("reviewer", "tests/x.py"), 2)
        self.assertEqual(self.write("test-writer", "README.md"), 2)

    def test_unknown_named_role_and_broken_input(self):
        self.assertEqual(guard({"tool_name": "Bash"}, self.project, role="owner").returncode, 2)
        self.assertEqual(guard("not json", self.project, role="reviewer").returncode, 2)
        for call in ("not json", "[]", '{"tool_name": "Read", "tool_input": {"file_path": "a:b"}}'):
            r = guard(call, self.project)
            self.assertEqual((r.returncode, r.stdout), (0, ""), call)


class PushCheck(Project):
    ASKS = [
        "git push origin issue-5:main", "git push origin main:issue-5", "git push origin :issue-5",
        "git push -u origin issue-5:main", "git push --force-with-lease origin issue-5:main",
        "git push origin refs/heads/issue-5:refs/heads/main", "git push git@github.com:someone/elsewhere.git main",
        'git push origin "issue-5:main"', "git -c push.default=current push origin issue-5:main",
        "/usr/bin/git push origin issue-5:main", "git status && git push origin issue-5:main",
        "git commit -q -m done; git push origin issue-5:main", "git status\ngit push origin issue-5:main",
        "git push origin issue-5:main 'unclosed", "echo a#b; git push origin issue-5:main",
        "git push origin issue-5:main # a note",
    ]
    THROUGH = [
        "git push", "git push -q", "git push -u origin issue-26", "git push origin main", "git push origin issue-26",
        "git push origin v0.15.0", 'git commit -q -m "WIP issue-26: code"', "git show HEAD:CLAUDE.md",
        "git log --format=%h:%s", 'git commit -m "fix: one" && git push', "gh issue comment 26 --body-file notes.md",
    ]

    def decision(self, command, agent=""):
        r = self.call("x", "Bash", {"command": command}, agent_type=agent)
        if r.returncode:
            return "refused"
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else "through"

    def test_a_colon_push_is_asked_about_in_every_session(self):
        for agent in ("", "general-purpose"):
            for command in self.ASKS:
                with self.subTest(agent=agent, command=command):
                    self.assertEqual(self.decision(command, agent), "ask")

    def test_normal_pushes_and_other_commands_go_through(self):
        for command in self.THROUGH + READ_ONLY_ALLOWED:
            with self.subTest(command=command):
                self.assertEqual(self.decision(command), "through")


class PluginHook(unittest.TestCase):
    def test_hooks_json_runs_the_guard_before_bash_and_file_writes(self):
        with open(os.path.join(ROOT, "hooks", "hooks.json")) as f:
            hooks = json.load(f)["hooks"]["PreToolUse"]
        self.assertEqual(len(hooks), 1)
        self.assertEqual(set(hooks[0]["matcher"].split("|")), {"Bash", "Write", "Edit", "MultiEdit", "NotebookEdit"})
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/agent_guard.py", hooks[0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
