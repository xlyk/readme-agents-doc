#!/usr/bin/env python3
"""
detect_scopes.py — nested AGENTS.md scope planner.

Given inventory.json, list which subdirectories deserve their own scoped
AGENTS.md. A directory qualifies when it satisfies at least one of:

  - Contains its own manifest (package.json / Cargo.toml / go.mod / pyproject)
  - Sits under packages/, apps/, services/, libs/, crates/, modules/, cmd/
  - Has ≥ 20 source files and its own README

Emits .readme-agents-doc/scope-plan.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


MONOREPO_ROOTS = {"packages", "apps", "services", "libs", "crates", "modules", "cmd"}
MANIFEST_NAMES = {"package.json", "Cargo.toml", "go.mod", "pyproject.toml",
                  "setup.py", "composer.json", "pom.xml", "build.gradle"}


def qualifies(subdir: Path, root: Path) -> tuple[bool, list[str]]:
    reasons = []
    # Own manifest?
    for m in MANIFEST_NAMES:
        if (subdir / m).exists():
            reasons.append(f"manifest:{m}")
            break

    # Under a monorepo root?
    rel = subdir.relative_to(root)
    if len(rel.parts) >= 2 and rel.parts[0] in MONOREPO_ROOTS:
        reasons.append(f"monorepo-root:{rel.parts[0]}")

    # Own README?
    if (subdir / "README.md").exists():
        reasons.append("has-README")

    # Enough source files?
    files = sum(1 for _ in subdir.rglob("*") if _.is_file())
    if files >= 20:
        reasons.append(f"file-count:{files}")

    return (len(reasons) >= 2 and (
        any(r.startswith("manifest") for r in reasons)
        or any(r.startswith("monorepo-root") for r in reasons)
    ), reasons)


def one_liner_from_manifest(subdir: Path) -> str:
    for m in ("package.json", "composer.json"):
        p = subdir / m
        if p.exists():
            try:
                data = json.loads(p.read_text())
                if data.get("description"):
                    return data["description"]
            except json.JSONDecodeError:
                pass
    for m in ("Cargo.toml", "pyproject.toml"):
        p = subdir / m
        if p.exists():
            import re
            text = p.read_text(errors="replace")
            m2 = re.search(r'^\s*description\s*=\s*"([^"]+)"', text, re.MULTILINE)
            if m2:
                return m2.group(1)
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default=".readme-agents-doc/scope-plan.json")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)

    scopes = []
    # Walk top 3 levels only.
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        # Monorepo shape: root/packages/*/
        if entry.name in MONOREPO_ROOTS:
            for sub in sorted(entry.iterdir()):
                if not sub.is_dir(): continue
                ok, reasons = qualifies(sub, root)
                if ok:
                    scopes.append({
                        "path": str(sub.relative_to(root)) + "/",
                        "one_liner": one_liner_from_manifest(sub),
                        "reasons": reasons,
                    })
        else:
            ok, reasons = qualifies(entry, root)
            if ok:
                scopes.append({
                    "path": entry.name + "/",
                    "one_liner": one_liner_from_manifest(entry),
                    "reasons": reasons,
                })

    payload = {"scopes": scopes, "count": len(scopes)}
    out.write_text(json.dumps(payload, indent=2))
    print(f"[detect_scopes] {len(scopes)} scoped AGENTS.md candidates → {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
