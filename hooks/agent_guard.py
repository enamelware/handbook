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

Every helper agent (agent_type "enamelware:<role>") is refused (exit 2, the
message on stderr goes back to the agent, names the allowed way and lists
what its role may do, so it corrects itself and nobody is asked):
  - `git -C` and its like (--git-dir, --work-tree);
  - more than one command in a call: `&&`, `;`, pipes, `&`, several lines,
    subshells, `$(...)`, `bash -c`, and redirections;
  - anything that prints the environment, where secrets are.

The four checking agents are also refused every command not listed here, and
searches, which all four may run inside the repo (ls, grep, git grep,
git ls-files and git log -G, with plain options):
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
                  No file writes: /enamelware:tidy files its proposals.

The three building agents may run any other plain command, which goes on to
the permission rules, except the old per-repo copies of the plugin's scripts,
`cd`, and a push with a colon:
  builder         Write/Edit: the repo, unless the settings say otherwise.
  fixer           The same as the builder.
  finisher        Write/Edit: text files (.md, .txt) in its write areas, and
                  it stages and commits nothing else.
  All three also write in the session's scratchpad folder, and never in .git
  or the repo's settings files.

Write areas come from the repo's .claude/enamelware.json, "agents".<role>.
"writes" (and "neverWrites"): folders or files, relative to the repo.
An approved issue can ask for a change outside them: on branch issue-N the
builder and the fixer may also write a file when issue N's own text names it,
or a folder it is in (read with gh, only when a write would be refused).
Whether the issue asks for the change or only mentions the place is theirs to
judge. .git and the repo's settings files are never opened this way.
Read-only git is an allow-list: `git status|diff|log|show` with only the
options in SAFE_GIT_FLAGS. Anything else, such as `--output=<file>` (writes a
file) or `--ext-diff` (runs another program), is refused. Every agent may read
the other repo the same way through enamelware-peek (also `tag`, `rev-parse`
and `ls-files` there).

What this can't enforce: a tool the agent's own definition doesn't list is
already out of reach, and Read, Grep and Glob are never limited (they change
nothing). The guard also can't see inside the scripts it lets run, so the
write areas hold for Write and Edit, not for what a script changes.

