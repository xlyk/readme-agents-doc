#!/usr/bin/env python3
"""
interview.py — Pass-3 targeted interview.

Loads existing purpose.json + optional pr-intel.json, computes which fields are
still missing/weak, and emits an ordered interview plan (JSON) that the agent
uses to ask the user only what remains. When --apply is passed with answers on
stdin (JSON), merges answers back into purpose.json.

Two modes:

  1. `interview.py --plan --purpose PATH [--pr-intel PATH] --out PLAN.json`
     Emits a plan of questions with pre-populated candidate answers.

  2. `interview.py --apply --purpose PATH < answers.json`
     Reads answers array, merges into purpose.json fields.

Answers stdin schema:
  [{"question_id": "...", "answer": "..."}, ...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


QUESTION_BANK = [
    {
        "id": "one_liner",
        "prompt": "In one sentence (≤ 140 chars), what does this project do that a similar project doesn't?",
        "purpose": "one_line_purpose",
        "skip_when": {"one_line_purpose": "non_empty_min_15"},
        "required": True,
    },
    {
        "id": "why_exists",
        "prompt": "Why did this project need to exist? (2-4 sentences — problem, gap, insight)",
        "purpose": "purpose_paragraph",
        "skip_when": {"purpose_paragraph": "non_empty_min_60"},
        "required": True,
    },
    {
        "id": "use_when",
        "prompt": "Name 2-3 situations where a user should reach for this project.",
        "purpose": "use_when",
        "skip_when": {"use_when": "non_empty_list"},
        "required": True,
    },
    {
        "id": "use_not_for",
        "prompt": "Name 1-2 situations where this project is the wrong tool.",
        "purpose": "use_not_for",
        "skip_when": {"use_not_for": "non_empty_list"},
        "required": True,
    },
    {
        "id": "audience",
        "prompt": "Who is the primary user? (developer / operator / researcher / end-user / agent)",
        "purpose": "audience",
        "skip_when": {"audience": "non_empty_list"},
        "required": False,
    },
    {
        "id": "differentiators",
        "prompt": "Name 1-3 things that set this project apart from obvious alternatives.",
        "purpose": "differentiators",
        "skip_when": {"differentiators": "non_empty_list"},
        "required": False,
    },
    {
        "id": "gotchas_top",
        "prompt": "Name the 1-3 gotchas a new contributor is most likely to trip on. Candidates from code/PRs are pre-populated below — confirm or replace.",
        "purpose": "gotchas",
        "skip_when": {"gotchas": "min_len_3"},
        "required": True,
    },
    {
        "id": "architecture_note",
        "prompt": "In one sentence, describe the request/data path end-to-end.",
        "purpose": "architecture_note",
        "skip_when": {},
        "required": False,
    },
    {
        "id": "security",
        "prompt": "Any auth/secrets/threat-model notes an agent must respect?",
        "purpose": "security",
        "skip_when": {},
        "required": False,
    },
    {
        "id": "pr_conventions",
        "prompt": "Any PR/commit/branch conventions? (Commit format, required labels, reviewer expectations)",
        "purpose": "pr_conventions",
        "skip_when": {},
        "required": False,
    },
]


def field_has(purpose: dict, field: str, rule: str) -> bool:
    """Check whether the skip rule is satisfied."""
    val = purpose.get(field)
    if rule.startswith("non_empty_min_"):
        try:
            n = int(rule.split("_")[-1])
        except ValueError:
            n = 1
        return bool(val) and isinstance(val, str) and len(val.strip()) >= n
    if rule == "non_empty_list":
        return isinstance(val, list) and len(val) > 0
    if rule.startswith("min_len_"):
        try:
            n = int(rule.split("_")[-1])
        except ValueError:
            n = 1
        return isinstance(val, list) and len(val) >= n
    return False


def gather_gotcha_candidates(purpose: dict, pr_intel: dict) -> list[str]:
    candidates: list[str] = []
    for g in purpose.get("gotchas", [])[:6]:
        t = g.get("title", "")
        d = g.get("description", "")
        if t or d:
            candidates.append(f"[{t}] {d}"[:200])
    for r in pr_intel.get("review_gotchas", [])[:6]:
        q = r.get("quote", "")
        if q:
            candidates.append(f"[PR review] {q[:180]}")
    for bc in pr_intel.get("breaking_changes", [])[:4]:
        candidates.append(f"[breaking #{bc.get('number','?')}] {bc.get('title','')}"[:200])
    return candidates[:8]


def build_plan(purpose: dict, pr_intel: dict) -> list[dict]:
    plan: list[dict] = []
    for q in QUESTION_BANK:
        # Determine skip.
        skip = False
        for field, rule in q.get("skip_when", {}).items():
            if field_has(purpose, field, rule):
                skip = True
                break
        if skip:
            continue

        candidates: list[str] = []
        if q["id"] == "one_liner":
            for src in (
                purpose.get("pass_1_signals", {}).get("manifest_description"),
                purpose.get("pass_1_signals", {}).get("gh_repo_view", {}).get("description"),
                purpose.get("pass_1_signals", {}).get("readme_intro"),
            ):
                if src and 15 < len(src) < 140:
                    candidates.append(src)
        elif q["id"] == "why_exists":
            intro = purpose.get("pass_1_signals", {}).get("readme_intro")
            if intro:
                candidates.append(intro)
        elif q["id"] == "gotchas_top":
            candidates = gather_gotcha_candidates(purpose, pr_intel)
        elif q["id"] == "pr_conventions":
            style = pr_intel.get("commit_conventions", {}).get("style")
            labels = [l.get("name") for l in pr_intel.get("labels", [])[:8]]
            checks = pr_intel.get("required_ci_checks", [])
            bits = []
            if style: bits.append(f"commit style: {style}")
            if labels: bits.append("labels: " + ", ".join(labels))
            if checks: bits.append("CI: " + ", ".join(checks))
            if bits:
                candidates.append(" | ".join(bits))

        plan.append({
            "id": q["id"],
            "prompt": q["prompt"],
            "purpose": q["purpose"],
            "required": q.get("required", False),
            "candidate_answers": candidates,
        })
    return plan


def apply_answers(purpose_path: Path, answers: list[dict]) -> None:
    purpose = json.loads(purpose_path.read_text())
    field_map = {q["id"]: q["purpose"] for q in QUESTION_BANK}
    purpose.setdefault("interview_answers", [])
    for a in answers:
        qid = a.get("question_id")
        ans = a.get("answer")
        if not qid or ans is None:
            continue
        purpose["interview_answers"].append({"question_id": qid, "answer": ans})
        field = field_map.get(qid)
        if not field:
            continue
        if field in ("one_line_purpose", "purpose_paragraph"):
            purpose[field] = ans if isinstance(ans, str) else str(ans)
        elif field == "gotchas":
            # Accept a list of strings; append as info-severity gotchas.
            items = ans if isinstance(ans, list) else [s.strip() for s in str(ans).split("\n") if s.strip()]
            for it in items:
                purpose.setdefault("gotchas", []).append({
                    "title": it.split("—")[0].strip()[:60] if "—" in it else it[:60],
                    "description": it,
                    "severity": "warn",
                    "discovered_via": "interview",
                })
        elif field in ("use_when", "use_not_for", "audience", "differentiators"):
            items = ans if isinstance(ans, list) else [s.strip() for s in str(ans).split("\n") if s.strip()]
            purpose[field] = items
        else:
            purpose[field] = ans
    purpose_path.write_text(json.dumps(purpose, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--purpose", required=True)
    ap.add_argument("--pr-intel", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    purpose_path = Path(args.purpose)
    if not purpose_path.exists():
        print(f"[interview] purpose file not found: {purpose_path}", file=sys.stderr)
        return 2

    if args.plan:
        purpose = json.loads(purpose_path.read_text())
        pr_intel = {}
        if args.pr_intel and Path(args.pr_intel).exists():
            pr_intel = json.loads(Path(args.pr_intel).read_text())
        plan = build_plan(purpose, pr_intel)
        payload = json.dumps({"questions": plan}, indent=2)
        if args.out:
            Path(args.out).write_text(payload)
            print(f"[interview] plan → {args.out}", file=sys.stderr)
        else:
            print(payload)
        return 0

    if args.apply:
        try:
            data = json.load(sys.stdin)
        except json.JSONDecodeError as e:
            print(f"[interview] invalid answers JSON on stdin: {e}", file=sys.stderr)
            return 2
        answers = data if isinstance(data, list) else data.get("answers", [])
        apply_answers(purpose_path, answers)
        print(f"[interview] applied {len(answers)} answers", file=sys.stderr)
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
