#!/usr/bin/env python3
"""
verify.py — Phase 6: verify generated files against the quality rubric.

Checks (see references/quality-rubric.md for full IDs):

  README:
    R1 hero + tagline present
    R2 Why section present + non-empty
    R3 Quickstart present + at least one command
    R5 Usage present
    R6 Architecture present with mermaid
    R7 Gotchas present + ≥ 1 item
    R8 Development present + prereqs
    R9 License present
    R10 no puffery / no LLM tells

  AGENTS:
    A1  Purpose + one-line + expanded
    A3  Build/test/lint/run commands present
    A4  Style linter/formatter referenced
    A5  Testing framework + single-test command
    A6  Security/secrets guidance
    A7  PR conventions
    A9  Gotchas ≥ 1 item
    A10 size ≤ 32 KiB
    A13 root file 100-500 lines

  Cross:
    X1 no verbatim duplication between README and AGENTS (> 200 chars shared)
    X2 CLAUDE.md, if present, imports AGENTS.md via @AGENTS.md
    X3 no secrets (basic pattern scan)
    X4 all referenced commands verified against inventory (verified=true)

Exit codes:
  0 pass (may include info)
  1 warn — at least one warning, no failures
  2 fail — at least one failure
  3 secrets found (highest priority; always fail)

Usage:
  verify.py [--repo PATH] [--report PATH] [--strict]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---- Anti-pattern lists -----------------------------------------------------

PUFFERY = [
    r"\bseamless(?:ly)?\b", r"\brobust\b", r"\bcutting-edge\b",
    r"\bbest[- ]in[- ]class\b", r"\brevolutionary\b", r"\bdelve\b",
    r"\btapestry\b", r"\bin the ever-evolving landscape\b",
    r"\bat the forefront of\b", r"\bunleash\b", r"\bharness the power of\b",
    r"\belevate your\b", r"\bunlock the\b",
]

LLM_TELLS = [
    r"\bit's worth noting that\b",
    r"\bin conclusion,?\b",
    r"\bthis ensures that\b",
    r"\bby leveraging\b",
    r"\bnot (only )?\w+,?\s+but\s+\w+\b",  # "not X but Y" contrast (rough)
    r"\bmoreover,?\b",
    r"\bfurthermore,?\b",
    r"\badditionally,?\b",
    r"\bit is important to note\b",
]

SECRET_PATTERNS = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key ID"),
    (r"aws_secret_access_key\s*=\s*['\"]?[A-Za-z0-9/+=]{40}", "AWS secret access key"),
    (r"gh[pousr]_[A-Za-z0-9]{36,}", "GitHub token"),
    (r"github_pat_[A-Za-z0-9_]{80,}", "GitHub fine-grained PAT"),
    (r"sk-[A-Za-z0-9]{48}", "OpenAI-style API key"),
    (r"xox[baprs]-[0-9A-Za-z-]{10,48}", "Slack token"),
    (r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----", "private key block"),
]

# ---- Finding tracker --------------------------------------------------------

class Findings:
    def __init__(self):
        self.items: list[tuple[str, str, str]] = []   # (severity, rule_id, msg)

    def fail(self, rule_id: str, msg: str):
        self.items.append(("fail", rule_id, msg))

    def warn(self, rule_id: str, msg: str):
        self.items.append(("warn", rule_id, msg))

    def info(self, rule_id: str, msg: str):
        self.items.append(("info", rule_id, msg))

    def any(self, sev: str) -> bool:
        return any(i[0] == sev for i in self.items)

    def render(self) -> str:
        by = {"fail": [], "warn": [], "info": []}
        for sev, rid, msg in self.items:
            by[sev].append((rid, msg))
        out = []
        for sev in ("fail", "warn", "info"):
            for rid, msg in by[sev]:
                out.append(f"[{sev.upper()}] {rid}: {msg}")
        return "\n".join(out) or "no findings"


# ---- Helpers ----------------------------------------------------------------

def read_or_empty(p: Path) -> str:
    return p.read_text() if p.exists() else ""


def has_section(text: str, heading_regex: str) -> bool:
    return bool(re.search(rf"^#{{1,3}}\s+{heading_regex}", text, re.MULTILINE | re.IGNORECASE))


def section_body(text: str, heading_regex: str) -> str:
    m = re.search(
        rf"^#{{1,3}}\s+{heading_regex}\s*$(.*?)(?=^#{{1,3}}\s+|\Z)",
        text, re.MULTILINE | re.IGNORECASE | re.DOTALL,
    )
    return m.group(1).strip() if m else ""


def scan_secrets(text: str, findings: Findings, filename: str):
    for pat, label in SECRET_PATTERNS:
        for m in re.finditer(pat, text):
            findings.fail("X3", f"possible {label} in {filename}: {m.group(0)[:12]}…")


def scan_prose(text: str, findings: Findings, filename: str, rule_id: str = "R10"):
    for pat in PUFFERY:
        if re.search(pat, text, re.IGNORECASE):
            findings.fail(rule_id, f"puffery '{pat}' in {filename}")
    for pat in LLM_TELLS:
        if re.search(pat, text, re.IGNORECASE):
            findings.fail(rule_id, f"LLM tell '{pat}' in {filename}")


# ---- README checks ---------------------------------------------------------

def check_readme(text: str, inv: dict, findings: Findings):
    if not text.strip():
        findings.fail("R1", "README.md missing or empty")
        return

    # R1 hero
    if not re.search(r"^#\s+\S", text, re.MULTILINE):
        findings.fail("R1", "README missing H1")
    # R2 Why
    if not has_section(text, r"Why"):
        findings.fail("R2", "README missing 'Why' section")
    else:
        if len(section_body(text, r"Why")) < 60:
            findings.warn("R2", "'Why' section is thinner than 60 chars")
    # R3 Quickstart
    if not has_section(text, r"Quickstart"):
        findings.fail("R3", "README missing 'Quickstart' section")
    else:
        if "```" not in section_body(text, r"Quickstart"):
            findings.warn("R3", "Quickstart has no code block")
    # R5 Usage
    if not has_section(text, r"Usage"):
        findings.warn("R5", "README missing 'Usage' section")
    # R6 Architecture
    if not has_section(text, r"Architecture"):
        findings.warn("R6", "README missing 'Architecture' section")
    else:
        if "```mermaid" not in section_body(text, r"Architecture"):
            findings.info("R6", "no mermaid diagram in Architecture")
    # R7 Gotchas — CRITICAL
    if not has_section(text, r"Gotchas"):
        findings.fail("R7", "README missing 'Gotchas' section")
    else:
        body = section_body(text, r"Gotchas")
        if not re.search(r"^[-*]\s+", body, re.MULTILINE):
            findings.fail("R7", "Gotchas section has no bullet items")
    # R8 Development
    if not has_section(text, r"Development"):
        findings.warn("R8", "README missing 'Development' section")
    # R9 License
    if not has_section(text, r"License"):
        findings.warn("R9", "README missing 'License' section")

    # R10 prose
    scan_prose(text, findings, "README.md")
    # X3 secrets
    scan_secrets(text, findings, "README.md")


# ---- AGENTS.md checks ------------------------------------------------------

def check_agents(text: str, inv: dict, pr_intel: dict, findings: Findings):
    if not text.strip():
        findings.fail("A1", "AGENTS.md missing or empty")
        return

    # A1 Purpose
    if not re.search(r"^#\s+AGENTS", text, re.MULTILINE):
        findings.warn("A1", "AGENTS.md missing top-level H1 with 'AGENTS'")
    # A3 Build/Test/Lint/Run
    if not has_section(text, r"Build.*test.*run|Build.*Test|Build, test"):
        findings.fail("A3", "AGENTS.md missing Build/test/run section")
    # A4 Style
    if not has_section(text, r"Code style|Style"):
        findings.warn("A4", "AGENTS.md missing Style section")
    # A5 Testing
    if not has_section(text, r"Testing"):
        findings.warn("A5", "AGENTS.md missing Testing section")
    # A6 Security
    if not has_section(text, r"Security"):
        findings.warn("A6", "AGENTS.md missing Security section")
    # A7 PR conventions
    if not has_section(text, r"PR conventions"):
        findings.warn("A7", "AGENTS.md missing PR conventions section")
    # A9 Gotchas — CRITICAL
    if not has_section(text, r"Gotchas"):
        findings.fail("A9", "AGENTS.md missing Gotchas section")
    else:
        body = section_body(text, r"Gotchas")
        if not re.search(r"^[-*]\s+", body, re.MULTILINE):
            findings.warn("A9", "AGENTS.md Gotchas section has no bullet items")
    # A10 size cap
    size = len(text.encode("utf-8"))
    if size > 32 * 1024:
        findings.fail("A10", f"AGENTS.md is {size} bytes (> 32 KiB Codex cap)")
    elif size > 24 * 1024:
        findings.warn("A10", f"AGENTS.md is {size} bytes (approaching 32 KiB cap)")
    # A13 line count guideline
    lines = text.count("\n") + 1
    if lines < 40:
        findings.info("A13", f"AGENTS.md is only {lines} lines — consider verbose template")
    if lines > 500:
        findings.warn("A13", f"AGENTS.md is {lines} lines — consider splitting into scoped files")

    # Prose
    scan_prose(text, findings, "AGENTS.md")
    # Secrets
    scan_secrets(text, findings, "AGENTS.md")


# ---- Cross-file checks -----------------------------------------------------

def check_cross(readme: str, agents: str, claude: str, inv: dict, findings: Findings):
    # X1 duplication — find largest shared substring by simple 200-char window
    if readme and agents:
        for i in range(0, max(0, len(readme) - 200), 200):
            chunk = readme[i:i+200].strip()
            if len(chunk) > 180 and chunk in agents:
                findings.warn("X1", "shared ≥200-char block between README.md and AGENTS.md")
                break

    # X2 CLAUDE.md bridge
    if claude and "@AGENTS.md" not in claude:
        findings.warn("X2", "CLAUDE.md present but doesn't import AGENTS.md via @AGENTS.md")

    # X4 command verification
    unverified = []
    for bucket, cmds in (inv.get("commands") or {}).items():
        for c in cmds or []:
            if c.get("cmd") and c["cmd"] in readme + agents and not c.get("verified"):
                unverified.append(c["cmd"])
    if unverified:
        findings.info("X4", f"{len(unverified)} referenced command(s) unverified: {', '.join(unverified[:5])}")


# ---- Main -------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--report", default=".readme-agents-doc/verify-report.md")
    ap.add_argument("--strict", action="store_true", help="treat warn as fail")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    ctx = root / ".readme-agents-doc"

    inv = json.loads((ctx / "inventory.json").read_text()) if (ctx / "inventory.json").exists() else {}
    pr_intel = json.loads((ctx / "pr-intel.json").read_text()) if (ctx / "pr-intel.json").exists() else {}

    readme = read_or_empty(root / "README.md")
    agents = read_or_empty(root / "AGENTS.md")
    claude = read_or_empty(root / "CLAUDE.md")

    findings = Findings()
    check_readme(readme, inv, findings)
    check_agents(agents, inv, pr_intel, findings)
    check_cross(readme, agents, claude, inv, findings)

    report = "# readme-agents-doc verify report\n\n" + findings.render() + "\n"
    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = root / report_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report)

    print(findings.render(), file=sys.stderr)
    print(f"[verify] report → {report_path}", file=sys.stderr)

    # Exit code
    if any("X3" == item[1] for item in findings.items if item[0] == "fail"):
        return 3
    if findings.any("fail"):
        return 2
    if args.strict and findings.any("warn"):
        return 2
    if findings.any("warn"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