Usage: agent_guard.py [<role>|session]
(the role is normally read from the call; naming one is for tests.)
"""

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

PLUGIN = "enamelware"
CHECKERS = ("reviewer", "test-checker", "test-writer", "refactor-scout")
BUILDERS = ("builder", "fixer", "finisher")
ROLES = CHECKERS + BUILDERS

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

# Options that only choose which changes git lists: -G and -S (the text that
# changed) take the next word when nothing is glued on.
SAFE_GIT_FLAGS |= {"-i", "--regexp-ignore-case", "--pickaxe-regex", "--pickaxe-all"}
GIT_TEXT_SEARCHES = ("-G", "-S")

# Searching the code. Allow-lists again, as grep (Claude Code's is ugrep) has
# options that run programs (--filter, --pager; git grep's -O) or read a file
# of patterns (-f). Short options may be glued together (-rnE).
SEARCH_FLAGS = re.compile(r"-[rnilLcowvEFGPhHsqaIx]+")
SEARCH_NUMBERS = re.compile(r"-[rnilLcowvEFGPhHsqaIx]*[ABCm](\d*)")
SEARCH_PATTERN = re.compile(r"-[rnilLcowvEFGPhHsqaIx]*e(.*)", re.S)
SEARCH_LONG = {
    "--recursive", "--line-number", "--ignore-case", "--files-with-matches", "--files-without-match",
    "--name-only", "--count", "--only-matching", "--word-regexp", "--line-regexp", "--invert-match",
    "--extended-regexp", "--fixed-strings", "--basic-regexp", "--perl-regexp", "--no-filename",
    "--with-filename", "--no-messages", "--text", "--cached", "--untracked", "--full-name",
}
SEARCH_LONG_VALUES = {"--include", "--exclude", "--exclude-dir", "--color", "--max-count", "--context",
                      "--after-context", "--before-context"}
LS_FLAGS = re.compile(r"-[A-Za-z1]+|--[a-z-]+(=[\w+-]+)?")
LS_FILES_FLAGS = {"-c", "-d", "-m", "-o", "-s", "-t", "-z", "--cached", "--deleted", "--modified", "--others",
                  "--stage", "--exclude-standard", "--full-name"}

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
WRITES = {"reviewer", "test-checker", "test-writer", *BUILDERS}
DEFAULT_WRITES = {"test-checker": ["tests"], "builder": ["."], "finisher": ["docs", "README.md"]}

# Never written by any helper, whatever the settings say: these decide what
# the helpers may do.
PROTECTED = [".git", ".claude/settings.json", ".claude/settings.local.json", ".claude/enamelware.json"]

# Who may also write what the approved issue names (see named_by_issue).
FOLLOWS_ISSUE = {"builder", "fixer"}

# After a PASS the finisher only changes wording and docs.
TEXT_ONLY = {"finisher"}
TEXT_FILES = (".md", ".txt")

# Who may commit, and only work-in-progress commits on an issue branch.
COMMITS = {"reviewer"}
WIP_MESSAGE = re.compile(r"WIP issue-\d+: [^\n]+")

# Anything the shell could expand into a different word, smuggling in an
# option the checks below never saw: variables, braces, wildcards, escapes,
# and (at the start of a word) the home folder. Only outside quotes: inside
# them a search pattern is one argument, except for variables in "...".
SHELL_EXPANSION = set("$\\{}*?[]")
VARIABLE = re.compile(r"\$[A-Za-z0-9_{(\[@*#?$!-]")

# Global git options that take the next word as their value.
GIT_VALUE_FLAGS = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path"}


# Commands that run another command given to them as words.
WRAPPERS = {"timeout", "time", "nice", "ionice", "nohup", "stdbuf", "command", "exec", "xargs",
            "setsid", "sudo", "find"}
SHELLS = {"bash", "sh", "zsh", "dash", "fish"}

# Commands that print the environment (or only set it up for a next command,
# which a single plain command never has).
ENVIRONMENT = {"env", "printenv", "set", "export", "declare", "typeset", "compgen"}
READS_ENVIRONMENT = re.compile(r"environ|getenv|process\.env|\bENV\b")

# The copies of the plugin's scripts a repo had before it switched over.
OLD_SCRIPTS = re.compile(r"(?:\./)?scripts/(board|branch-done|forget-note|peek|restack)\.sh")

ONE_COMMAND = {
    "inline": "no inline scripts (python3 -c, bash -c, a here-document). Use the Edit tool to change a file and the "
              "Write tool to make one; a command runs plainly, as its own Bash call. A long commit message goes in "
              "a file in the scratchpad: git commit -F <file>.",
    "chain": "one plain command per Bash call, no && ; | & or second line. Run each command as its own "
             "Bash call, one after the other; read a long output with Read or Grep instead of a pipe.",
    "subshell": "no subshells, $(...) or backticks. Run the inner command first, as its own Bash call, then "
                "use what it printed. A long commit message goes in a file in the scratchpad: git commit -F <file>.",
    "redirect": "no > or <. A command's output comes back to you anyway, errors included; write files with "
                "the Write tool.",
    "unreadable": "this command can't be read (an unclosed quote?).",
}


def refuse(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def settings_of(project):
    try:
        with open(os.path.join(project, ".claude", "enamelware.json"), encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, ValueError):
        return {}
    return settings if isinstance(settings, dict) else {}


def areas_of(role, project, key, default):
    agents = settings_of(project).get("agents")
    mine = agents.get(role) if isinstance(agents, dict) else None
    areas = mine.get(key) if isinstance(mine, dict) else None
    if not isinstance(areas, list):
        # the fixer works where the builder does, unless it has its own areas
        return areas_of("builder", project, key, default) if role == "fixer" else default
    return [a for a in areas if isinstance(a, str) and a and not os.path.isabs(a)]


def write_areas(role, project):
    if role not in WRITES:
        return []
    return areas_of(role, project, "writes", DEFAULT_WRITES.get("builder" if role == "fixer" else role, []))


def never_areas(role, project):
    return PROTECTED + areas_of(role, project, "neverWrites", [])


def area_names(areas):
    return ", ".join("this repo" if a == "." else a if "." in os.path.basename(a) else a.rstrip("/") + "/"
                     for a in areas)


def may(role, project):
    """What the role may do, from the same lists the checks use."""
    if role in BUILDERS:
        commands = ["any one plain command the repo's permission rules allow, from this repo's folder"]
        if role in TEXT_ONLY:
            commands.append("git add <files> only for the files it may write, and git commit without -a or --amend")
    else:
        commands = [f"git {'|'.join(sorted(GIT_SUBCOMMANDS))} with plain display options, from this repo's folder",
                    "searches inside this repo, the pattern in quotes: grep -rn '<pattern>' <folder>, git grep -n "
                    "'<pattern>', git ls-files '<pattern>', git log -G '<pattern>', ls <folder>",
                    f"gh issue view N [--comments | --json {','.join(sorted(SAFE_ISSUE_FIELDS))}]"]
        if role in LISTS_ISSUES:
            commands.append(f"gh issue list [--state, --label, --limit, --json {','.join(sorted(SAFE_LIST_FIELDS))}]")
        if role in RUNS_TESTS:
            commands.append("scripts/test.sh [names], python3 -m unittest ..., python3 tests/<file>.py")
        if role in COMMITS:
            commands.append('git add <files> and git commit -m "WIP issue-N: ...", on an issue-N branch')
    if settings_of(project).get("otherRepo"):
        commands.append(f"enamelware-peek {'|'.join(sorted(PEEK_SUBCOMMANDS))} for the other repo")
    lines = [f"The {role} may run, one plain command per Bash call:"] + [f"- {c}" for c in commands]
    areas = write_areas(role, project)
    if not areas:
        lines.append("It writes no files.")
    else:
        kind = f"only {' and '.join(TEXT_FILES)} files in " if role in TEXT_ONLY else ""
        line = f"It may write {'in ' if not kind else ''}{kind}{area_names(areas)}"
        if role in BUILDERS:
            line += ", and any file in the scratchpad folder"
        lines.append(line + f"; never in {area_names(never_areas(role, project))}.")
    return "\n".join(lines)


def refuse_for(role, project, why):
    refuse(f"{role}: {why}\n{may(role, project)}")


def shell_parts(command):
    """What the shell would do beyond running one plain command, outside
    quotes: a set of "chain", "subshell", "redirect", "expansion" (a variable),
    "inline" (a here-document), "rewrites" (anything in SHELL_EXPANSION) and
    "unreadable". Quoted text (a title with a ";" in it, a search pattern) counts as text, except for
    variables, $(...) and backticks, which work inside double quotes too."""
    found, quote, i, word_start = set(), "", 0, True
    while i < len(command):
        c, two = command[i], command[i:i + 2]
        here_starts, word_start = word_start, False
        if not quote and (c in SHELL_EXPANSION or (c == "~" and here_starts)):
            found.add("rewrites")
        elif quote == '"' and VARIABLE.match(command, i):
            found.add("rewrites")
        if quote == "'":
            if c == "'":
                quote = ""
        elif c == "\\":
            i += 1
        elif c == "`" or two == "$(":
            found.add("subshell")
        elif c == "$" and re.match(r"[A-Za-z_{]", command[i + 1:i + 2]):
            found.add("expansion")
        elif quote == '"':
            if c == '"':
                quote = ""
        elif c in "'\"":
            quote = c
        elif c == "#" and here_starts:
            end = command.find("\n", i)
            i = len(command) if end < 0 else end - 1
            word_start = True
        elif c in "<>" or two == "&>":
            found.add("redirect")
            if two == "<<":
                found.add("inline")  # a here-document
            while command[i + 1:i + 2] and command[i + 1] in "<>&|":
                i += 1
        elif c in ";&|\n":
            found.add("chain")
            word_start = True
        elif c in "()":
            found.add("subshell")
            word_start = True
        elif c.isspace():
            word_start = True
        i += 1
    if quote:
        found.add("unreadable")
    return found


def commands_in(words):
    """The command in these words, after any NAME=value, and for a command
    that runs another (timeout, find -exec, ...) every command it could be."""
    while words and re.match(r"[A-Za-z_]\w*=", words[0]):
        words = words[1:]
    yield words
    if words and os.path.basename(words[0]) in WRAPPERS:
        for start in range(1, len(words)):
            yield words[start:]


def git_elsewhere(words):
    """git pointed at another folder: -C, --git-dir or --work-tree before the subcommand."""
    if not words or os.path.basename(words[0]) != "git":
        return False
    rest = iter(words[1:])
    for word in rest:
        if word.startswith("-C") or word.split("=")[0] in ("--git-dir", "--work-tree"):
            return True
        if word in GIT_VALUE_FLAGS:
            next(rest, None)
        elif not word.startswith("-"):
            return False
    return False


def inline_script(words):
    """python3 -c, node -e, bash -c and the like."""
    name = os.path.basename(words[0]) if words else ""
    if name in SHELLS:
        return any(re.match(r"-\w*c", w) for w in words[1:])
    if not re.match(r"python|node|perl|ruby", name) or "-m" in words:  # python3 -m unittest -p '...' is no script
        return False
    return any(w in ("-c", "-e", "-p", "-pe") for w in words)


def prints_environment(words, parts):
    if not words:
        return False
    name = os.path.basename(words[0])
    if name in ENVIRONMENT:
        return True
    if name in ("echo", "printf") and "expansion" in parts:
        return True
    if any(re.search(r"/proc/[^/]+/environ", w) for w in words):
        return True
    inline = re.match(r"python|node|perl|ruby", name) and any(w in ("-c", "-e", "-p", "-pe") for w in words)
    return bool(inline and READS_ENVIRONMENT.search(" ".join(words)))


def check_plain(role, command, project):
    """The rules for every helper agent: one plain command, in this repo's
    folder, that doesn't print the environment."""
    parts = shell_parts(command)
    try:
        words = shlex.split(command, comments=False)
    except ValueError:
        parts.add("unreadable")
        words = []
    for start in commands_in(words):
        if git_elsewhere(start):
            refuse_for(role, project, "no git -C (or --git-dir, --work-tree). Run git plainly: you are already in "
                       "this repo's folder (git status, git log -3); read the other repo with enamelware-peek.")
        if prints_environment(start, parts):
            refuse_for(role, project, "nothing that prints the environment, where secrets are. To see whether a "
                       "token is set, run the tool that uses it and read its own \"not set\" message.")
        if inline_script(start):
            if os.path.basename(start[0]) in SHELLS or role in CHECKERS or parts & {"chain", "subshell", "redirect"}:
                parts.add("inline")
        if start and start[0] in ("eval", "source", "."):
            parts.add("subshell")
    for kind in ("inline", "unreadable", "chain", "subshell", "redirect"):
        if kind in parts:
            refuse_for(role, project, ONE_COMMAND[kind])
    return words


