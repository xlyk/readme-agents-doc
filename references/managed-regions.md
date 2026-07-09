# Managed sections

The mechanism that lets this skill re-run without eating human edits. Sections
are anchored by their **Markdown heading** — there are no HTML-comment markers.

## How it works

Every section the templates emit is a level-2 heading (`## …`). The rendered
template defines the set of *managed* headings. On a re-run, `scripts/render.py`
(`merge_managed`) walks the existing file and:

- **Replaces** the body of each managed heading it finds, in place.
- **Preserves** verbatim any heading the templates do not own (your own prose).
- **Appends** managed headings that are missing from the file, in template order.
- **Keeps** the preamble — the title (`# …`) and any intro before the first
  `##` — from the existing file. The preamble is human-owned after first write.

Heading matching is case- and trailing-punctuation-insensitive (`## Gotchas`,
`## gotchas`, and `## Gotchas:` all match). Headings inside fenced code blocks
(```` ``` ```` / `~~~`) are ignored, so a `#` comment in a shell snippet never
looks like a section boundary.

## The one contract for humans

**Keep your own prose under its own `##` heading**, and don't give it a name the
templates use (see the list below). Loose prose placed *inside* a managed
section — between its heading and the next `##` — is part of that section and
will be replaced on the next run. If you want to keep it, give it a heading.

## Section headings owned by this skill

**README.md:** `Why <project>`, `Quickstart`, `Features`, `Usage`,
`Architecture`, `Gotchas`, `Development`, `License`. (The hero — title +
tagline — is the preamble, written once and preserved thereafter.)

**AGENTS.md (thin + verbose):** `Architecture at a glance` / `Architecture`,
`Build, test, run`, `Code style`, `Testing`, `Security & secrets`,
`PR conventions`, `Gotchas`, `Scoped AGENTS.md files`, and
`Design decisions worth knowing` (verbose only). (The purpose line is preamble.)

**Scoped AGENTS.md:** `What's different here`, `Local commands`, `Local gotchas`.

**CLAUDE.md bridge:** `Claude-specific notes`. (The `# CLAUDE.md` + `@AGENTS.md`
bridge itself is preamble, written once.)

## Pinning a section against overwrites

To lock a section — say you rewrote the `Why` paragraph and don't want the skill
to touch it — **rename its heading** to something the templates don't own (e.g.
`## Why it exists`). The skill only manages headings its templates emit; anything
else is preserved. Rename it back to resume regeneration.

## Preserving user prose during first-run adoption

First-time users often have an existing README with hand-written prose. The skill:

1. Detects that none of the managed headings are present.
2. Prompts: "Merge managed sections in (recommended) / replace whole file / cancel".
3. On merge: existing sections are preserved and the skill's sections are appended
   (or replaced where a heading already matches). Give bespoke prose its own
   heading so a managed heading never collides with it.
4. Persists the choice to `.readme-agents-doc/config.json`.

## Diff-safe re-runs

Because only managed section bodies change:

- `git diff` after a re-run shows just the regenerated sections.
- Merge conflicts stay localized to the sections the skill rewrote.
- Reviewers can eyeball the diff without wading through unchanged text.

## Format stability

Matching is by normalized heading text. If a template's heading text changes
between skill versions, the old heading stops matching and the new one is
appended — so heading renames in templates ship with a migration note.
