#!/usr/bin/env bash
# preflight.sh — Phase 0.
#
# Detects the three optional tools (rtk, ast-grep, gh), loads or writes
# .readme-agents-doc/config.json, and exports RTK_MODE, SG_MODE, GH_MODE for
# downstream scripts. On first run, emits a JSON action prompt on stdout that
# the parent agent uses to ask the user for install/skip preferences.
#
# Env inputs (all optional):
#   RTK_MODE, SG_MODE, GH_MODE — force on|off (skips prompt if all set)
#   PREFLIGHT_NONINTERACTIVE=1 — never prompt; use detected defaults
#
# Usage:
#   preflight.sh [--repo PATH] [--config PATH]

set -euo pipefail

REPO="."
CONFIG=".readme-agents-doc/config.json"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)   REPO="$2"; shift 2 ;;
    --config) CONFIG="$2"; shift 2 ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
done

cd "$REPO"
mkdir -p "$(dirname "$CONFIG")"

have() { command -v "$1" >/dev/null 2>&1; }

# --- Detect installed state --------------------------------------------------

RTK_INSTALLED=false; SG_INSTALLED=false; GH_INSTALLED=false; GH_AUTHED=false
if have rtk;      then RTK_INSTALLED=true; fi
if have sg;       then SG_INSTALLED=true; fi
if have gh;       then GH_INSTALLED=true; gh auth status >/dev/null 2>&1 && GH_AUTHED=true; fi

# --- Load prior config if present -------------------------------------------

RTK_MODE_CFG="unset"; SG_MODE_CFG="unset"; GH_MODE_CFG="unset"
if [[ -f "$CONFIG" ]]; then
  RTK_MODE_CFG=$(python3 -c "import json,sys;print(json.load(open('$CONFIG')).get('rtk_mode','unset'))" 2>/dev/null || echo unset)
  SG_MODE_CFG=$(python3 -c "import json,sys;print(json.load(open('$CONFIG')).get('sg_mode','unset'))" 2>/dev/null || echo unset)
  GH_MODE_CFG=$(python3 -c "import json,sys;print(json.load(open('$CONFIG')).get('gh_mode','unset'))" 2>/dev/null || echo unset)
fi

# --- Resolve modes -----------------------------------------------------------
# Priority: env override > saved config > detection default

resolve() {  # tool_installed  cfg_val  env_val  → prints on|off|prompt
  local installed="$1"; local cfg="$2"; local env_val="${3:-}"
  if [[ -n "$env_val" && ( "$env_val" == "on" || "$env_val" == "off" ) ]]; then
    printf '%s' "$env_val"; return
  fi
  if [[ "$cfg" == "on" || "$cfg" == "off" ]]; then
    printf '%s' "$cfg"; return
  fi
  if [[ "$installed" == "true" ]]; then
    printf 'on'; return
  fi
  printf 'prompt'
}

RTK_RESOLVED=$(resolve "$RTK_INSTALLED" "$RTK_MODE_CFG" "${RTK_MODE:-}")
SG_RESOLVED=$(resolve  "$SG_INSTALLED"  "$SG_MODE_CFG"  "${SG_MODE:-}")
GH_RESOLVED=$(resolve  "$GH_AUTHED"     "$GH_MODE_CFG"  "${GH_MODE:-}")

NEEDS_PROMPT=false
[[ "$RTK_RESOLVED" == "prompt" ]] && NEEDS_PROMPT=true
[[ "$SG_RESOLVED"  == "prompt" ]] && NEEDS_PROMPT=true
[[ "$GH_RESOLVED"  == "prompt" ]] && NEEDS_PROMPT=true

# --- Non-interactive path ---------------------------------------------------

if [[ "${PREFLIGHT_NONINTERACTIVE:-0}" == "1" ]]; then
  [[ "$RTK_RESOLVED" == "prompt" ]] && RTK_RESOLVED="off"
  [[ "$SG_RESOLVED"  == "prompt" ]] && SG_RESOLVED="off"
  [[ "$GH_RESOLVED"  == "prompt" ]] && GH_RESOLVED="off"
  NEEDS_PROMPT=false
fi

# --- Emit action prompt to stdout when interactive input needed -------------

if [[ "$NEEDS_PROMPT" == "true" ]]; then
  cat <<JSON
{
  "action": "prompt_user",
  "context": "readme-agents-doc preflight",
  "detected": {
    "rtk": { "installed": $RTK_INSTALLED, "cfg": "$RTK_MODE_CFG" },
    "ast_grep": { "installed": $SG_INSTALLED, "cfg": "$SG_MODE_CFG" },
    "gh": { "installed": $GH_INSTALLED, "authed": $GH_AUTHED, "cfg": "$GH_MODE_CFG" }
  },
  "question": "Enable optional tools for higher-quality README/AGENTS generation?",
  "options": [
    { "id": "install_all", "label": "Install all three (rtk, ast-grep, gh) via brew" },
    { "id": "pick",        "label": "Let me pick per-tool" },
    { "id": "skip_this_run", "label": "Skip this run only" },
    { "id": "skip_forever",  "label": "Skip and don't ask again" }
  ],
  "install_hints": {
    "rtk":       "brew install rtk",
    "ast_grep":  "brew install ast-grep",
    "gh":        "brew install gh && gh auth login"
  }
}
JSON
  echo "[preflight] awaiting user selection (see stdout JSON)" >&2
  # The parent agent will re-invoke preflight.sh (or write config directly) once
  # the user has chosen. Exit 10 signals "prompt required".
  exit 10
fi

# --- Persist choices --------------------------------------------------------

python3 - <<PY
import json, os
p = "$CONFIG"
try:
    cfg = json.load(open(p))
except Exception:
    cfg = {}
cfg["rtk_mode"] = "$RTK_RESOLVED"
cfg["sg_mode"]  = "$SG_RESOLVED"
cfg["gh_mode"]  = "$GH_RESOLVED"
cfg["rtk_installed"] = json.loads("$RTK_INSTALLED")
cfg["sg_installed"]  = json.loads("$SG_INSTALLED")
cfg["gh_installed"]  = json.loads("$GH_INSTALLED")
cfg["gh_authed"]     = json.loads("$GH_AUTHED")
with open(p, "w") as f: json.dump(cfg, f, indent=2)
PY

echo "[preflight] rtk=$RTK_RESOLVED sg=$SG_RESOLVED gh=$GH_RESOLVED → $CONFIG" >&2

# --- Emit env exports for sourcing --------------------------------------------
# Downstream scripts should source `eval "$(preflight.sh --export)"` if they
# want the env vars directly. Otherwise just read the config.

cat <<EOF
export RTK_MODE=$RTK_RESOLVED
export SG_MODE=$SG_RESOLVED
export GH_MODE=$GH_RESOLVED
EOF
