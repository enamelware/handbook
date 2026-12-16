# Setting up a repo for the workflow

Every Enamelware repo runs the same workflow: /enamelware:draft, /enamelware:next and /enamelware:tidy, the helper agents, the agent guard and the workflow scripts. All of them ship with the handbook plugin, so a repo runs one shared copy. This page is the contract: what a repo keeps itself, and how a new repo (Kettle Storage is next) adopts the plugin.

How work moves through the workflow is in [skills/operations](../skills/operations/SKILL.md); who decides what, in [skills/decisions](../skills/decisions/SKILL.md).

## What the plugin brings

| Part | Where in the plugin | Runs as |
| --- | --- | --- |
| The commands | `commands/` | /enamelware:draft, /enamelware:next, /enamelware:tidy |
| The workflow, split by role | `workflow/` | Read by /enamelware:next and its helpers, each only the part it needs |
| The helper agents | `agents/` | enamelware:builder, enamelware:fixer and enamelware:finisher, which change a branch; enamelware:reviewer, enamelware:test-checker, enamelware:test-writer and enamelware:refactor-scout, which check it or do idle work |
| The agent guard | `hooks/` | Before every Bash, Write and Edit call: keeps every helper agent to one plain command at a time (no `git -C`, nothing chained, nothing that prints the environment) and to its own write areas, lets the checking agents search the code (ls, grep, git grep, git ls-files, git log -G), and tells a refused one what it may do instead; and asks first before a push that names its target with a colon |
| The scripts | `bin/` | enamelware-board, enamelware-after-release, enamelware-branch-done, enamelware-check, enamelware-restack, enamelware-forget-note, enamelware-peek, by these names, from any repo |

## What each repo keeps

Four things, and nothing else of the workflow.

### 1. `scripts/test.sh`

The repo's own checks, behind one interface the commands rely on:

| Call | Does |
| --- | --- |
| `scripts/test.sh` or `scripts/test.sh quick [NAME...]` | The quick check, run on every issue. Names are optional: a repo whose quick check can be narrowed takes the names of the checks for what changed; one that can't accepts them and ignores them. It finishes in under five minutes |
| `scripts/test.sh full` | Everything, run before a pull request of a size L issue, before any version bump or release, and at the end of /enamelware:next all |
| `... --again` | Runs it even if it already passed on this code |

- **The exit code is the verdict:** 0 only when everything passed.
- **"Already passed" on unchanged code:** a pass is remembered against the exact code (for example the commit's file tree, in git's own folder, never in the repo), and the same call on the same code says it already passed and exits 0 instead of running again. A full pass also counts for quick.
- Extra modes (one module, one check) are the repo's own; the agent guard lets the checking agents run `scripts/test.sh` with any mode names and check names.

### 2. `.claude/settings.json`

Permission rules, which a plugin can't carry, and the switch that turns the plugin on for everyone who opens the repo:

```json
{
  "enabledPlugins": { "enamelware@enamelware": true },
  "extraKnownMarketplaces": {
    "enamelware": { "source": { "source": "github", "repo": "enamelware/handbook" } }
  }
}
```

The workflow needs the rules below. A repo adds its own (its build and run commands, its private folders) and never loosens these. Two rules about rules: a new ask or deny rule must never catch a read-only command (git log, show, status and diff; gh issue view and list; ls, cat and grep; `enamelware-board list`; `enamelware-peek`), and pull requests change only through `enamelware-board`, so every direct change to one is denied. The scripts are named once, by their stable names, never by a versioned path.

