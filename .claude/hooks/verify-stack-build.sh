#!/usr/bin/env bash
# PostToolUse hook (Edit|Write): after a backend .py edit, byte-compile it (pytest runs in the Stop hook);
# after a frontend .ts/.tsx edit, run the type-checked build. Exit 2 = report failure to Claude.
set -uo pipefail

ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
FILE=$(python3 -c 'import json, sys; print((json.load(sys.stdin).get("tool_input") or {}).get("file_path", ""))' 2>/dev/null) || exit 0
[ -n "$FILE" ] || exit 0
case "$FILE" in /*) ;; *) FILE="$ROOT/$FILE" ;; esac

LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

fail() {
  {
    echo "verify-stack-build: $1"
    echo "--- last 60 lines of output ---"
    tail -n 60 "$LOG"
    echo "--- fix this before continuing ---"
  } >&2
  exit 2
}

case "$FILE" in
  "$ROOT"/backend/.venv/* | "$ROOT"/frontend/node_modules/* | "$ROOT"/frontend/dist/*)
    exit 0
    ;;
  "$ROOT"/backend/*.py)
    [ -f "$FILE" ] || exit 0
    (cd "$ROOT/backend" && uv run python -m py_compile "$FILE") >"$LOG" 2>&1 \
      || fail "Python compile error in ${FILE#"$ROOT"/}"
    # pytest is left to the Stop hook (final-readiness-check.sh), so half-finished
    # multi-file changes don't fail on every edit.
    ;;
  "$ROOT"/frontend/*.ts | "$ROOT"/frontend/*.tsx)
    (cd "$ROOT/frontend" && npm run build) >"$LOG" 2>&1 \
      || fail "frontend build failed after editing ${FILE#"$ROOT"/} (cd frontend && npm run build)"
    ;;
esac
exit 0
