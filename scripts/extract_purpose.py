#!/usr/bin/env python3
"""
extract_purpose.py — 3-pass purpose & gotchas discovery.

Pass 1 — existing signals: README intro, manifest description, gh repo view,
         CHANGELOG.md, recent commit subjects.
Pass 2 — structural signals: TODO/FIXME/HACK/XXX/WARNING comments, deprecation
         markers, panic/warn strings, feature flags, env-var guards. Uses
         ast-grep when SG_MODE=on, otherwise falls back to grep -RIn.
Pass 3 — targeted interview: only invoked when Passes 1-2 leave gaps.

Writes .readme-agents-doc/purpose.json following purpose.schema.json.

Env:
  RTK_MODE=on|off   whether to run rtk-compressed shells (currently informational)
  SG_MODE=on|off    whether ast-grep is available
  GH_MODE=on|off    whether gh CLI is available and authenticated

Usage:
  extract_purpose.py [--repo PATH] [--out PATH] [--skip-interview]

Exit codes:
  0 — purpose.json written, all required fields populated
  1 — purpose.json written but interview needed to complete (partial)
  2 — hard error
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# ---- Configuration ----------------------------------------------------------

GOTCHA_MARKERS = [
    r"\bTODO\b",
    r"\bFIXME\b",
    r"\bHACK\b",
    r"\bXXX\b",
    r"\bWARNING\b",
    r"\bWARN\b",
    r"\bDEPRECATED\b",
    r"\bDEPRECATE\b",
    r"\bDO NOT\b",
    r"\bBUG\b",
    r"@deprecated\b",
]

GOTCHA_PROSE_MARKERS = [
    r"\bgotcha\b",
    r"\bfootgun\b",
    r"\bwatch out\b",
    r"\bnote that\b",
    r"\bcaveat\b",
    r"\bbeware\b",
]

MANIFEST_DESC_KEYS = {
    "package.json": ["description"],
    "pyproject.toml": ["project.description", "tool.poetry.description"],
    "Cargo.toml": ["package.description"],
    "composer.json": ["description"],
    "setup.py": [],  # handled by regex fallback
}

SKIP_DIRS = {".git", "node_modules", "target", "dist", "build", ".venv", "venv",
             ".tox", "__pycache__", ".next", ".nuxt", "vendor", ".readme-agents-doc"}


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 30) -> tuple[int, str, str]:
    """Run a command, return (rc, stdout, stderr). Never raises on nonzero."""
    try:
        r = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
        return r.returncode, r.stdout, r.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return 127, "", str(e)


def has_tool(name: str) -> bool:
    return run(["which", name])[0] == 0


# ---- Pass 1: existing signals -----------------------------------------------

def pass1_readme_intro(root: Path) -> str | None:
    for candidate in ["README.md", "README.rst", "README.txt", "readme.md"]:
        p = root / candidate
        if p.exists():
            text = p.read_text(errors="replace")
            # Strip badge/img lines, take first non-heading paragraph.
            lines = [ln for ln in text.splitlines()
                     if ln.strip() and not ln.strip().startswith(("#", "!", "[!", "<img", "<p"))]
            if lines:
                # First 3 non-heading lines, joined.
                return " ".join(lines[:3]).strip()[:500]
    return None


def pass1_manifest_description(root: Path) -> tuple[str | None, str | None]:
    """Return (description, manifest_path)."""
    pj = root / "package.json"
    if pj.exists():
        try:
            data = json.loads(pj.read_text())
            if data.get("description"):
                return data["description"], "package.json"
        except json.JSONDecodeError:
            pass

    pt = root / "pyproject.toml"
    if pt.exists():
        text = pt.read_text(errors="replace")
        m = re.search(r'^\s*description\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if m:
            return m.group(1), "pyproject.toml"

    ct = root / "Cargo.toml"
    if ct.exists():
        text = ct.read_text(errors="replace")
        m = re.search(r'^\s*description\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if m:
            return m.group(1), "Cargo.toml"

    cj = root / "composer.json"
    if cj.exists():
        try:
            data = json.loads(cj.read_text())
            if data.get("description"):
                return data["description"], "composer.json"
        except json.JSONDecodeError:
            pass

    return None, None


def pass1_gh_repo_view(gh_mode: bool, root: Path) -> dict:
    if not gh_mode:
        return {}
    rc, out, _ = run(["gh", "repo", "view", "--json",
                      "description,homepageUrl,repositoryTopics,defaultBranchRef"], cwd=root)
    if rc != 0:
        return {}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {}


def pass1_changelog(root: Path) -> list[str]:
    for name in ["CHANGELOG.md", "CHANGELOG", "CHANGES.md", "HISTORY.md"]:
        p = root / name
        if p.exists():
            lines = p.read_text(errors="replace").splitlines()[:80]
            # Extract H2 headers as version-line hints.
            return [ln.strip() for ln in lines if re.match(r"^##\s+", ln)][:10]
    return []


def pass1_recent_commits(root: Path, limit: int = 20) -> list[str]:
    rc, out, _ = run(["git", "log", f"-{limit}", "--pretty=%s"], cwd=root)
    if rc != 0:
        return []
    return [ln for ln in out.splitlines() if ln.strip()]


# ---- Pass 2: structural signals ---------------------------------------------

def pass2_scan_markers(root: Path, sg_mode: bool) -> list[dict]:
    """Return list of {title, description, source, discovered_via, severity}."""
    findings: list[dict] = []

    # Combine into one alternation regex.
    marker_re = "|".join(GOTCHA_MARKERS + GOTCHA_PROSE_MARKERS)

    if has_tool("rg"):
        cmd = ["rg", "-n", "-S", "--no-heading",
               "--glob", "!**/{" + ",".join(sorted(SKIP_DIRS)) + "}/**",
               "-e", marker_re, "."]
        rc, out, _ = run(cmd, cwd=root, timeout=45)
    else:
        cmd = ["grep", "-RIn", "-E", marker_re, "."]
        rc, out, _ = run(cmd, cwd=root, timeout=60)

    if rc not in (0, 1):
        return findings

    seen = set()
    for line in out.splitlines()[:400]:  # cap
        m = re.match(r"^(?:\./)?([^:]+):(\d+):(.*)$", line)
        if not m:
            continue
        path, lineno, text = m.groups()
        text = text.strip()
        # Skip bare markers in generated files.
        if any(seg in path for seg in SKIP_DIRS):
            continue
        title = classify_marker(text)
        key = (title, text[:80])
        if key in seen:
            continue
        seen.add(key)
        findings.append({
            "title": title,
            "description": text[:240],
            "source": f"{path}:{lineno}",
            "source_label": f"{path}:{lineno}",
            "discovered_via": "comment",
            "severity": "info" if title in ("TODO", "note") else "warn",
        })

    # Deprecation markers via ast-grep when available.
    if sg_mode and has_tool("sg"):
        for lang, pattern in [
            ("python", "@deprecated"),
            ("js", "@deprecated"),
            ("rust", "#[deprecated]"),
        ]:
            rc, out, _ = run(["sg", "-p", pattern, "-l", lang, "--json"], cwd=root, timeout=20)
            if rc == 0 and out.strip():
                try:
                    for match in json.loads(out):
                        findings.append({
                            "title": "deprecated API",
                            "description": match.get("text", "").strip()[:240],
                            "source": f"{match.get('file','?')}:{match.get('range',{}).get('start',{}).get('line','?')}",
                            "source_label": match.get("file", "?"),
                            "discovered_via": "comment",
                            "severity": "warn",
                        })
                except (json.JSONDecodeError, TypeError):
                    pass

    return findings[:50]


def classify_marker(text: str) -> str:
    t = text.lower()
    if "fixme" in t: return "FIXME"
    if "hack" in t: return "HACK"
    if "xxx" in t: return "XXX"
    if "deprecated" in t: return "deprecated"
    if "warning" in t or "warn" in t: return "warning"
    if "footgun" in t: return "footgun"
    if "gotcha" in t: return "gotcha"
    if "watch out" in t: return "watch out"
    if "caveat" in t or "beware" in t: return "caveat"
    if "todo" in t: return "TODO"
    return "note"


# ---- Pass 3: interview (delegated) ------------------------------------------

def needs_interview(purpose: dict) -> list[str]:
    """Return list of missing/weak fields."""
    missing = []
    if not purpose.get("one_line_purpose") or len(purpose["one_line_purpose"]) < 15:
        missing.append("one_line_purpose")
    if not purpose.get("purpose_paragraph") or len(purpose["purpose_paragraph"]) < 60:
        missing.append("purpose_paragraph")
    if not purpose.get("use_when"):
        missing.append("use_when")
    if not purpose.get("use_not_for"):
        missing.append("use_not_for")
    if len(purpose.get("gotchas", [])) < 2:
        missing.append("gotchas")
    return missing


# ---- Main -------------------------------------------------------------------

def build_purpose_paragraph(readme_intro: str | None,
                            manifest_desc: str | None,
                            gh_desc: str | None,
                            commits: list[str]) -> tuple[str | None, str | None]:
    """Return (one_liner, paragraph). None when insufficient signal."""
    one_liner = None
    for src in (manifest_desc, gh_desc, readme_intro):
        if src and 15 < len(src.strip()) < 140:
            one_liner = src.strip().rstrip(".") + "."
            break
    if not one_liner and readme_intro:
        # Take first sentence.
        s = re.split(r"[.!?]\s", readme_intro.strip(), maxsplit=1)[0]
        if len(s) > 15:
            one_liner = (s.strip() + ".")[:140]

    paragraph = readme_intro if readme_intro and len(readme_intro) > 60 else None
    return one_liner, paragraph


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default=".readme-agents-doc/purpose.json")
    ap.add_argument("--skip-interview", action="store_true")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)

    sg_mode = os.environ.get("SG_MODE", "off") == "on"
    gh_mode = os.environ.get("GH_MODE", "off") == "on"

    # Pass 1
    readme_intro = pass1_readme_intro(root)
    manifest_desc, manifest_path = pass1_manifest_description(root)
    gh_info = pass1_gh_repo_view(gh_mode, root)
    changelog_h2s = pass1_changelog(root)
    recent_commits = pass1_recent_commits(root)

    one_liner, paragraph = build_purpose_paragraph(
        readme_intro, manifest_desc, gh_info.get("description"), recent_commits,
    )

    # Pass 2
    structural_findings = pass2_scan_markers(root, sg_mode)

    purpose = {
        "generated_at": dt.datetime.utcnow().isoformat() + "Z",
        "one_line_purpose": one_liner or "",
        "purpose_paragraph": paragraph or "",
        "use_when": [],
        "use_not_for": [],
        "audience": [],
        "differentiators": [],
        "gotchas": structural_findings,
        "pass_1_signals": {
            "readme_intro": readme_intro,
            "manifest_description": manifest_desc,
            "manifest_path": manifest_path,
            "gh_repo_view": gh_info,
            "changelog_h2s": changelog_h2s,
            "recent_commits": recent_commits,
        },
        "pass_2_signals": {
            "marker_hits": len(structural_findings),
            "sg_mode": sg_mode,
        },
        "interview_answers": [],
    }

    missing = needs_interview(purpose)
    out.write_text(json.dumps(purpose, indent=2))

    if missing and not args.skip_interview:
        print(f"[extract_purpose] partial; interview needed for: {', '.join(missing)}",
              file=sys.stderr)
        print(f"[extract_purpose] wrote {out}", file=sys.stderr)
        print(f"[extract_purpose] next: run scripts/interview.py --purpose {out}",
              file=sys.stderr)
        return 1

    print(f"[extract_purpose] wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
