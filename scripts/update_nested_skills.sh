#!/usr/bin/env bash
# update_nested_skills.sh — refresh vendored skills/ from upstream sources.
#
# Currently updates:
#   assets/writing-clearly-and-concisely/ ← softaworks/agent-toolkit main
#
# Requires: gh (authenticated).
#
# Usage:
#   update_nested_skills.sh
#
# Idempotent — writes only when upstream differs. Preserves LICENSES/ATTRIBUTION.md.

set -euo pipefail

DEST_ROOT="$(cd "$(dirname "$0")/../assets/writing-clearly-and-concisely" && pwd)"
SRC_REPO="softaworks/agent-toolkit"
SRC_PATH="assets/writing-clearly-and-concisely"

if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI required" >&2; exit 2
fi
if ! gh auth status >/dev/null 2>&1; then
  echo "gh not authenticated" >&2; exit 2
fi

fetch() {
  local remote_path="$1"; local local_path="$2"
  echo "→ $remote_path"
  gh api "repos/$SRC_REPO/contents/$remote_path" --jq '.content' | base64 -d > "$local_path"
}

mkdir -p "$DEST_ROOT/elements-of-style" "$DEST_ROOT/LICENSES"

fetch "$SRC_PATH/SKILL.md"                                   "$DEST_ROOT/SKILL.md"
fetch "$SRC_PATH/README.md"                                  "$DEST_ROOT/README.md"
fetch "$SRC_PATH/signs-of-ai-writing.md"                     "$DEST_ROOT/signs-of-ai-writing.md"
fetch "$SRC_PATH/elements-of-style/01-introductory.md"       "$DEST_ROOT/elements-of-style/01-introductory.md"
fetch "$SRC_PATH/elements-of-style/02-elementary-rules-of-usage.md"          "$DEST_ROOT/elements-of-style/02-elementary-rules-of-usage.md"
fetch "$SRC_PATH/elements-of-style/03-elementary-principles-of-composition.md" "$DEST_ROOT/elements-of-style/03-elementary-principles-of-composition.md"
fetch "$SRC_PATH/elements-of-style/04-a-few-matters-of-form.md"              "$DEST_ROOT/elements-of-style/04-a-few-matters-of-form.md"
fetch "$SRC_PATH/elements-of-style/05-words-and-expressions-commonly-misused.md" "$DEST_ROOT/elements-of-style/05-words-and-expressions-commonly-misused.md"

# Refresh upstream LICENSE
gh api "repos/$SRC_REPO/contents/LICENSE" --jq '.content' | base64 -d > "$DEST_ROOT/LICENSES/upstream-LICENSE.txt"

echo "done → $DEST_ROOT"
