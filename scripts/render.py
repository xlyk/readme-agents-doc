#!/usr/bin/env python3
"""
render.py — Phase 5: idempotent template rendering.

Reads:
  templates/README.md.tmpl
  templates/AGENTS.md.tmpl (or AGENTS.md.verbose.tmpl)
  templates/scoped-AGENTS.md.tmpl
  templates/CLAUDE.md.bridge.tmpl
  .readme-agents-doc/inventory.json
  .readme-agents-doc/purpose.json
  .readme-agents-doc/pr-intel.json (optional)
  .readme-agents-doc/scope-plan.json (optional)

Writes:
  README.md  (root; managed sections rewritten, rest preserved)
  AGENTS.md  (root; managed sections rewritten, rest preserved)
  <scope>/AGENTS.md  (per scoped subsystem)
  CLAUDE.md  (only when --emit-claude-bridge is passed)

Template syntax:
  {{VAR}}       — scalar substitution
  {{#LIST}}...{{/LIST}} — loop over list of dicts; inner {{FIELD}} referenced
  {{#FLAG}}...{{/FLAG}} — conditional block, keeps body when FLAG truthy

Managed sections are anchored by their Markdown heading — no HTML markers.
On re-run (see merge_managed):
  - Each managed heading's body is replaced with re-rendered content.
  - Sections the templates don't own, and the title/intro preamble, are preserved.
  - Managed headings absent from the file are appended in template order.

Usage:
  render.py [--repo PATH] [--style thin|verbose] [--emit-claude-bridge] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---- Template engine --------------------------------------------------------

LOOP_RE = re.compile(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", re.DOTALL)
VAR_RE  = re.compile(r"\{\{(\w+)\}\}")


def render_template(tmpl: str, ctx: dict) -> str:
    """Very small mustache-like renderer."""

    def loop_repl(match: re.Match) -> str:
        key, body = match.group(1), match.group(2)
        val = ctx.get(key)
        if not val:
            return ""
        if isinstance(val, bool):
            return render_template(body, ctx) if val else ""
        if isinstance(val, list):
            out = []
            for item in val:
                inner_ctx = dict(ctx)
                if isinstance(item, dict):
                    inner_ctx.update({k.upper(): v for k, v in item.items()})
                    inner_ctx.update(item)
                else:
                    inner_ctx["ITEM"] = item
                out.append(render_template(body, inner_ctx))
            return "".join(out)
        # Scalar truthy — treat as flag; expose its value under same key.
        return render_template(body, ctx)

    while LOOP_RE.search(tmpl):
        tmpl = LOOP_RE.sub(loop_repl, tmpl)

    def var_repl(match: re.Match) -> str:
        key = match.group(1)
        val = ctx.get(key)
        if val is None:
            return ""
        if isinstance(val, list):
            return ", ".join(str(v) for v in val)
        return str(val)

    return VAR_RE.sub(var_repl, tmpl)


# ---- Managed regions (heading-anchored) ------------------------------------
#
# Managed sections are tracked by their Markdown heading, not by HTML-comment
# markers. The rendered template defines the set of managed headings; on re-run
# each managed section's body is replaced in place, sections the template does
# not own are preserved verbatim, and template sections absent from the file are
# appended in template order. The preamble (title + intro before the first
# level-2 heading) is preserved from the existing file when present.
#
# Contract for humans: keep your own prose under its own `##` heading. Loose
# prose inside a managed section is part of that section and will be replaced.

FENCE_RE = re.compile(r"^\s*(```|~~~)")
H2_RE = re.compile(r"^(#{1,2})\s+(.+?)\s*$")


def _norm_heading(text: str) -> str:
    """Normalize a heading for matching: collapse space, lowercase, drop trailing punctuation."""
    return re.sub(r"\s+", " ", text).strip().lower().rstrip(":").rstrip("—-").strip()


def split_sections(md: str) -> tuple[str, list[tuple[str, str]]]:
    """Split markdown into (preamble, [(norm_heading, section_text), ...]).

    A section begins at a level-1 or level-2 ATX heading found outside fenced
    code blocks and runs to the next such heading. `#` inside ``` / ~~~ fences
    is ignored so code comments never look like headings. The preamble is
    everything before the first level-2 heading (title + any intro).
    """
    lines = md.splitlines(keepends=True)
    in_fence = False
    boundaries: list[int] = []
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = H2_RE.match(line)
        if m and len(m.group(1)) == 2:  # only '##' opens a managed section
            boundaries.append(i)
    if not boundaries:
        return md, []
    preamble = "".join(lines[: boundaries[0]])
    sections: list[tuple[str, str]] = []
    for idx, start in enumerate(boundaries):
        end = boundaries[idx + 1] if idx + 1 < len(boundaries) else len(lines)
        text = "".join(lines[start:end])
        heading = H2_RE.match(lines[start]).group(2)
        sections.append((_norm_heading(heading), text))
    return preamble, sections


def merge_managed(existing: str, rendered: str) -> str:
    """Merge freshly-rendered managed sections into an existing file by heading."""
    if not existing.strip():
        return rendered

    _, rendered_sections = split_sections(rendered)
    managed = dict(rendered_sections)  # norm_heading -> rendered section text
    if not managed:
        return rendered

    existing_preamble, existing_sections = split_sections(existing)
    if not existing_sections:
        # Nothing to anchor to: keep the existing text as preamble, append all.
        body = "\n\n".join(text.rstrip() for _, text in rendered_sections)
        return existing.rstrip() + "\n\n" + body + "\n"

    blocks = [existing_preamble.rstrip()]
    consumed: set[str] = set()
    for key, text in existing_sections:
        if key in managed:
            blocks.append(managed[key].rstrip())
            consumed.add(key)
        else:
            blocks.append(text.rstrip())  # human-owned section, preserved
    for key, text in rendered_sections:
        if key not in consumed:
            blocks.append(text.rstrip())  # new managed section, appended
    return "\n\n".join(b for b in blocks if b) + "\n"


# ---- Context builders -------------------------------------------------------

def build_readme_context(inv: dict, purpose: dict, pr_intel: dict) -> dict:
    languages = ", ".join(l["name"] for l in inv.get("languages", []) if l.get("primary")) or "polyglot"
    frameworks = ", ".join(inv.get("frameworks", [])) or "n/a"
    cmds = inv.get("commands") or {}
    quickstart_lines = []

    build_cmds = cmds.get("build") or []
    test_cmds = cmds.get("test") or []
    run_cmds = cmds.get("run") or []
    verified_build = next((c for c in build_cmds if c.get("verified")), None) or (build_cmds[0] if build_cmds else None)
    verified_test  = next((c for c in test_cmds  if c.get("verified")), None) or (test_cmds[0]  if test_cmds  else None)
    verified_run   = next((c for c in run_cmds   if c.get("verified")), None) or (run_cmds[0]   if run_cmds   else None)

    if verified_build: quickstart_lines.append(verified_build["cmd"])
    if verified_test:  quickstart_lines.append(verified_test["cmd"])
    if verified_run:   quickstart_lines.append(verified_run["cmd"])

    features = []
    for fw in inv.get("frameworks", [])[:5]:
        features.append({"NAME": fw, "DESCRIPTION": f"Built on {fw}."})
    if inv.get("datastores"):
        features.append({"NAME": "Storage", "DESCRIPTION": ", ".join(inv["datastores"]) + "."})

    gotchas = [
        {"TITLE": g.get("title",""), "DESCRIPTION": g.get("description",""),
         "SOURCE": g.get("source",""), "SOURCE_LABEL": g.get("source_label","")}
        for g in (purpose.get("gotchas") or [])[:6]
    ]

    dev_tasks = []
    for bucket in ("build", "test", "lint", "run"):
        for c in (cmds.get(bucket) or [])[:3]:
            dev_tasks.append({"CMD": c["cmd"], "DESC": c.get("desc") or bucket})

    return {
        "PROJECT_NAME": inv.get("project_name", ""),
        "TAGLINE": purpose.get("one_line_purpose", ""),
        "BADGES": [],
        "PURPOSE_PARAGRAPH": purpose.get("purpose_paragraph", ""),
        "USE_WHEN": "; ".join(purpose.get("use_when") or []) or "n/a",
        "USE_NOT_FOR": "; ".join(purpose.get("use_not_for") or []) or "n/a",
        "QUICKSTART_LANG": "sh",
        "QUICKSTART_BLOCK": "\n".join(quickstart_lines) if quickstart_lines else "# no build steps discovered",
        "QUICKSTART_EXPECT": "See build output; then run tests.",
        "FEATURES": features,
        "USAGE_EXAMPLES": [],
        "ARCHITECTURE_PARAGRAPH": f"Primary language(s): {languages}. Frameworks: {frameworks}.",
        "MERMAID_DIAGRAM": build_mermaid_diagram(inv),
        "REQUEST_TRACE": "See AGENTS.md for the annotated request trace.",
        "GOTCHAS": gotchas,
        "PREREQS": build_prereqs(inv),
        "DEV_LANG": "sh",
        "DEV_SETUP": "\n".join(quickstart_lines) if quickstart_lines else "# no setup discovered",
        "DEV_TASKS": dev_tasks,
        "LICENSE_NAME": (inv.get("license") or {}).get("name", "unlicensed"),
        "LICENSE_PATH": (inv.get("license") or {}).get("path", "LICENSE"),
    }


def build_agents_context(inv: dict, purpose: dict, pr_intel: dict, scope_plan: dict) -> dict:
    cmds = inv.get("commands") or {}
    pick = lambda bucket: (
        next((c["cmd"] for c in (cmds.get(bucket) or []) if c.get("verified")), None)
        or ((cmds.get(bucket) or [{}])[0].get("cmd", "") if cmds.get(bucket) else "")
    )
    test_cfg = inv.get("test_config") or {}
    style_cfg = inv.get("style_config") or {}

    return {
        "PROJECT_NAME": inv.get("project_name", ""),
        "ONE_LINE_PURPOSE": purpose.get("one_line_purpose", ""),
        "PURPOSE_EXPANDED": purpose.get("purpose_paragraph", ""),
        "LANGUAGES": ", ".join(l["name"] for l in inv.get("languages", []) if l.get("primary")),
        "FRAMEWORKS": ", ".join(inv.get("frameworks", [])) or "none",
        "ENTRYPOINTS": ", ".join(e["path"] for e in inv.get("entry_points", []) or []) or "none",
        "DATASTORES": ", ".join(inv.get("datastores", [])) or "none",
        "EXTERNAL_SERVICES": ", ".join(inv.get("external_services", [])) or "none",
        "ARCHITECTURE_NOTES": "",
        "REQUEST_TRACE": "",
        "DIRECTORY_MAP": "\n".join(f"{d['path']:<20}  {d.get('purpose','')}" for d in (inv.get("directory_map") or [])),
        "SHELL_LANG": "sh",
        "BUILD_CMD": pick("build"),
        "TEST_CMD": pick("test"),
        "LINT_CMD": pick("lint"),
        "RUN_CMD": pick("run"),
        "COMMON_TASKS": [
            {"CMD": c["cmd"], "DESC": c.get("desc") or ""} for c in (cmds.get("other") or [])[:6]
        ],
        "FORMATTER": style_cfg.get("formatter") or "none",
        "LINTER": style_cfg.get("linter") or "none",
        "IMPORT_ORDER": "follow linter defaults",
        "NAMING": "follow language conventions",
        "STYLE_NOTES": "",
        "TEST_FRAMEWORK": test_cfg.get("framework") or "none",
        "TEST_PATHS": ", ".join(test_cfg.get("paths") or []) or "n/a",
        "TEST_SINGLE_CMD": build_single_test_cmd(test_cfg),
        "COVERAGE_TARGET": test_cfg.get("coverage_target") or "not enforced",
        "FIXTURES": "",
        "TEST_NOTES": "",
        "SECRETS_LOCATION": "environment variables (see .env.example) — never commit",
        "REQUIRED_ENV": "",
        "AUTH_MODEL": "",
        "THREAT_NOTES": "",
        "SECURITY_DONOT": "commit secrets, log tokens, print request bodies containing PII",
        "COMMIT_STYLE": (pr_intel.get("commit_conventions") or {}).get("style", "freeform"),
        "BRANCH_NAMING": "feature/*, fix/*, chore/*",
        "REQUIRED_LABELS": ", ".join(l.get("name", "") for l in (pr_intel.get("labels") or [])[:8]) or "none",
        "CI_CHECKS": ", ".join(pr_intel.get("required_ci_checks") or []) or "none configured",
        "REVIEWER_NOTES": "",
        "BREAKING_CHANGES": [
            {"DATE": bc.get("date","")[:10], "TITLE": bc.get("title",""),
             "DESC": bc.get("description","")[:200], "NUM": bc.get("number",""),
             "URL": bc.get("url","")}
            for bc in (pr_intel.get("breaking_changes") or [])[:5]
        ],
        "GOTCHAS": [
            {"TITLE": g.get("title",""), "DESCRIPTION": g.get("description",""),
             "SOURCE": g.get("source",""), "SOURCE_LABEL": g.get("source_label","")}
            for g in (purpose.get("gotchas") or [])[:8]
        ],
        "DECISIONS": [],
        "SCOPED_AGENTS": bool((scope_plan or {}).get("scopes")),
        "PATHS": [
            {"PATH": s["path"] + "AGENTS.md", "DESC": s.get("one_liner","") or "scoped agent instructions"}
            for s in (scope_plan or {}).get("scopes", [])
        ],
    }


def build_scoped_context(scope: dict, inv: dict) -> dict:
    return {
        "SCOPE_PATH": scope["path"],
        "SCOPE_ONE_LINER": scope.get("one_liner", "") or "scoped subsystem",
        "OVERRIDES": [],
        "SHELL_LANG": "sh",
        "SCOPED_COMMANDS": "# see root AGENTS.md; add scope-specific commands here",
        "SCOPED_GOTCHAS": [],
    }


def build_prereqs(inv: dict) -> str:
    parts = []
    langs = [l["name"] for l in inv.get("languages", []) if l.get("primary")]
    parts += langs
    for m in inv.get("manifests", []):
        if m["kind"] == "package.json":
            parts.append("Node.js (see engines)")
        if m["kind"] == "Cargo.toml":
            parts.append("Rust toolchain (see rust-version)")
        if m["kind"] == "go.mod":
            gv = (m.get("fields") or {}).get("go_version")
            parts.append(f"Go {gv or 'latest'}")
    seen = set(); dedup = []
    for p in parts:
        if p and p not in seen:
            seen.add(p); dedup.append(p)
    return ", ".join(dedup) or "none"


def build_mermaid_diagram(inv: dict) -> str:
    entries = inv.get("entry_points") or []
    stores = inv.get("datastores") or []
    if not entries and not stores:
        return "graph LR\n  User --> App --> Store"
    lines = ["graph LR"]
    for e in entries[:3]:
        lines.append(f"  User --> {e['path'].replace('/', '_')}")
    for s in stores[:3]:
        lines.append(f"  App --> {s}")
    return "\n".join(lines)


def build_single_test_cmd(test_cfg: dict) -> str:
    fw = (test_cfg.get("framework") or "").lower()
    if "pytest" in fw:   return "pytest tests/test_x.py::test_name"
    if "jest" in fw:     return "npx jest path/to/test.spec.ts"
    if "vitest" in fw:   return "npx vitest path/to/test.spec.ts"
    if "cargo" in fw:    return "cargo test -p <crate> -- --exact test_name"
    if "go test" in fw:  return "go test ./pkg/foo -run TestName"
    return "see project docs"


# ---- Region-aware rendering entry -----------------------------------------

def render_and_merge(tmpl_path: Path, out_path: Path, ctx: dict, dry_run: bool) -> str:
    tmpl = tmpl_path.read_text()
    rendered = render_template(tmpl, ctx)
    existing = out_path.read_text() if out_path.exists() else ""
    merged = merge_managed(existing, rendered)
    if not dry_run:
        out_path.write_text(merged)
    return merged


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--style", choices=["thin", "verbose"], default="thin")
    ap.add_argument("--emit-claude-bridge", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skill-root", default=None,
                    help="Path to this skill's root (contains templates/). Auto-detected if omitted.")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    ctx_dir = root / ".readme-agents-doc"

    skill_root = Path(args.skill_root) if args.skill_root else Path(__file__).resolve().parent.parent
    tmpl_dir = skill_root / "templates"

    inv = json.loads((ctx_dir / "inventory.json").read_text()) if (ctx_dir / "inventory.json").exists() else {}
    purpose = json.loads((ctx_dir / "purpose.json").read_text()) if (ctx_dir / "purpose.json").exists() else {}
    pr_intel = {}
    if (ctx_dir / "pr-intel.json").exists():
        pr_intel = json.loads((ctx_dir / "pr-intel.json").read_text())
    scope_plan = {}
    if (ctx_dir / "scope-plan.json").exists():
        scope_plan = json.loads((ctx_dir / "scope-plan.json").read_text())

    # README.md
    readme_ctx = build_readme_context(inv, purpose, pr_intel)
    render_and_merge(tmpl_dir / "README.md.tmpl", root / "README.md", readme_ctx, args.dry_run)

    # AGENTS.md
    agents_tmpl = "AGENTS.md.tmpl" if args.style == "thin" else "AGENTS.md.verbose.tmpl"
    agents_ctx = build_agents_context(inv, purpose, pr_intel, scope_plan)
    render_and_merge(tmpl_dir / agents_tmpl, root / "AGENTS.md", agents_ctx, args.dry_run)

    # Scoped AGENTS.md
    for scope in (scope_plan.get("scopes") or []):
        scope_dir = root / scope["path"].rstrip("/")
        if not scope_dir.exists():
            continue
        s_ctx = build_scoped_context(scope, inv)
        render_and_merge(tmpl_dir / "scoped-AGENTS.md.tmpl", scope_dir / "AGENTS.md", s_ctx, args.dry_run)

    # CLAUDE.md bridge
    if args.emit_claude_bridge:
        claude_ctx = {"CLAUDE_EXTRAS": ""}
        render_and_merge(tmpl_dir / "CLAUDE.md.bridge.tmpl", root / "CLAUDE.md", claude_ctx, args.dry_run)

    print(f"[render] {'dry-run: ' if args.dry_run else ''}wrote README.md, AGENTS.md" +
          (", CLAUDE.md" if args.emit_claude_bridge else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
