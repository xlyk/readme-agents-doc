#!/usr/bin/env bash
# run_cmd.sh — wrap any shell command with RTK when available.
#
# When RTK_MODE=on and `rtk` is on $PATH, runs the command as `rtk gain <cmd>`.
# Otherwise passes through unchanged.
#
# Usage:
#   run_cmd.sh git log -20 --pretty=%s
#   run_cmd.sh rg -n TODO --glob '!node_modules'

set -euo pipefail

if [[ "${RTK_MODE:-off}" == "on" ]] && command -v rtk >/dev/null 2>&1; then
  exec rtk gain "$@"
else
  exec "$@"
fi
