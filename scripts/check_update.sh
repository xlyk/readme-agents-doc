#!/usr/bin/env bash
# check_update.sh — is the installed skill behind its source repo?
#
# Compares the commit recorded in .install-meta.json (written by install.sh at
# install time) against the latest `main` of the source repo. When the source
# has an `origin` remote it fetches `origin/main` first, so upstream merges are
# detected without a manual pull; otherwise it compares against local `main`.
#
# Best-effort by design: if metadata or the source repo is missing, or the repo
# is offline, it reports {"checked": false, ...} and exits 0 rather than failing
# the pipeline. Exit codes: 0 = up to date or could not check, 10 = update
# available (so callers may branch on the code as well as the JSON).
#
# Output: a single JSON object on stdout.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
META="$ROOT/.install-meta.json"

emit() { printf '%s\n' "$1"; }

if [[ ! -f "$META" ]]; then
  emit '{"checked":false,"reason":"no .install-meta.json — installed without install.sh"}'
  exit 0
fi

read -r SRC INSTALLED < <(python3 - "$META" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
print(m.get("source_repo", ""), m.get("installed_sha", ""))
PY
)

if [[ -z "$SRC" || ! -d "$SRC/.git" ]]; then
  emit "{\"checked\":false,\"reason\":\"source repo not found: ${SRC:-unset}\"}"
  exit 0
fi

# Prefer origin/main (fetch first) so upstream merges show up without a pull.
FETCHED=false
if git -C "$SRC" remote get-url origin >/dev/null 2>&1; then
  if git -C "$SRC" fetch -q origin main 2>/dev/null; then FETCHED=true; fi
  LATEST_REF="origin/main"
else
  LATEST_REF="main"
fi

LATEST="$(git -C "$SRC" rev-parse "$LATEST_REF" 2>/dev/null || true)"
if [[ -z "$LATEST" ]]; then
  emit "{\"checked\":false,\"reason\":\"cannot resolve ${LATEST_REF} in ${SRC}\",\"fetched\":${FETCHED}}"
  exit 0
fi

BEHIND="$(git -C "$SRC" rev-list --count "${INSTALLED}..${LATEST_REF}" 2>/dev/null || echo "")"
if [[ -z "$BEHIND" ]]; then
  # installed_sha unknown to the source (rewritten history / diverged).
  UPDATE=true; BEHIND=null
elif [[ "$BEHIND" -gt 0 ]]; then
  UPDATE=true
else
  UPDATE=false
fi

emit "{\"checked\":true,\"update_available\":${UPDATE},\"installed\":\"${INSTALLED}\",\"latest\":\"${LATEST}\",\"behind\":${BEHIND},\"fetched\":${FETCHED},\"source_repo\":\"${SRC}\"}"
[[ "$UPDATE" == "true" ]] && exit 10 || exit 0