```json
{
  "allow": [
    "Read(./**)", "Edit(./**)", "Read(~/.claude/plugins/**)",
    "mcp__penpot__high_level_overview", "mcp__penpot__penpot_api_info", "mcp__penpot__export_shape",
    "mcp__claude_ai_Penpot_MCP__high_level_overview", "mcp__claude_ai_Penpot_MCP__penpot_api_info",
    "mcp__claude_ai_Penpot_MCP__export_shape",
    "Bash(scripts/test.sh)", "Bash(scripts/test.sh *)",
    "Bash(enamelware-board *)", "Bash(enamelware-branch-done *)", "Bash(enamelware-restack *)",
    "Bash(enamelware-check)", "Bash(enamelware-check *)", "Bash(enamelware-after-release *)",
    "Bash(enamelware-forget-note *)", "Bash(enamelware-peek *)",
    "Bash(ls)", "Bash(date)", "Bash(date *)",
    "Bash(git status)", "Bash(git status *)", "Bash(git diff)", "Bash(git diff *)", "Bash(git log)",
    "Bash(git log *)", "Bash(git show *)", "Bash(git branch --show-current)", "Bash(git branch --list *)",
    "Bash(git branch -r *)", "Bash(git rev-list *)", "Bash(git rev-parse *)", "Bash(git ls-remote *)",
    "Bash(git add *)", "Bash(git rm *)", "Bash(git commit *)", "Bash(git revert *)",
    "Bash(git switch main)", "Bash(git switch issue-*)", "Bash(git switch -c issue-*)",
    "Bash(git fetch)", "Bash(git fetch *)", "Bash(git pull --ff-only)",
    "Bash(git merge main)", "Bash(git merge origin/main)", "Bash(git merge origin/issue-*)",
    "Bash(git merge --no-ff --no-commit issue-*)", "Bash(git merge --abort)",
    "Bash(git push)", "Bash(git push origin main)", "Bash(git push origin issue-*)",
    "Bash(git push -u origin issue-*)",
    "Bash(gh pr list)", "Bash(gh pr list *)", "Bash(gh pr view *)", "Bash(gh pr diff *)",
    "Bash(gh issue view *)", "Bash(gh issue list)", "Bash(gh issue list *)", "Bash(gh issue create *)",
    "Bash(gh issue edit *)", "Bash(gh issue comment *)", "Bash(gh label list)", "Bash(gh label list *)",
    "Bash(gh label create *)", "Bash(gh api *)", "Bash(gh project list *)", "Bash(gh project view *)",
    "Bash(gh project item-list *)", "Bash(gh project field-list *)"
  ],
  "deny": [
    "Bash(env)", "Bash(env *)", "Bash(printenv)", "Bash(printenv *)", "Bash(set)", "Bash(export)",
    "Bash(export -p*)", "Bash(declare)", "Bash(declare *)",
    "Bash(sudo)", "Bash(sudo *)", "Bash(gh auth token*)", "Bash(gh auth status *--show-token*)",
    "Read(~/.ssh/**)", "Edit(~/.ssh/**)", "Read(~/.config/gh/**)", "Read(~/.claude/.credentials.json)",
    "Read(~/.git-credentials)", "Read(~/.netrc)", "Read(~/.gnupg/**)",
    "Bash(gh pr create*)", "Bash(gh pr merge*)", "Bash(gh pr close*)", "Bash(gh pr edit*)",
    "Bash(gh pr reopen*)", "Bash(gh pr ready*)", "Bash(gh pr review*)", "Bash(gh pr comment*)",
    "Bash(gh pr checkout*)", "Bash(gh pr lock*)", "Bash(gh pr unlock*)", "Bash(gh pr revert*)",
    "Bash(gh pr update-branch*)",
    "Bash(gh api *pulls*-X*)", "Bash(gh api *-X*pulls*)", "Bash(gh api *pulls*--method*)",
    "Bash(gh api *--method*pulls*)", "Bash(gh api *pulls*-f*)", "Bash(gh api *-f*pulls*)",
    "Bash(gh api *pulls*-F*)", "Bash(gh api *-F*pulls*)", "Bash(gh api *pulls*--input*)",
    "Bash(gh api *--input*pulls*)", "Bash(gh api graphql*mutation*PullRequest*)"
  ],
  "ask": [
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)", "Bash(git push * -f*)",
    "Bash(git push *+*)", "Bash(git push *--delete*)", "Bash(git reset --hard*)", "Bash(git branch -D *)",
    "Bash(git switch *--discard-changes*)", "Bash(git switch *--force*)", "Bash(git switch * -f*)",
    "Bash(rm *)", "Bash(rmdir *)", "Bash(git rm /*)", "Bash(git rm * /*)", "Bash(git rm *~*)",
    "Bash(git rm *..*)", "Bash(git rm *$*)", "Bash(git rm -f*)", "Bash(git rm * -f*)", "Bash(git rm -rf*)",
    "Bash(git rm * -rf*)", "Bash(git rm -fr*)", "Bash(git rm * -fr*)", "Bash(git rm *--force*)",
    "Bash(git -C *)", "Bash(git clean *)", "Bash(find * -delete*)",
    "Bash(gh issue create*--repo*)", "Bash(gh issue create*-R*)", "Bash(gh issue edit*--repo*)",
    "Bash(gh issue edit*-R*)", "Bash(gh issue comment*--repo*)", "Bash(gh issue comment*-R*)",
    "Bash(gh label create*--repo*)", "Bash(gh label create*-R*)", "Bash(gh issue delete *)",
    "Bash(gh issue close *)", "Bash(gh label edit*)", "Bash(gh label delete*)", "Bash(gh label clone*)",
    "Bash(gh api *-X*)", "Bash(gh api *--method*)", "Bash(gh api *-f*)", "Bash(gh api *-F*)",
    "Bash(gh api *--input*)",
    "Bash(gh project create*)", "Bash(gh project edit*)", "Bash(gh project delete*)", "Bash(gh project close*)",
    "Bash(gh project copy*)", "Bash(gh project link*)", "Bash(gh project unlink*)",
    "Bash(gh project mark-template*)", "Bash(gh project item-add*)", "Bash(gh project item-create*)",
    "Bash(gh project item-edit*)", "Bash(gh project item-delete*)", "Bash(gh project item-archive*)",
    "Bash(gh project field-create*)", "Bash(gh project field-delete*)",
    "Bash(pip install*)", "Bash(pip3 install*)", "Bash(python3 -m pip install*)", "Bash(npm install*)",
    "Bash(npm i)", "Bash(npm i *)", "Bash(npm ci*)", "Bash(npx *)", "Bash(curl *)", "Bash(wget *)",
    "mcp__penpot__execute_code", "mcp__penpot__submit_feedback",
    "mcp__claude_ai_Penpot_MCP__execute_code", "mcp__claude_ai_Penpot_MCP__submit_feedback",
    "Bash(steam *)", "Edit(.claude/settings.json)", "Edit(.claude/settings.local.json)"
  ]
}
```

