#!/usr/bin/env python3
"""
verify_commands.py — probe each extracted command with `--help` / dry-run.

Marks `verified: true` when the underlying runner (make, npm, cargo, ...) is
installed. Never executes side-effect-producing commands.

Usage:
  verify_commands.py [--inventory PATH] [--repo PATH]
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path


def which(name: str) -> bool:
    try:
        r = subprocess.run(["which", name], capture_output=True, text=True, timeout=3)
        return r.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def probe(cmd_str: str, root: Path) -> bool:
    """Return True when the runner for the command exists."""
    tokens = shlex.split(cmd_str)
    if not tokens:
        return False
    runner = tokens[0]

    # Special-cases where we can go further than existence of the runner.
    if runner == "make":
        # Check target exists.
        if len(tokens) >= 2:
            target = tokens[1]
            r = subprocess.run(["make", "-n", target], cwd=root,
                               capture_output=True, text=True, timeout=8)
            return r.returncode == 0 or "No rule to make target" not in r.stderr
        return which("make")
    if runner in ("npm", "pnpm", "yarn"):
        return which(runner)
    if runner == "cargo":
        return which("cargo")
    if runner == "go":
        return which("go")
    if runner == "just":
        return which("just")
    if runner == "task":
        return which("task")
    if runner == "pytest":
        return which("pytest")
    if runner == "ruff":
        return which("ruff")
    if runner == "gofmt":
        return which("gofmt")

    # Generic — just check runner is on PATH.
    return which(runner)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default=".readme-agents-doc/inventory.json")
    ap.add_argument("--repo", default=".")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    inv_path = Path(args.inventory)
    if not inv_path.is_absolute():
        inv_path = root / inv_path
    if not inv_path.exists():
        print(f"[verify_commands] inventory missing: {inv_path}", file=sys.stderr)
        return 2

    inv = json.loads(inv_path.read_text())
    total, verified = 0, 0
    for bucket, cmds in (inv.get("commands") or {}).items():
        for c in cmds:
            total += 1
            ok = probe(c["cmd"], root)
            c["verified"] = ok
            if ok:
                verified += 1

    inv_path.write_text(json.dumps(inv, indent=2))
    print(f"[verify_commands] {verified}/{total} verified → {inv_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
