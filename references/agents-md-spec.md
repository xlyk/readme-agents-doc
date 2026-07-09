# AGENTS.md spec

This skill treats `AGENTS.md` as the canonical agent-facing file. `README.md` is human-facing; `CLAUDE.md` is a thin `@AGENTS.md` bridge. Every editor-agent workflow (Codex, Cursor, Aider, Continue, Sweep, Cline, and Claude Code via CLAUDE.md → AGENTS.md) reads from this one file.

## Format at a glance

- Plain Markdown, UTF-8, LF line endings
- Root-relative repo file: `AGENTS.md`
- Scoped variants live at `<subsystem>/AGENTS.md` — inherit + override
- Hard size ceiling: **32 KiB** (Codex constraint)
- Preferred length: **100-200 lines** (thin) or **100-500 lines** (verbose)

## Required sections

Ordered as the templates render them.

### 1. Purpose

- Top-level H1 including "AGENTS" (e.g., `# AGENTS.md — my-project`)
- One-sentence purpose from `purpose.one_line_purpose`
- Optional: expanded 2-4 sentence description

### 2. Architecture at a glance

Bullet list of hard facts:

- Language(s), Framework(s), Entry point(s), Data stores, External services

Verbose variant adds a Directory Map (top-2 levels) and a Request Trace.

### 3. Build, test, run

- One fenced code block, one command per role (build / test / lint / run)
- Every command must be verified by `verify_commands.py` (marked `verified: true` in inventory)

### 4. Code style

- Formatter, Linter, plus 1-3 conventions

### 5. Testing

- Framework
- Test path(s)
- **Single-test invocation** — critical for agents to iterate fast
- Coverage target (if enforced)

### 6. Security & secrets

- Where secrets live
- Required env vars
- Auth model
- Explicit "do not" list

### 7. PR conventions

- Commit message style (from PR intel)
- Branch naming
- Required labels
- Required CI checks (from PR intel branch-protection query)
- Reviewer expectations

### 8. Gotchas

- Required. Same shape as README Gotchas, but **more entries and more detail** — agents need edge cases.

## Verbose-only sections

Included by `templates/AGENTS.md.verbose.tmpl`:

- **Recent breaking changes** — populated from PR intel
- **Design decisions worth knowing** — captured via interview only
- **Directory map** — top-2 levels
- **Request trace** — one paragraph

## Nested scoping

Monorepos should carry per-subsystem `AGENTS.md` files. Rules:

- Nested files inherit root AGENTS.md
- Only override fields that genuinely differ
- Keep nested files ≤ 60 lines
- Root AGENTS.md's `Scoped AGENTS.md files` section links to all children

See [`nested-scoping.md`](./nested-scoping.md).

## Do-not-do checklist

- **Do not** duplicate README content verbatim. Link from README to AGENTS instead.
- **Do not** include full API reference. Link to `docs/` or generated docs.
- **Do not** exceed 32 KiB. Split into scoped files or move detail to `docs/`.
- **Do not** include secrets or paths to secret files. Reference `.env.example` and stop.
- **Do not** include user-facing marketing prose. AGENTS.md is for agents and contributors.

## Managed sections

Every section this template produces is a level-2 Markdown heading (`## …`).
On re-run the skill replaces the body under each heading it owns and leaves the
rest of the file untouched. To pin a section against overwrites, rename its
heading to one the templates don't own — the skill only manages its own
headings and treats everything else as human-owned. See
`references/managed-regions.md`.

## Compatibility notes

| Agent | Reads |
|---|---|
| Codex (OpenAI) | `AGENTS.md` (up to 32 KiB) at repo root and in each opened directory |
| Cursor | `.cursorrules` and any `AGENTS.md` explicitly referenced |
| Aider | `AGENTS.md`, `CONVENTIONS.md`, `README.md` in context by default |
| Continue.dev | any Markdown file added to context |
| Sweep / Cline | `AGENTS.md`, `README.md` |
| Claude Code | `CLAUDE.md` (which imports `AGENTS.md` via `@AGENTS.md`) |
| GitHub Copilot | `.github/copilot-instructions.md` — this skill can emit a bridge file that links to `AGENTS.md` |

## Success criteria

- Rubric IDs A1, A3, A9 pass (Purpose, Build/test/run, Gotchas)
- Size ≤ 32 KiB
- Every referenced command exists on `$PATH` or resolves via `make -n`
- No secrets pattern hits from `verify.py`
- Prose passes `signs-of-ai-writing.md` scan
