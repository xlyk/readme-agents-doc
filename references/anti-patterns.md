# Anti-patterns

Patterns `verify.py` flags and why. Every entry here maps to at least one rubric ID.

## Prose anti-patterns

### Puffery (R10 → fail)

| Word/phrase | Why it's flagged | Better |
|---|---|---|
| *seamless* | signals nothing concrete | describe the specific reduction ("6 steps to 1") |
| *robust* | claim without evidence | cite the invariant or test |
| *cutting-edge* | dates instantly | describe the specific novelty |
| *best-in-class* | unverifiable | benchmark link |
| *revolutionary* | strong claim, no proof | describe the change |
| *delve* / *tapestry* / *ever-evolving landscape* | LLM tells | delete and rewrite |
| *at the forefront of* | filler | delete |
| *unleash* / *harness* / *elevate* / *unlock* | marketing verbs | describe what actually happens |

### LLM tells (R10 → fail)

| Pattern | Fix |
|---|---|
| "it's worth noting that …" | delete the frame, keep the content |
| "in conclusion, …" | delete; a strong final paragraph doesn't need a signpost |
| "this ensures that …" | describe the guarantee directly |
| "by leveraging …" | say what's actually used |
| "not only X, but Y" | "does X. Also Y." |
| "moreover / furthermore / additionally" | delete or use a period + new sentence |

### Weak Purpose paragraph (R2 → fail)

Symptoms:

- Starts with "A library for …" or "A tool for …"
- Lists features instead of explaining why the project exists
- No target reader identified
- No claim that could be tested against reality

Fix by re-running Phase 3 with `--re-interview` and forcing the 3-beat (Problem / Insight / Payoff) structure from `references/purpose-and-gotchas.md`.

## Structural anti-patterns

### Duplicated content between README and AGENTS (X1 → warn)

If the same 200-char block appears in both files, one is copying the other. Move the shared content to AGENTS.md and link from README to AGENTS.md.

### Missing Gotchas (R7, A9 → fail)

Both files require a Gotchas section. If Passes 1-3 produced zero candidates, the user must explicitly waive the check via `--allow-empty-gotchas` (not implemented yet — currently fails).

### AGENTS.md > 32 KiB (A10 → fail)

Codex hard cap. Fixes:

1. Switch template from verbose to thin
2. Move Directory Map and Decision Log to a `docs/` file linked from AGENTS
3. Break into scoped `AGENTS.md` files (see `nested-scoping.md`)

### Root file > 500 lines (A13 → warn)

Even under 32 KiB, a long file signals structural drift. Split.

### Zero verified commands (X4 → info; also A3 → fail)

If no build/test/lint/run command survives `verify_commands.py`, either:

- The commands are correct but their runners aren't installed in the current env — accept the warning
- The commands were fabricated (uncommon but possible when a legacy README was pre-populated) — fix by removing them from source manifests

## Diagram anti-patterns

- Mermaid diagram with > 12 nodes → reader can't parse; split or delete
- Mermaid diagram with no directional signal (`graph LR`/`TD`) — implies "all nodes are equal", usually wrong
- Diagram + no accompanying request trace → visualization without meaning; add the trace

## Command block anti-patterns

- Fenced block without language tag (` ``` ` alone) — no syntax highlighting; always tag with `sh`, `python`, `ts`, etc.
- Commands prefixed with `$` — makes copy-paste error-prone
- Commands that require `sudo` without saying why — trust-eroding; state the reason

## Managed-section anti-patterns

- Loose human prose placed *inside* a managed section (between its heading and the next `##`) → it is part of that section and gets replaced on re-run; give it its own heading
- Giving a human section the same heading the templates own (e.g. `## Gotchas`) → the skill will overwrite it; rename to something distinct to pin it
- Renaming a template heading between skill versions (e.g. old `## Overview` → new `## Why`) → the old heading stops matching and the new section is *appended*; delete the stale one

## Secret anti-patterns (X3 → fail with exit 3)

Basic pattern scan looks for:

- AWS keys (`AKIA…`)
- GitHub tokens (`ghp_…`, `github_pat_…`)
- OpenAI-style keys (`sk-…`)
- Slack tokens (`xox[baprs]-…`)
- PEM key blocks

If any match, the run fails immediately. Do not attempt to fix by removing only the token — the git history still has it. Rotate the secret.

## Interview anti-patterns

- Presenting all 10 questions at once — swamps the user; ask one at a time
- Accepting an interview answer that still contains puffery — re-prompt with the specific banned word
- Skipping required questions (one_liner, why_exists) — never do this; halt the pipeline instead

## Recon anti-patterns

- Full-file reads during Phase 2 — always Glob/Grep; full reads are only for manifests and LICENSE
- Trusting `README.md` claims about commands — always re-verify via `verify_commands.py`
- Assuming a Makefile target does what its name says — read the recipe body only when it must be surfaced

## Rendering anti-patterns

- Rewriting sections the templates don't own, or the title/intro preamble, on re-run — never
- Emitting a `README.md` with no `Gotchas` section because Passes 1-3 came up empty — halt with rubric error instead

## When to override the rubric

There's no supported "silence all warnings" flag by design. Individual overrides via env flags are planned; for now, the intended path is to fix the underlying issue rather than mute the check.