def git_option_ok(word):
    if word in SAFE_GIT_FLAGS or SAFE_GIT_NUMBERED.fullmatch(word):
        return True
    name, equals, _ = word.partition("=")
    return bool(equals) and name in SAFE_GIT_VALUE_OPTIONS


def read_only_git_ok(words, subcommands=GIT_SUBCOMMANDS, extra_flags=()):
    if len(words) < 2 or words[0] != "git" or words[1] not in subcommands:
        return False
    rest = iter(words[2:])
    for word in rest:
        if word == "--":
            return True  # everything after "--" is a file path, not an option
        if word.startswith(GIT_TEXT_SEARCHES) and words[1] in ("log", "diff", "show"):
            if len(word) == 2 and next(rest, "-").startswith("-"):
                return False
        elif word.startswith("-") and word not in extra_flags and not git_option_ok(word):
            return False
    return True


def grep_ok(words, project):
    """grep or git grep (the words after it): safe options, one pattern, and
    nothing outside the repo."""
    pattern, paths, options = False, [], True
    rest = iter(words)
    for word in rest:
        if options and word == "--":
            options = False
        elif options and word.startswith("-") and word != "-":
            name, equals, _ = word.partition("=")
            number, text = SEARCH_NUMBERS.fullmatch(word), SEARCH_PATTERN.fullmatch(word)
            if number:
                if not number.group(1) and not next(rest, "").isdigit():
                    return False
            elif text:
                if not text.group(1) and next(rest, None) is None:
                    return False
                pattern = True
            elif not (SEARCH_FLAGS.fullmatch(word) or re.fullmatch(r"-\d+", word) or word in SEARCH_LONG
                      or (equals and name in SEARCH_LONG_VALUES)):
                return False
        else:
            paths.append(word)
    if not pattern:
        if not paths:
            return False
        paths = paths[1:]  # the first plain word is the pattern
    return all(in_repo(p, project) for p in paths)


