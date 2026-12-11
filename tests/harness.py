# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""What the script tests share: a throwaway repo with its own throwaway
"GitHub" (a bare repo), one of the two repos' settings files from
docs/v2-migration/, and a stand-in `gh` that serves a made-up board and pull
requests from a JSON file and logs every call. Nothing here talks to GitHub.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin")
MIGRATION = os.path.join(ROOT, "docs", "v2-migration")
SETTINGS = {
    "kettle-video": os.path.join(MIGRATION, "kettle-video", "enamelware.json"),
    "enamel": os.path.join(MIGRATION, "enamel", "enamelware.json"),
}

GIT_ENV = dict(
    GIT_AUTHOR_NAME="Example", GIT_AUTHOR_EMAIL="example@invalid",
    GIT_COMMITTER_NAME="Example", GIT_COMMITTER_EMAIL="example@invalid",
    GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
)

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, re, sys
args = sys.argv[1:]
path = os.environ["FAKE_GH_STATE"]
state = json.load(open(path))
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")

def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default

def save():
    json.dump(state, open(path, "w"))

def jq(value, expr):
    if expr is None:
        print(json.dumps(value)); return
    if expr == ".[0].url":
        print(value[0]["url"] if value else ""); return
    if expr == "length":
        print(len(value)); return
    if expr == ".[].number":
        for v in value: print(v["number"])
        return
    if expr.startswith("."):
        print(value.get(expr[1:], "")); return
    raise SystemExit("fake gh: no jq " + expr)

if args[:2] == ["project", "item-list"]:
    print(json.dumps(state["board"]))
elif args[:2] == ["project", "item-add"]:
    if opt("--jq") == ".id": print("ADDED-" + opt("--url").rsplit("/", 1)[1])
elif args[:2] == ["project", "item-edit"]:
    pass
elif args[:2] == ["label", "create"]:
    pass
elif args[:2] == ["issue", "list"]:
    s = opt("--state", "open")
    print(json.dumps([i for i in state.get("issues", []) if i["repo"] == opt("--repo")
                      and opt("--label") in i["labels"] and s in (i.get("state", "open"), "all")]))
elif args[:2] == ["issue", "create"]:
    number = 500 + len(state.get("issues", []))
    state.setdefault("issues", []).append({"repo": opt("--repo"), "number": number, "title": opt("--title"),
                                           "labels": [opt("--label")], "body": opt("--body")}); save()
    print("https://github.com/%s/issues/%d" % (opt("--repo"), number))
elif args[:2] == ["api", "graphql"]:
    if state.get("offline"):
        sys.stderr.write("error connecting to api.github.com\n"); sys.exit(1)
    fields = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("query="))
    key = fields["owner"] + "/" + fields["name"] + "#" + fields["number"]
    nodes = state.get("issue_cards", {}).get(key, [])
    print(json.dumps({"data": {"repository": {"issue": {"projectItems": {"nodes": nodes}}}}}))
elif args[:2] == ["issue", "view"]:
    n = args[2]
    jq({"state": state.get("states", {}).get(n, "OPEN"),
        "title": state.get("titles", {}).get(n, "Issue " + n)}, opt("--jq"))
elif args[:2] in (["issue", "edit"], ["issue", "comment"], ["issue", "close"]):
    if args[1] == "comment":
        text = opt("--body") or open(opt("--body-file")).read()
        state.setdefault("comments", {}).setdefault(args[2], []).append({"id": 900, "body": text}); save()
    if args[1] == "close":
        state.setdefault("states", {})[args[2]] = "CLOSED"; save()
elif args[:2] == ["pr", "list"]:
    s = opt("--state", "open")
    prs = [p for p in state.get("prs", []) if p.get("state", "open") == s]
    if opt("--head"): prs = [p for p in prs if p["headRefName"] == opt("--head")]
    if opt("--base"): prs = [p for p in prs if p["baseRefName"] == opt("--base")]
    jq([dict(p, url="https://example.invalid/pull/%d" % p["number"]) for p in prs], opt("--jq"))
elif args[:2] == ["pr", "merge"]:
    for p in state.get("prs", []):
        if str(p["number"]) == args[2]: p["state"] = "merged"
    save()
elif args[:2] == ["pr", "edit"]:
    for p in state.get("prs", []):
        if str(p["number"]) == args[2]: p["baseRefName"] = opt("--base")
    save()
