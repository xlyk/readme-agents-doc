#!/usr/bin/env python3
"""
diff_report.py — produce a drift report without writing anything.

Renders README.md and AGENTS.md in-memory, diffs them against the on-disk
versions, and writes a compact patch report. Used by `--drift-check-only`.

Usage:
  diff_report.py [--repo PATH] [--out PATH] [--style thin|verbose]
"""
from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

# Reuse render.py's engine.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import json


def diff(existing: str, proposed: str, filename: str) -> str:
    if existing == proposed:
        return f"### {filename}\n\nno changes proposed.\n"
    lines = difflib.unified_diff(
        existing.splitlines(keepends=True),
        proposed.splitlines(keepends=True),
        fromfile=f"a/{filename}", tofile=f"b/{filename}", n=2,
    )
    body = "".join(lines) or "(identical)"
    return f"### {filename}\n\n```diff\n{body}\n```\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default=".readme-agents-doc/drift-report.md")
    ap.add_argument("--style", choices=["thin", "verbose"], default="thin")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    ctx_dir = root / ".readme-agents-doc"
    skill_root = Path(__file__).resolve().parent.parent
    tmpl_dir = skill_root / "templates"

    inv = json.loads((ctx_dir / "inventory.json").read_text()) if (ctx_dir / "inventory.json").exists() else {}
    purpose = json.loads((ctx_dir / "purpose.json").read_text()) if (ctx_dir / "purpose.json").exists() else {}
    pr_intel = json.loads((ctx_dir / "pr-intel.json").read_text()) if (ctx_dir / "pr-intel.json").exists() else {}
    scope_plan = json.loads((ctx_dir / "scope-plan.json").read_text()) if (ctx_dir / "scope-plan.json").exists() else {}

    readme_ctx = render.build_readme_context(inv, purpose, pr_intel)
    readme_new = render.merge_managed(
        (root / "README.md").read_text() if (root / "README.md").exists() else "",
        render.render_template((tmpl_dir / "README.md.tmpl").read_text(), readme_ctx),
    )

    agents_tmpl_name = "AGENTS.md.tmpl" if args.style == "thin" else "AGENTS.md.verbose.tmpl"
    agents_ctx = render.build_agents_context(inv, purpose, pr_intel, scope_plan)
    agents_new = render.merge_managed(
        (root / "AGENTS.md").read_text() if (root / "AGENTS.md").exists() else "",
        render.render_template((tmpl_dir / agents_tmpl_name).read_text(), agents_ctx),
    )

    readme_old = (root / "README.md").read_text() if (root / "README.md").exists() else ""
    agents_old = (root / "AGENTS.md").read_text() if (root / "AGENTS.md").exists() else ""

    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)

    report = "# Drift report — readme-agents-doc\n\n"
    report += diff(readme_old, readme_new, "README.md")
    report += "\n"
    report += diff(agents_old, agents_new, "AGENTS.md")
    out.write_text(report)
    print(f"[diff_report] → {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