def ls_ok(words, flag_ok, project):
    options = True
    for word in words:
        if options and word == "--":
            options = False
        elif options and word.startswith("-"):
            if not flag_ok(word):
                return False
        elif not in_repo(word, project):
            return False
    return True


def search_ok(words, project):
    """ls, grep, git grep or git ls-files, inside the repo."""
    if words[:1] == ["ls"]:
        return ls_ok(words[1:], LS_FLAGS.fullmatch, project)
    if words[:1] == ["grep"]:
        return grep_ok(words[1:], project)
    if words[:2] == ["git", "grep"]:
        return grep_ok(words[2:], project)
    if words[:2] == ["git", "ls-files"]:
        return ls_ok(words[2:], LS_FILES_FLAGS.__contains__, project)
    return False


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


def check_checker_bash(role, command, project):
    words = check_plain(role, command, project)
    if "rewrites" in shell_parts(command):
        refuse_for(role, project, "no $ variables, braces, wildcards, ~ or backslashes outside quotes. Put a "
                   "search pattern in single quotes: grep -rn 'a.*b' docs.")
    if role in RUNS_TESTS and any(re.fullmatch(p, command) for p in RUN_TESTS):
        return
    if read_only_git_ok(words) or search_ok(words, project) or peek_ok(words) or issue_view_ok(words):
        return
    if role in LISTS_ISSUES and issue_list_ok(words):
        return
    if commit_ok(role, words, project):
        return
    refuse_for(role, project, f"command not allowed: {command}")


