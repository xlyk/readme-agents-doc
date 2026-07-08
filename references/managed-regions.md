# Managed regions

The mechanism that lets this skill re-run without eating human edits.

## Marker syntax

```
<!-- managed:readme-agents-doc:section=NAME:BEGIN -->
...content...
<!-- managed:readme-agents-doc:section=NAME:END -->
```

- `NAME` is a section identifier, uppercase snake case (e.g. `HERO`, `PURPOSE`, `GOTCHAS`)
- Both markers must be on their own lines
- Content between markers is agent-owned; content outside markers is human-owned

## Idempotence contract

The render engine (`scripts/render.py`) obeys three rules:

1. **First run, no markers present:** Write the file fresh with markers.
2. **Re-run, markers present:** Replace only content between existing markers. Preserve everything outside verbatim.
3. **Re-run, new sections added to template:** Append the new sections at end-of-file (still wrapped in markers).

## Section names used by this skill

**README.md:**

- `HERO`
- `WHY`
- `QUICKSTART`
- `FEATURES`
- `USAGE`
- `ARCHITECTURE`
- `GOTCHAS`
- `DEVELOPMENT`
- `LICENSE`

**AGENTS.md (thin + verbose):**

- `PURPOSE`
- `ARCHITECTURE`
- `BUILD_TEST`
- `STYLE`
- `TESTING`
- `SECURITY`
- `PR_CONVENTIONS`
- `GOTCHAS`
- `SCOPED`
- `DECISIONS` (verbose only)

**Scoped AGENTS.md:**

- `SCOPED_HEADER`
- `SCOPED_OVERRIDES`
- `SCOPED_COMMANDS`
- `SCOPED_GOTCHAS`

**CLAUDE.md bridge:**

- `CLAUDE_BRIDGE` (contains only `@AGENTS.md`)
- `CLAUDE_EXTRAS`

## Pinning a section against overwrites

To lock a section — say your team wrote a bespoke `WHY` paragraph and doesn't want the skill to touch it — **delete the BEGIN/END markers around that section**. The skill treats unmarked content as human-owned and never modifies it.

To resume regeneration, re-insert the markers around the section body.

## Preserving user prose during first-run adoption

First-time users often have an existing README with hand-written prose. The skill:

1. Detects no managed markers exist.
2. Prompts: "Append with markers (recommended) / replace whole file / cancel".
3. If "append with markers": wraps the existing content in a single `<!-- managed:...LEGACY:BEGIN -->` … `END` pair *before* inserting new sections. This effectively pins the human prose.
4. Persists choice to `.readme-agents-doc/config.json`.

## Diff-safe re-runs

Since only regions between markers change:

- `git diff` after a re-run only shows managed-region deltas
- Merge conflicts are localized to the sections the skill regenerated
- Reviewers can eyeball the diff without wading through unchanged text

## Debugging marker drift

Sometimes a marker gets mangled (e.g. by a formatter that eats HTML comments). Symptoms:

- One BEGIN marker with no END → skill treats *the rest of the file* as managed and overwrites it
- Mismatched section name between BEGIN and END → skill fails silently, leaves file untouched

Fix: run `scripts/verify.py --strict`; it flags orphan markers with warning `M1`.

## Format stability

The marker format is versioned by literal string: `readme-agents-doc:section=`. If the format ever changes, the version bump comes with a migration script; existing markers remain readable.