elif args[:2] == ["pr", "create"]:
    print("https://example.invalid/pull/new")
elif args[:1] == ["api"]:
    url = [a for a in args[1:] if a.startswith("repos/")][0]
    comments = state.get("comments", {})
    m = re.fullmatch(r"repos/[^/]+/[^/]+/issues/(\d+)/comments", url)
    if m:
        starts = tuple(re.findall(r'startswith\("(.*?)"\)', opt("--jq")))
        for c in comments.get(m.group(1), []):
            if c["body"].startswith(starts): print(c["id"])
    else:
        cid = int(url.rsplit("/", 1)[1])
        for cs in comments.values():
            for c in cs:
                if c["id"] == cid and "PATCH" in args:
                    c["body"] = open([a for a in args if a.startswith("body=@")][0][6:]).read(); save()
                if c["id"] == cid: print(c["body"] if opt("--jq") == ".body" else c.get("url", ""))
else:
    sys.stderr.write("fake gh: unexpected call " + " ".join(args) + "\n"); sys.exit(1)
'''


def card(item_id, repo, number, status, title="", labels=()):
    content = {"number": number, "repository": repo, "type": "Issue"} if repo else {"type": "DraftIssue"}
    return {"id": item_id, "content": content, "status": status, "title": title, "labels": list(labels)}


def pr(number, head, base="main", refs=None, state="open"):
    refs = refs if refs is not None else [int(head.split("-")[1])]
    return {"number": number, "headRefName": head, "baseRefName": base, "title": head,
            "body": "".join("Refs #%d\n" % n for n in refs) + "\nOne plain sentence.",
            "isCrossRepository": False, "state": state}


class Repo(unittest.TestCase):
    """A throwaway repo for one of the two settings files (SETTINGS key in `which`)."""

    which = "kettle-video"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="enamelware-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.origin = os.path.join(self.tmp, "origin.git")
        self.repo = os.path.join(self.tmp, self.which)
        self.git("init", "--quiet", "--bare", "--initial-branch=main", self.origin, cwd=self.tmp)
        self.git("clone", "--quiet", self.origin, self.repo, cwd=self.tmp)
        os.makedirs(os.path.join(self.repo, ".claude"))
        shutil.copy(SETTINGS[self.which], os.path.join(self.repo, ".claude", "enamelware.json"))
        with open(SETTINGS[self.which], encoding="utf-8") as f:
            self.settings = json.load(f)
        self.write("page.txt", "one\ntwo\nthree\nfour\nfive\n")
        self.git("switch", "--quiet", "-c", "main")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "start")
        self.git("push", "--quiet", "-u", "origin", "main")
        fake = os.path.join(self.tmp, "fake-bin")
        os.makedirs(fake)
        with open(os.path.join(fake, "gh"), "w") as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(fake, "gh"), 0o755)
        self.state_file = os.path.join(self.tmp, "gh-state.json")
        self.log = os.path.join(self.tmp, "gh-calls.log")
        open(self.log, "w").close()
        self.set_state({"board": {"items": []}})
        self.env = dict(os.environ, **GIT_ENV, PATH=os.pathsep.join([fake, BIN, os.environ["PATH"]]),
                        FAKE_GH_STATE=self.state_file, FAKE_GH_LOG=self.log, HOME=self.tmp)

    @property
    def this(self):
        return self.settings["repo"]

    @property
    def other(self):
        return self.settings["otherRepo"]["repo"]

    def set_state(self, state):
        with open(self.state_file, "w") as f:
            json.dump(state, f)

    def state(self):
        with open(self.state_file) as f:
            return json.load(f)

    def calls(self):
        with open(self.log) as f:
            return [json.loads(line) for line in f if line.strip()]

    def git(self, *args, cwd=None, check=True):
        r = subprocess.run(["git", *args], cwd=cwd or self.repo, env=dict(os.environ, **GIT_ENV),
                           capture_output=True, text=True)
        if check and r.returncode:
            self.fail(f"git {' '.join(args)}: {r.stdout}{r.stderr}")
        return r

    def write(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def run_bin(self, name, *args, cwd=None):
        """Runs bin/<name> by its bare name, as Claude Code does with the plugin's bin/ on PATH."""
        return subprocess.run([name, *args], cwd=cwd or self.repo, env=self.env,
                              capture_output=True, text=True, timeout=60)
