#!/usr/bin/env bash
# install.sh — (re)install this skill into the user's skills directory and
# record provenance so check_update.sh can tell when it goes stale.
#
# Usage: install.sh [SOURCE_REPO] [DEST_DIR]
#   SOURCE_REPO  defaults to this repo (the one containing this script)
#   DEST_DIR     defaults to ~/.claude/skills/readme-agents-doc
#
# Copies the tree (minus .git and caches) and writes .install-meta.json with the
# source path, the installed commit SHA, the skill version, and a timestamp.
set -euo pipefail

SRC="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
DST="${2:-$HOME/.claude/skills/readme-agents-doc}"

if [[ ! -d "$SRC/.git" ]]; then
  echo "install: source is not a git repo: $SRC" >&2
  exit 1
fi

mkdir -p "$DST"
rsync -a --delete \
  --exclude='.git/' --exclude='.readme-agents-doc/' \
  --exclude='__pycache__/' --exclude='*.pyc' \
  --exclude='.install-meta.json' \
  "$SRC/" "$DST/"

SHA="$(git -C "$SRC" rev-parse HEAD)"
VER="$(sed -n "s/^  version: *'\{0,1\}\([^']*\)'\{0,1\}/\1/p" "$SRC/SKILL.md" | head -1)"
TS="$(date -u +%FT%TZ)"

cat > "$DST/.install-meta.json" <<JSON
{
  "source_repo": "$SRC",
  "installed_sha": "$SHA",
  "version": "$VER",
  "installed_at": "$TS"
}
JSON

echo "install: $DST @ ${SHA:0:9} (v${VER})" >&2
