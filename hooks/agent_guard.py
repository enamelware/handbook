#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""Keep the workflow's helper agents inside their lanes, and ask first before
a push that names its target.

Claude Code runs this before every Bash, Write and Edit call, in the main
session and in every agent (the plugin's hooks/hooks.json). It reads the tool
call as JSON on stdin. A plugin's agents can't carry hooks of their own, so
the call's "agent_type" says whose call it is.

Every call (any session, any agent):
  A `git push` with a colon in its target, such as `git push origin
  issue-5:main` or `:issue-5`, which can update or delete another branch,
  is asked about first. A permission rule can't express this without a
  warning. Nothing else is decided here: it goes on to the permission rules.

The four helper agents (agent_type "enamelware:<role>"), which are refused
anything else (exit 2, the message on stderr goes back to the agent):
  reviewer        Bash: read-only git, gh issue view, the tests, and
                  committing its own tidy-ups on an issue branch
                  (git add <files>, git commit -m "WIP issue-N: ...").
                  Write/Edit: its write areas.
  test-checker    Bash: read-only git, gh issue view and the tests.
                  Write/Edit: its write areas (tests/ unless the settings
                  say otherwise).
  test-writer     Bash: the same as test-checker, plus gh issue list.
                  Write/Edit: its write areas.
  refactor-scout  Bash: read-only git, gh issue view and gh issue list.
                  No file writes: /tidy files its proposals as issues.

Write areas come from the repo's .claude/enamelware.json, "agents".<role>.
"writes": folders or files, relative to the repo. Read-only git is an
allow-list: `git status|diff|log|show` with only the options in
SAFE_GIT_FLAGS. Anything else, such as `--output=<file>` (writes a file) or
`--ext-diff` (runs another program), is refused. Every agent may read the
other repo the same way through enamelware-peek (also `tag`, `rev-parse` and
`ls-files` there); `git -C` is never allowed.

What this can't enforce: a tool the agent's own definition doesn't list is
already out of reach, and Read, Grep and Glob are never limited (they change
nothing). The guard also can't see inside the test scripts it lets run.

Usage: agent_guard.py [reviewer|test-checker|test-writer|refactor-scout|session]
(the role is normally read from the call; naming one is for tests.)
"""

import json
import os
import re
import shlex
import subprocess
import sys

PLUGIN = "enamelware"
ROLES = ("reviewer", "test-checker", "test-writer", "refactor-scout")

GIT_SUBCOMMANDS = {"status", "diff", "log", "show"}

# What enamelware-peek may run in the other repo, with the same options, plus
# listing tags.
PEEK_SUBCOMMANDS = GIT_SUBCOMMANDS | {"tag", "rev-parse", "ls-files"}
PEEK_FLAGS = {"--list", "-l"}

# Options that only change what git prints. Exact spellings only: git also
# accepts abbreviations (`--out` for `--output`), so nothing is matched by
# prefix.
SAFE_GIT_FLAGS = {
    "-p", "-u", "-n", "--patch", "-s", "--no-patch", "-w", "-b", "-z", "-M",
    "--stat", "--shortstat", "--numstat", "--summary", "--name-only",
    "--name-status", "--cached", "--staged", "--no-ext-diff", "--no-color",
    "--ignore-all-space", "--ignore-space-change", "--word-diff",
    "--find-renames", "--oneline", "--graph", "--decorate", "--all",
    "--reverse", "--follow", "--first-parent", "--merges", "--no-merges",
    "--abbrev-commit", "--short", "--branch", "--porcelain", "--long",
    "--ignored", "--full-diff", "--source",
}

# Options that take a value after "=" (for example --format=%h).
SAFE_GIT_VALUE_OPTIONS = {
    "--format", "--pretty", "--unified", "--max-count", "--since",
    "--until", "--after", "--before", "--author", "--grep",
    "--diff-filter", "--untracked-files", "--stat", "--color", "--date",
    "--decorate", "--word-diff", "--find-renames", "--abbrev", "--sort",
}

# Short options with a number glued on: -3, -n5, -U10.
SAFE_GIT_NUMBERED = re.compile(r"-(\d+|n\d+|U\d+)")

# Fields agents may ask `gh issue view N --json` for.
SAFE_ISSUE_FIELDS = {"title", "body", "comments", "labels", "state"}

# What `gh issue list` may filter on and print (test-writer and
# refactor-scout check open issues for overlap and duplicates).
SAFE_LIST_FIELDS = {"number", "title", "body", "labels", "state"}
SAFE_LIST_STATES = {"open", "closed", "all"}
LABEL_NAME = re.compile(r"[A-Za-z0-9:_.-]+")

# Each repo's scripts/test.sh checks its own arguments; this is the shared
# interface (quick with check names, full, --again) and the extra modes each
# repo has today (unit, check, checks, guide, privacy).
RUN_TESTS = [
    r"scripts/test\.sh( (quick|full|all|unit|check|checks|guide|privacy))?( [\w.-]+| --again)*",
    r"python3 -m unittest( .*)?",
    r"python3 -m tests\.\w+( .*)?",
    r"python3 tests/\w+\.py( .*)?",
]

RUNS_TESTS = {"reviewer", "test-checker", "test-writer"}
LISTS_ISSUES = {"test-writer", "refactor-scout"}
WRITES = {"reviewer", "test-checker", "test-writer"}
DEFAULT_WRITES = {"test-checker": ["tests"]}

# Who may commit, and only work-in-progress commits on an issue branch.
COMMITS = {"reviewer"}
WIP_MESSAGE = re.compile(r"WIP issue-\d+: [^\n]+")

# Anything that could chain a second command or redirect output.
SHELL_TRICKS = re.compile(r"[;&|<>`\n]|\$\(")

# Anything the shell could expand into a different word, smuggling in an
# option the checks below never saw: variables, braces, wildcards, escapes.
SHELL_EXPANSION = re.compile(r"[$\\{}*?\[\]]")

# Global git options that take the next word as their value.
GIT_VALUE_FLAGS = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path"}


def refuse(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def write_areas(role, project):
    try:
        with open(os.path.join(project, ".claude", "enamelware.json"), encoding="utf-8") as f:
            settings = json.load(f)
        areas = settings["agents"][role]["writes"]
    except (OSError, ValueError, KeyError, TypeError):
        areas = DEFAULT_WRITES.get(role, [])
    return [a for a in areas if isinstance(a, str) and a and not os.path.isabs(a)]


def git_option_ok(word):
    if word in SAFE_GIT_FLAGS or SAFE_GIT_NUMBERED.fullmatch(word):
        return True
    name, equals, _ = word.partition("=")
    return bool(equals) and name in SAFE_GIT_VALUE_OPTIONS


def read_only_git_ok(words, subcommands=GIT_SUBCOMMANDS, extra_flags=()):
    if len(words) < 2 or words[0] != "git" or words[1] not in subcommands:
        return False
    for word in words[2:]:
        if word == "--":
            return True  # everything after "--" is a file path, not an option
        if word.startswith("-") and word not in extra_flags and not git_option_ok(word):
            return False
    return True


def peek_ok(words):
    if not words or words[0] != "enamelware-peek":
        return False
    return read_only_git_ok(["git", *words[1:]], PEEK_SUBCOMMANDS, PEEK_FLAGS)


def issue_view_ok(words):
    if words[:3] != ["gh", "issue", "view"] or len(words) < 4 or not words[3].isdigit():
        return False
    rest = words[4:]
    if rest in ([], ["--comments"]):
        return True
    if len(rest) == 2 and rest[0] == "--json":
        return all(f in SAFE_ISSUE_FIELDS for f in rest[1].split(","))
    return False


def issue_list_ok(words):
    if words[:3] != ["gh", "issue", "list"]:
        return False
    rest = words[3:]
    if len(rest) % 2:
        return False  # every option takes exactly one value
    for option, value in zip(rest[::2], rest[1::2]):
        if option == "--json":
            if not all(f in SAFE_LIST_FIELDS for f in value.split(",")):
                return False
        elif option == "--state":
            if value not in SAFE_LIST_STATES:
                return False
        elif option == "--label":
            if not LABEL_NAME.fullmatch(value):
                return False
        elif option == "--limit":
            if not value.isdigit():
                return False
        else:
            return False
    return True


def current_branch(project):
    try:
        out = subprocess.run(["git", "branch", "--show-current"], cwd=project,
                             capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip()


def commit_ok(role, words, project):
    """git add <files in the write areas>, or git commit -m "WIP issue-N: ...",
    only on an issue-N branch."""
    if role not in COMMITS or words[:1] != ["git"] or len(words) < 3:
        return False
    if not re.fullmatch(r"issue-\d+", current_branch(project)):
        return False
    if words[1] == "add":
        paths = words[2:]
        if any(p.startswith("-") for p in paths):
            return False
        for path in paths:
            check_write(role, path, project)  # refuses anything outside the areas
        return True
    if words[1] == "commit":
        return len(words) == 4 and words[2] == "-m" and bool(WIP_MESSAGE.fullmatch(words[3]))
    return False


def check_bash(role, command, project):
    command = command.strip()
    if SHELL_TRICKS.search(command):
        refuse(f"{role}: one plain command at a time, no ; && | > or $(...).")
    if SHELL_EXPANSION.search(command):
        refuse(f"{role}: no $ variables, braces, wildcards or backslashes.")
    if role in RUNS_TESTS and any(re.fullmatch(p, command) for p in RUN_TESTS):
        return
    try:
        words = shlex.split(command)
    except ValueError:
        refuse(f"{role}: could not read this command: {command}")
    if read_only_git_ok(words) or peek_ok(words) or issue_view_ok(words):
        return
    if role in LISTS_ISSUES and issue_list_ok(words):
        return
    if commit_ok(role, words, project):
        return
    refuse(
        f"{role}: command not allowed: {command}\n"
        "Allowed: git status|diff|log|show with plain display options (from "
        "this repo's folder, never git -C), enamelware-peek for the other repo, "
        "and gh issue view N [--comments | --json body,comments,labels]."
    )


def check_write(role, path, project):
    areas = write_areas(role, project) if role in WRITES else []
    if not areas:
        refuse(f"{role}: read-only here, no file changes.")
    target = os.path.realpath(os.path.join(project, path)) if path else ""
    for area in areas:
        allowed = os.path.realpath(os.path.join(project, area))
        if target and os.path.commonpath([allowed, target]) == allowed:
            return
    where = ", ".join(a if "." in os.path.basename(a) else a + "/" for a in areas)
    refuse(f"{role}: may only write in {where}, not {path}")


def colon_push(command):
    """True when the command runs a `git push` with a colon in any word
    after `push`: a refspec naming its target (`a:b`, `:b`) or a remote
    URL with one. Every `git` in the line is looked at, so chained
    commands are covered; a line that can't be read but mentions both
    `push` and a colon counts too, so nothing slips through by quoting."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""  # a "#" inside a word must not hide the rest of the line
        words = list(lexer)
    except ValueError:
        return "push" in command and ":" in command
    for start, word in enumerate(words):
        if os.path.basename(word) != "git":
            continue
        rest = iter(words[start + 1:])
        for word in rest:
            if word in GIT_VALUE_FLAGS:
                next(rest, None)
            elif not word.startswith("-"):
                break
        else:
            continue
        if word != "push":
            continue
        for arg in rest:
            if set(arg) <= set(";&|()<>"):
                break  # the end of this command
            if ":" in arg:
                return True
    return False


def push_check(call):
    """Ask first for a push with a colon in its target; let all else through."""
    if call.get("tool_name") != "Bash":
        return
    command = (call.get("tool_input") or {}).get("command", "")
    if colon_push(command):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason":
                "This push names a target with a colon (such as issue-5:main or "
                ":branch), which can update or delete another branch.",
        }}))
        sys.exit(0)


def role_of(call, named):
    if named:
        return named
    # Only the plugin's own agents: a repo's own agents of the same name
    # (for example while v2 is being tried) keep their own guard.
    agent = str(call.get("agent_type") or "")
    name = agent[len(PLUGIN) + 1:] if agent.startswith(PLUGIN + ":") else ""
    return name if name in ROLES else "session"


def main():
    named = sys.argv[1] if len(sys.argv) > 1 else ""
    if named and named not in ROLES + ("session",):
        refuse(f"agent_guard: unknown role {named!r}")
    try:
        call = json.load(sys.stdin)
    except ValueError:
        call = None
    if not isinstance(call, dict):
        if named in ROLES:
            refuse(f"{named}: could not read the tool call")
        return
    role = role_of(call, named)
    if role == "session":
        push_check(call)
        return
    tool = call.get("tool_name", "")
    args = call.get("tool_input", {}) or {}
    project = os.environ.get("CLAUDE_PROJECT_DIR") or call.get("cwd") or "."
    if tool == "Bash":
        check_bash(role, args.get("command", ""), project)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        check_write(role, args.get("file_path") or args.get("notebook_path") or "", project)


if __name__ == "__main__":
    main()
