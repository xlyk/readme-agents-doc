#!/usr/bin/env python3
"""
extract_commands.py — pull build/test/lint/run commands from manifests.

Updates the `commands` field of .readme-agents-doc/inventory.json in place.

Reads:
  - package.json:scripts
  - pyproject.toml [tool.poetry.scripts], [project.scripts], [tool.uv]
  - Cargo.toml (default cargo commands)
  - go.mod (default go commands)
  - Makefile (targets)
  - Justfile (recipes)
  - Taskfile.yml (tasks)
  - Gemfile (rake tasks — sample)

Usage:
  extract_commands.py [--inventory PATH] [--repo PATH]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BUILD_KEYWORDS = ("build", "compile", "bundle", "dist", "pack")
TEST_KEYWORDS  = ("test", "spec", "check", "coverage", "cov")
LINT_KEYWORDS  = ("lint", "format", "fmt", "prettier", "eslint", "ruff", "flake8", "black", "isort", "clippy")
RUN_KEYWORDS   = ("start", "run", "serve", "dev", "watch")


def classify(name: str) -> str:
    n = name.lower()
    if any(k in n for k in LINT_KEYWORDS):  return "lint"
    if any(k in n for k in TEST_KEYWORDS):  return "test"
    if any(k in n for k in BUILD_KEYWORDS): return "build"
    if any(k in n for k in RUN_KEYWORDS):   return "run"
    return "other"


def from_package_json(root: Path) -> list[dict]:
    p = root / "package.json"
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text())
    except json.JSONDecodeError:
        return []
    out = []
    for name, cmd in (data.get("scripts") or {}).items():
        # Detect npm/pnpm/yarn preference — default npm.
        runner = "npm run"
        if (root / "pnpm-lock.yaml").exists(): runner = "pnpm"
        elif (root / "yarn.lock").exists(): runner = "yarn"
        out.append({
            "cmd": f"{runner} {name}",
            "desc": cmd,
            "source": f"package.json:scripts.{name}",
            "verified": False,
            "_class": classify(name),
        })
    return out


def from_pyproject(root: Path) -> list[dict]:
    p = root / "pyproject.toml"
    if not p.exists():
        return []
    text = p.read_text(errors="replace")
    out = []

    # [project.scripts] / [tool.poetry.scripts]
    for section in (r"\[project\.scripts\]", r"\[tool\.poetry\.scripts\]"):
        m = re.search(section + r"\s*\n(.+?)(\n\[|\Z)", text, re.DOTALL)
        if m:
            body = m.group(1)
            for entry in re.finditer(r"^\s*([\w\-]+)\s*=\s*[\"'][^\"']+[\"']", body, re.MULTILINE):
                name = entry.group(1)
                out.append({
                    "cmd": name,
                    "desc": "",
                    "source": f"pyproject.toml:{section.strip('[]\\')}.{name}",
                    "verified": False,
                    "_class": classify(name),
                })

    # Default `pytest`, `ruff` presence
    if "[tool.pytest" in text or "pytest" in text:
        out.append({"cmd": "pytest", "desc": "run tests",
                    "source": "pyproject.toml:tool.pytest", "verified": False, "_class": "test"})
    if "ruff" in text.lower():
        out.append({"cmd": "ruff check .", "desc": "lint",
                    "source": "pyproject.toml:tool.ruff", "verified": False, "_class": "lint"})
        out.append({"cmd": "ruff format .", "desc": "format",
                    "source": "pyproject.toml:tool.ruff", "verified": False, "_class": "lint"})
    return out


def from_cargo(root: Path) -> list[dict]:
    if not (root / "Cargo.toml").exists():
        return []
    out = [
        {"cmd": "cargo build", "desc": "build", "source": "Cargo.toml", "verified": False, "_class": "build"},
        {"cmd": "cargo test", "desc": "run tests", "source": "Cargo.toml", "verified": False, "_class": "test"},
        {"cmd": "cargo fmt", "desc": "format", "source": "Cargo.toml", "verified": False, "_class": "lint"},
        {"cmd": "cargo clippy", "desc": "lint", "source": "Cargo.toml", "verified": False, "_class": "lint"},
        {"cmd": "cargo run", "desc": "run", "source": "Cargo.toml", "verified": False, "_class": "run"},
    ]
    return out


def from_gomod(root: Path) -> list[dict]:
    if not (root / "go.mod").exists():
        return []
    return [
        {"cmd": "go build ./...", "desc": "build", "source": "go.mod", "verified": False, "_class": "build"},
        {"cmd": "go test ./...", "desc": "run tests", "source": "go.mod", "verified": False, "_class": "test"},
        {"cmd": "gofmt -l .", "desc": "format check", "source": "go.mod", "verified": False, "_class": "lint"},
        {"cmd": "go vet ./...", "desc": "lint", "source": "go.mod", "verified": False, "_class": "lint"},
    ]


def from_makefile(root: Path) -> list[dict]:
    p = root / "Makefile"
    if not p.exists():
        return []
    text = p.read_text(errors="replace")
    targets = re.findall(r"^([a-zA-Z0-9_.-]+)\s*:", text, re.MULTILINE)
    out = []
    seen = set()
    for t in targets:
        if t.startswith(".") or t in seen:
            continue
        seen.add(t)
        out.append({
            "cmd": f"make {t}",
            "desc": "",
            "source": f"Makefile:{t}",
            "verified": False,
            "_class": classify(t),
        })
    return out


def from_justfile(root: Path) -> list[dict]:
    p = root / "Justfile"
    if not p.exists():
        return []
    text = p.read_text(errors="replace")
    recipes = re.findall(r"^([a-zA-Z0-9_-]+)(?:\s+[^:]*)?:\s*$", text, re.MULTILINE)
    out = []
    for r in recipes:
        out.append({
            "cmd": f"just {r}",
            "desc": "",
            "source": f"Justfile:{r}",
            "verified": False,
            "_class": classify(r),
        })
    return out


def from_taskfile(root: Path) -> list[dict]:
    for name in ("Taskfile.yml", "Taskfile.yaml"):
        p = root / name
        if p.exists():
            text = p.read_text(errors="replace")
            tasks = re.findall(r"^  ([a-zA-Z0-9_-]+):", text, re.MULTILINE)
            out = []
            for t in tasks[:30]:
                out.append({
                    "cmd": f"task {t}",
                    "desc": "",
                    "source": f"{name}:{t}",
                    "verified": False,
                    "_class": classify(t),
                })
            return out
    return []


def merge(inventory: dict, extracted: list[dict]) -> None:
    for item in extracted:
        klass = item.pop("_class", "other")
        bucket = inventory["commands"].setdefault(klass, [])
        # De-dupe by cmd string.
        if not any(x.get("cmd") == item["cmd"] for x in bucket):
            bucket.append(item)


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
        print(f"[extract_commands] inventory.json missing: {inv_path}", file=sys.stderr)
        return 2
    inventory = json.loads(inv_path.read_text())
    inventory.setdefault("commands", {"build": [], "test": [], "lint": [], "run": [], "other": []})

    all_cmds = []
    all_cmds += from_package_json(root)
    all_cmds += from_pyproject(root)
    all_cmds += from_cargo(root)
    all_cmds += from_gomod(root)
    all_cmds += from_makefile(root)
    all_cmds += from_justfile(root)
    all_cmds += from_taskfile(root)

    merge(inventory, all_cmds)
    inv_path.write_text(json.dumps(inventory, indent=2))
    print(f"[extract_commands] merged {len(all_cmds)} candidates → {inv_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
