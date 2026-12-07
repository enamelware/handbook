# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta
#
# Shared by the enamelware-* scripts in bin/: finds the repo the command was
# run in and reads its workflow settings, .claude/enamelware.json. Sourced,
# never run on its own. Sets NAME (the script's name, for messages) and ROOT
# (the repo's top folder), and moves there.

NAME="$(basename "$0")"

fail() { echo "$NAME: $*" >&2; exit 2; }

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || fail "run this inside a git repo"
cd "$ROOT" || fail "can't open $ROOT"
SETTINGS="$ROOT/.claude/enamelware.json"

# A value from the settings file, by key path (for example board.projectNumber).
# Exits 1, printing nothing, when the key isn't there.
setting() {
    [ -f "$SETTINGS" ] || fail "no workflow settings: .claude/enamelware.json is missing (see the handbook's docs/repo-setup.md)"
    python3 - "$SETTINGS" "$1" <<'EOF'
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
for key in sys.argv[2].split("."):
    value = value.get(key) if isinstance(value, dict) else None
if value is None or isinstance(value, (dict, list)):
    sys.exit(1)
print("true" if value is True else "false" if value is False else value)
EOF
}

# The same, but stops with a plain message when the key is missing.
need() {
    setting "$1" || fail "the settings file has no \"$1\" (see the handbook's docs/repo-setup.md)"
}