def check_builder_bash(role, command, project):
    words = check_plain(role, command, project)
    for start in commands_in(words):
        if not start:
            continue
        old = OLD_SCRIPTS.fullmatch(start[0]) or (len(start) > 1 and start[0] in SHELLS
                                                  and OLD_SCRIPTS.fullmatch(start[1]))
        if old:
            refuse_for(role, project, f"not this repo's old script: use the plugin's, enamelware-{old.group(1)}.")
        if start[0] in ("cd", "pushd", "popd"):
            refuse_for(role, project, "no cd: every command already runs in this repo's folder. Give paths instead.")
        if role in TEXT_ONLY and start[:2] == ["git", "add"]:
            paths = [p for p in start[2:] if p != "--"]
            if not paths or any(p.startswith("-") or p == "." for p in paths):
                refuse_for(role, project, "git add names each file.")
            for path in paths:
                check_write(role, path, project)
        if role in TEXT_ONLY and start[:2] == ["git", "commit"] and any(
                re.match(r"-[a-zA-Z]*a", w) or w in ("--all", "--amend") for w in start[2:]):
            refuse_for(role, project, "git commit without -a or --amend: stage the files by name first.")
    if colon_push(command):
        refuse_for(role, project, "no push that names its target with a colon. Push the issue's branch: "
                   "git push origin issue-N.")


def check_bash(role, command, project):
    (check_builder_bash if role in BUILDERS else check_checker_bash)(role, command.strip(), project)


def inside(target, area, project):
    folder = os.path.realpath(os.path.join(project, area))
    return os.path.commonpath([folder, target]) == folder


def in_repo(path, project):
    return inside(os.path.realpath(os.path.join(project, path)), ".", project)


def in_scratchpad(target):
    """Inside a session's scratchpad folder: <temp>/claude-.../scratchpad/."""
    for temp in {tempfile.gettempdir(), "/tmp"}:
        root = os.path.realpath(temp)
        if re.match(re.escape(root) + r"/claude-[^/]+/(.+/)?scratchpad/.", target):
            return True
    return False


def names(text, path, folder):
    """Whether the text names this path as a whole: not as part of a longer
    one, and a folder only as `folder` or folder/, never as a plain word."""
    name = re.escape(path)
    if not folder:
        return bool(re.search(rf"(?<![\w./-])(?:\./)?{name}(?![\w/-]|\.\w)", text))
    return bool(re.search(rf"(?<![\w./-])(?:\./)?{name}/(?![\w-]|\.\w)|`(?:\./)?{name}`", text))


def named_by_issue(target, project):
    """On branch issue-N: whether issue N's title or body names this file, or
    a folder it is in. Comments don't count: the helpers write those too."""
    branch = re.fullmatch(r"issue-(\d+)", current_branch(project))
    if not branch or not inside(target, ".", project):
        return False
    try:
        out = subprocess.run(["gh", "issue", "view", branch.group(1), "--json", "title,body"], cwd=project,
                             capture_output=True, text=True, timeout=20)
        issue = json.loads(out.stdout) if out.returncode == 0 else {}
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    text = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
    path = os.path.relpath(target, os.path.realpath(project))
    folder = False
    while path and path != ".":
        if names(text, path, folder):
            return True
        path, folder = os.path.dirname(path), True
    return False


def check_write(role, path, project):
    areas = write_areas(role, project)
    if not areas:
        refuse_for(role, project, "read-only here, no file changes.")
    target = os.path.realpath(os.path.join(project, path)) if path else ""
    if target and role in BUILDERS and in_scratchpad(target):
        return
    if target and not any(inside(target, a, project) for a in never_areas(role, project)):
        if inside(target, ".", project) and any(inside(target, a, project) for a in areas):
            if role not in TEXT_ONLY or target.endswith(TEXT_FILES):
                return
    why = "."
    if role in TEXT_ONLY:
        why = ". Code changes after a PASS go back to the reviewer: leave this one and say so in your reply."
    elif target and role in FOLLOWS_ISSUE and not any(inside(target, a, project) for a in PROTECTED):
        if named_by_issue(target, project):
            return
        why = (". An approved issue can ask for it, but this branch's issue doesn't name this file or its folder "
               "(or couldn't be read).")
    refuse_for(role, project, f"may not write {path}{why}")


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
