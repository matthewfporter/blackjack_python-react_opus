#!/usr/bin/env bash
# Stop hook: before Claude finishes, run backend tests and the frontend build.
# Exit 2 = keep working and fix the failure. Skips when already re-run by a Stop hook.
set -uo pipefail

ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
ACTIVE=$(python3 -c 'import json, sys; print(bool(json.load(sys.stdin).get("stop_hook_active")))' 2>/dev/null || echo False)
[ "$ACTIVE" = "True" ] && exit 0

REPORT=$(mktemp)
LOG=$(mktemp)
trap 'rm -f "$REPORT" "$LOG"' EXIT
failed=0

check() { # check <label> <dir> <command...>
  local label=$1 dir=$2
  shift 2
  if ! (cd "$dir" && "$@") >"$LOG" 2>&1; then
    failed=1
    {
      echo "FAILED: $label (cd ${dir#"$ROOT"/} && $*)"
      tail -n 60 "$LOG"
      echo
    } >>"$REPORT"
  fi
}

[ -f "$ROOT/backend/pyproject.toml" ] && check "backend tests" "$ROOT/backend" uv run pytest -q
[ -f "$ROOT/frontend/package.json" ] && check "frontend build" "$ROOT/frontend" npm run build

if [ "$failed" -ne 0 ]; then
  {
    echo "final-readiness-check: the project is not ready."
    echo
    cat "$REPORT"
    echo "Fix these failures (or tell the user why they can't be fixed) before finishing."
  } >&2
  exit 2
fi
exit 0
