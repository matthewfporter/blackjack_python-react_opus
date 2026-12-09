#!/usr/bin/env bash
# PreToolUse hook (Bash|Edit|Write): blocks destructive SQL/ORM calls against the blackjack
# database and unsafe database settings in config files. Exit 2 = block; stderr goes to Claude.
set -uo pipefail

read -r -d '' GUARD <<'PY'
import json, os, re, sys
from urllib.parse import urlparse

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)  # Not a payload we understand; don't block.

tool = data.get("tool_name", "")
ti = data.get("tool_input") or {}
path = ti.get("file_path") or ""

if tool == "Bash":
    texts = [ti.get("command", "")]
elif tool == "Write":
    texts = [ti.get("content", "")]
elif tool == "Edit":
    texts = [ti.get("new_string", "")]
else:
    sys.exit(0)
text = "\n".join(t for t in texts if t)
if not text:
    sys.exit(0)

problems = []

# 1. Destructive SQL / ORM calls. Docs (*.md) and these hook scripts describe the patterns
#    rather than run them, so they are exempt.
is_doc = path.endswith(".md") or "/.claude/hooks/" in path
if not is_doc:
    target = r"\b(game_records?|blackjack\w*)\b"
    checks = [
        (rf"\bDROP\s+TABLE\b[^;]*?{target}", "DROP TABLE on '{}'"),
        (rf"\bDROP\s+DATABASE\b[^;]*?{target}", "DROP DATABASE on '{}'"),
        (rf"\bTRUNCATE\b[^;]*?{target}", "TRUNCATE on '{}'"),
        (rf"\bdropdb\b[^;&|\n]*?{target}", "dropdb on '{}'"),
        (r"\b(?:Base\.)?metadata\.drop_all\s*\(", "{}metadata.drop_all(), which drops game_records"),
    ]
    for pattern, message in checks:
        m = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if m:
            problems.append(message.format(m.group(1) if m.groups() else "Base."))

# 2. Config files written with Edit/Write.
name = os.path.basename(path)
is_config = (
    name == ".env"
    or name.startswith(".env.")
    or name == "config.py"
    or name.endswith((".yaml", ".yml", ".toml"))
)
if tool in ("Edit", "Write") and is_config:
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.search(r"[=:]\s*blackjack_admin\b", line):
            problems.append(
                f"{name}: unquoted blackjack_admin username on line {lineno} of the new text "
                f"({line.strip()!r}); quote it, e.g. \"blackjack_admin\", or use the full DATABASE_URL"
            )
        if not re.search(r"(?i)(database|db|sqlalchemy)[\w.\-]*(url|uri|dsn)", line):
            continue
        for url in re.findall(r"[a-z][\w+.\-]*://[^\s\"'`,)]*", line, re.IGNORECASE):
            db_name = urlparse(url).path.lstrip("/")
            if "blackjack" not in db_name.lower():
                problems.append(
                    f"{name}: database URL on line {lineno} of the new text points at "
                    f"'{db_name or '(none)'}', not the blackjack database "
                    "(expected .../blackjack_python)"
                )

if problems:
    print("BLOCKED by .claude/hooks/guard-postgres-history.sh:", file=sys.stderr)
    for p in problems:
        print(f"  - {p}", file=sys.stderr)
    print(
        "The game_records score history is the user's real data. Do not retry another way. "
        "If the user explicitly wants this, explain the exact command and let them run it "
        "themselves (e.g. '! psql ...'), after a pg_dump backup. See the postgres-blackjack-db skill.",
        file=sys.stderr,
    )
    sys.exit(2)
PY

exec python3 -c "$GUARD"