**Penpot.** The read-only tools are allowed and the ones that can write ask first. Finding a board by its name goes through `execute_code`, which can also write, so taking a design snapshot asks at least once. The rules name both ways Penpot connects to Claude Code (its own server and the claude.ai connector).

**Reading the web.** Helpers read public pages with the web-fetch tool; `curl` keeps asking. Each site in the settings' `research.sites` gets one rule in `allow`, `WebFetch(domain:<site>)`, so opening it doesn't ask. A rule covers the whole site, not one page of it:

| Repo | Rules | For |
| --- | --- | --- |
| Enamel | `WebFetch(domain:design.penpot.app)`, `WebFetch(domain:help.penpot.app)` | Penpot's API documentation (`design.penpot.app/api/main/doc`) and its integration guide |
| Enamel | `WebFetch(domain:github.com)`, `WebFetch(domain:raw.githubusercontent.com)` | Penpot's source (`github.com/penpot/penpot`) |
| Kettle Video | none | |

A push that names its target with a colon (`git push origin issue-5:main`) needs no rule: the plugin's guard asks first in every session.

### 3. `.claude/enamelware.json`, the workflow's settings

One file holds everything about the workflow that differs between repos. It replaces `.claude/board.json`.

| Key | What it says |
| --- | --- |
| `name`, `repo` | The repo's name in plain words, and `owner/name` on GitHub |
| `board` | The shared board: `owner`, `projectNumber`, `projectId`, `projectUrl`, `statusFieldId`, and `statusOptions` with the ID of each column (Drafted, Ready for dev, Building, More to do, Ready for testing, Done) |
| `decisionLog` | Where decisions are recorded, for example `docs/decisions.md` |
| `quickCheckNames` | Optional: what the builder names in the quick check (for example "the browser checks for the screens the change touches"). Left out when the quick check takes no names |
| `agents.<agent>.reads` | For each helper agent, the repo's files it reads before checking (for example the spec or the design rules) |
| `agents.<agent>.writes` | Where a helper agent may write, as folders or files relative to the repo. The guard refuses everything else. When none are given: the builder writes anywhere in the repo, the fixer wherever the builder does, the finisher in `docs/` and `README.md`, test-checker in `tests/`. The finisher only ever writes `.md` and `.txt` files; refactor-scout never writes. The builder, fixer and finisher may also write in the session's scratchpad folder, and nobody in `.git` or the repo's settings files |
| `agents.<agent>.neverWrites` | Optional: folders or files left out of those areas (for example `vendor`). The builder and the fixer may still change one that the approved issue asks to change: the guard lets them write there only when the issue's text names the folder (`vendor/`) or the file, and the workflow holds them to exactly the change asked for |
| `research.sites` | The sites helpers may read without asking, each with its `WebFetch(domain:...)` rule ("Reading the web" above) |
| `agents.refactor-scout.code` | The folders the scout reads for refactors |
| `releases` | How releases happen. `{"by": "person", "guide": "<file>"}`: the person releases, the way the guide says, and the workflow never bumps or tags. `{"by": "merge-step", "versionFile", "changelog", "tagMessage", "bumpWhen"}`: the builder bumps the version when a change is one `bumpWhen` describes, and the merge step of the issue that finishes a version tags it, after the full check. `releases.afterRelease` (optional, `merge-step` only) is a command the merge step then runs, once, with the version as its last argument; it is empty or left out when there is nothing to run. It is run as plain words, not through a shell, and a failure is reported without undoing the release |
| `otherRepo` | Optional: the other repo this one reads with `enamelware-peek`. `name`, `repo`, `folder` (its folder next to this one), and `role`: `upstream` (this repo uses a pinned copy of it: `pinFile`; a dependency on it counts as built only once released) or `downstream` (it uses this repo: testing comments say what it must do). With `upstream`, `draftBringIn: true` makes /enamelware:next all draft an "Update <name> to <version>" issue when a newer release is out, labelled `bringInLabel` |
| `designSystem` | The design system this repo is styled with: `name` and `repo`. Something it lacks is filed there as an issue labelled `gap` (`enamelware-board gap`), and the issue that found it waits. In the design system's own settings it names itself |
| `design.penpotFile` | Optional: the exact name of the private Penpot file this repo's designs are in, which /enamelware:draft takes snapshots from. Left out when the repo has none |
| `tryBranch.how` | How the person tries a branch, with `{branch}` where the branch name goes. Goes into every testing comment |
| `tryBranch.commandsIn` | The folder the person runs a branch's own commands in, when a change is a command or a tool. Trying a branch may serve a separate copy, so this says which one |
| `tryBranch.savesData` | Optional: the line a testing comment adds when a branch changes how data or settings are saved (what trying the branch does to keep the data safe). Left out when the repo keeps no data |
| `tryBranch.pullRequestLine` | Optional: a line added to every pull request's description, with `{branch}` |
| `testingComment.extra` | Optional sections a testing comment adds: each with a `heading`, `when` it applies, and what it `says` |
| `tidy.smokeCheck` | What the person looks at to check an idle-work branch changed nothing |

