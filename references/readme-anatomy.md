# README anatomy

The 9 sections `templates/README.md.tmpl` renders, in order, and what each must accomplish. Skipping a section without justification fails the rubric.

## 1. Hero

**Purpose:** In three seconds, the reader knows the project's name, what it is, and what to look at first.

- Project name (H1)
- Tagline — one line ≤ 90 chars derived from `purpose.one_line_purpose`
- Badges — CI status, latest version, license, package badge

**Bad tagline:** "A powerful library for X." (puffery, vague)
**Good tagline:** "Ship a Python CLI as one file — no venvs, no ambiguity."

## 2. Why

**Purpose:** The "why does this exist" paragraph. This is the section the rubric weights heaviest (R2).

Structure (3 beats):

1. *Problem* — what a specific reader is stuck with today.
2. *Insight* — the bet this project takes that the alternatives don't.
3. *Payoff* — what changes after they adopt it.

Also include:

- **Use it when:** 2-3 concrete situations.
- **Don't use it for:** 1-2 places it's the wrong tool.

Explicit "don't use it for" is unusual and buys enormous reader trust.

## 3. Quickstart

**Purpose:** From clone to first successful run in one code block.

- Language-tagged fenced code block
- Every command was verified by `scripts/verify_commands.py`
- Expected result line ("Expected: server listening on http://localhost:3000")

**Anti-pattern:** listing 5 setup steps but no "you should see X" verification.

## 4. Features

**Purpose:** Skim-fast list of what this project does. Bullet + one sentence each.

- 3-7 bullets, no more
- Bold the feature name, not the description
- Concrete over abstract: "SQLite storage" beats "flexible storage backend"

## 5. Usage

**Purpose:** The 2-3 most common ways a user actually uses this.

Each subsection:

- H3 title matching a use case, not a feature ("Serve HTTP requests" ≠ "Server module")
- Code block
- One-line note about what's happening

If the project has no runtime usage (it's a lib), replace this section with an "API" quickstart.

## 6. Architecture

**Purpose:** Give the reader a mental model in 60 seconds.

- One paragraph — language(s), framework(s), storage
- One Mermaid diagram (`graph LR`), 3-7 nodes max
- One traced request path: "browser → CDN → worker → API → Postgres"

The trace is worth more than the diagram — it grounds the reader in *how a single interaction flows*.

## 7. Gotchas

**Purpose:** The 3-6 things that trip up new users, in bullet form.

- Bold the gotcha name
- One sentence describing the surprise
- Link to the source (PR, file:line, changelog) when possible

**Bad gotcha:** "Uses async." (not a gotcha — that's a feature description)
**Good gotcha:** "The first request after a cold start can take 8-12s while the model warms; downstream callers must set a ≥15s timeout."

This section is one of two required by rubric R7 to fail-out on absence.

## 8. Development

**Purpose:** Everything the reader needs to run tests locally.

- Prerequisites line (language versions, external services)
- Setup code block (idempotent)
- Common tasks list (build/test/lint/run)
- Link forward to `AGENTS.md` for deeper agent/contributor workflow

## 9. License

**Purpose:** Give SPDX name + link. That's it.

## What does not belong in README

- Full API reference — put in `docs/` or generated docs
- Roadmap — put in a `ROADMAP.md` or link to a project board
- Long philosophical prose — the Why section already ate the philosophy budget
- Duplicate of AGENTS.md content — CLAUDE.md-style @-imports and links suffice

## Length target

100-180 lines. Anything over 250 lines is a sign the reader will bounce. If the project truly needs more, split by:

- README → user-facing (this template)
- AGENTS.md → contributor-facing
- docs/ → deep reference
