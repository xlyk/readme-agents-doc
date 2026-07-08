#!/usr/bin/env bash
# sg_query.sh — ast-grep wrapper with graceful fallback.
#
# When SG_MODE=on and `sg` is on $PATH, runs the query. Otherwise falls back
# to a ripgrep approximation (loses structural precision but avoids failure).
#
# Usage:
#   sg_query.sh <language> <pattern>
#   sg_query.sh python '@deprecated'
#
# Env:
#   SG_MODE=on|off
#   RTK_MODE=on|off   (wraps output)

set -euo pipefail

LANG="${1:-}"
PATTERN="${2:-}"

if [[ -z "$LANG" || -z "$PATTERN" ]]; then
  echo "usage: sg_query.sh <language> <pattern>" >&2
  exit 2
fi

runner() {
  if [[ "${SG_MODE:-off}" == "on" ]] && command -v sg >/dev/null 2>&1; then
    sg -p "$PATTERN" -l "$LANG" --json
    return
  fi
  # Fallback: ripgrep. Language → common extensions.
  case "$LANG" in
    python)  EXT="py" ;;
    js|ts)   EXT="js|jsx|ts|tsx" ;;
    rust)    EXT="rs" ;;
    go)      EXT="go" ;;
    ruby)    EXT="rb" ;;
    java)    EXT="java" ;;
    *)       EXT="" ;;
  esac
  # Escape pattern for regex — best effort
  local re
  re="$(printf '%s' "$PATTERN" | sed 's/[]\/$*.^|[]/\\&/g')"
  if command -v rg >/dev/null 2>&1; then
    if [[ -n "$EXT" ]]; then
      rg -n --no-heading -g "*.{$EXT}" -e "$re" --json || true
    else
      rg -n --no-heading -e "$re" --json || true
    fi
  else
    grep -RIn -E "$re" . 2>/dev/null || true
  fi
}

if [[ "${RTK_MODE:-off}" == "on" ]] && command -v rtk >/dev/null 2>&1; then
  runner | rtk gain
else
  runner
fi