Kettle Video's and Enamel's are in [v2-migration](v2-migration/README.md).

### 4. A "Workflow in this repo" section in CLAUDE.md

Short, for what can't be a setting. The helpers read it as part of the repo's rules.

- **Extra hard stops,** on top of the handbook's (for example "the issue and this file contradicting each other").
- **The files behind the size limits** ([skills/operations](../skills/operations/SKILL.md), "Sizes"): the repo's settings file, tokens file, launch script, local server, licence and vendored files, and what counts as a screen here.
- **Rules waiting for the handbook** keep their mark, "(handbook candidate, handbook#N)", wherever they are in CLAUDE.md ([skills/operations](../skills/operations/SKILL.md), "Handbook candidates").
- Anything the builder must do after a change (for example regenerate pages), if it isn't in CLAUDE.md already.

The rest of CLAUDE.md stays as it is: the repo's hard rules, its design rules, its public-writing rules.

## Grep and Glob

Claude Code on Linux and macOS leaves its Grep and Glob tools out of any session or helper that has Bash, even when an agent's own list names them. To give them to the helpers, start the session with `claude --allowedTools Grep,Glob` (a rule in `.claude/settings.json` doesn't do it). Without it, the helpers search with plain `grep`, `git grep` and `git ls-files` commands, which the guard allows. Source: [Claude Code's tools reference](https://code.claude.com/docs/en/tools-reference#glob-tool-behavior), checked on 11 December 2026.

## Trying v2 before it's published

To try a version of the plugin that isn't published yet, check out the handbook on that branch (for example `v2`) in its own folder, and start Claude Code in the repo with `claude --plugin-dir <that folder>`. The folder's plugin replaces the installed enamelware plugin for that session only; the next session without the option is back on the installed one.

The repo's own workflow files can stay in place during the trial. Its own commands keep their old names (/next next to /enamelware:next), and its own agents keep their own guard: the plugin's guard only limits the plugin's agents. The repo does need its `.claude/enamelware.json` and the rules for the `enamelware-*` scripts for the trial. Adding those rules is an edit to its settings, which asks first: the person gives a one-time yes to that edit. During a trial the "Workflow in this repo" section goes in `CLAUDE.local.md`, never committed, instead of CLAUDE.md. The plugin's helpers never run the repo's old scripts: the guard refuses them.

## Adopting the plugin

1. Add the switch and the rules above to `.claude/settings.json`.
2. Write `.claude/enamelware.json`. For a new board column set, read the IDs with `gh project field-list`.
3. Make `scripts/test.sh` follow the interface above.
4. Add the "Workflow in this repo" section to CLAUDE.md.
5. Delete what the plugin replaces, so no helper runs an old copy. Everything each repo deletes is in [v2-migration](v2-migration/README.md); the old scripts are:

   | Old script | Use instead | Kettle Video | Enamel |
   | --- | --- | --- | --- |
   | `scripts/board.sh` | `enamelware-board` | deletes | deletes |
   | `scripts/branch-done.sh` | `enamelware-branch-done` | deletes | deletes |
   | `scripts/forget-note.sh` | `enamelware-forget-note` | deletes | deletes |
   | `scripts/peek.sh` | `enamelware-peek` | deletes | deletes |
   | `scripts/restack.sh` | `enamelware-restack` | has none | deletes |

   `scripts/test.sh` stays: it is the repo's own.
6. Clone the other repo next to this one, if `otherRepo` names one.
7. Run `/enamelware:next` on an empty board: it should report "Nothing in More to do or Ready for dev".
