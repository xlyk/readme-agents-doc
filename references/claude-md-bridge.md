# CLAUDE.md bridge

When the skill is asked to emit a Claude Code config file (`--emit-claude-bridge`), it produces the minimal bridge below rather than duplicating AGENTS.md content.

## The rule

`CLAUDE.md` should be:

```markdown
# CLAUDE.md

@AGENTS.md
```

That's the whole required content. Claude Code resolves the `@AGENTS.md` reference at load time and treats AGENTS.md as inlined into CLAUDE.md. This keeps AGENTS.md as the single source of truth and avoids drift between the two files.

## When to add Claude-specific extras

Only when a note is genuinely Claude-only. Examples that qualify:

- Claude-specific tool preferences that differ from other agents' defaults
- Compilation shortcuts Claude tends to skip (e.g. "prefer `cargo check` over `cargo build`")
- Known Claude-specific failure modes and their workarounds

Examples that DO NOT qualify:

- General code style — belongs in AGENTS.md
- Test commands — belongs in AGENTS.md
- Repository conventions — belongs in AGENTS.md

Anything an editor-agent should know belongs in AGENTS.md. Only Claude-only guidance goes under the `## Claude-specific notes` heading.

## Template layout

```markdown
# CLAUDE.md

@AGENTS.md

## Claude-specific notes

{{CLAUDE_EXTRAS}}
```

The `# CLAUDE.md` + `@AGENTS.md` bridge is the preamble — written on first run and preserved thereafter. `## Claude-specific notes` is a managed section: the skill seeds it on first run, and on re-run your content under that heading is preserved (the skill only rewrites it when you pass `--reset-claude-extras`).

## Handling an existing CLAUDE.md

First run with an existing CLAUDE.md that doesn't import AGENTS.md:

1. Skill detects no `@AGENTS.md` reference
2. Prompts: "Convert to bridge (move existing content under `## Claude-specific notes`) / cancel"
3. On accept: moves existing content under the `## Claude-specific notes` heading and puts `# CLAUDE.md` + `@AGENTS.md` at the top

Re-runs treat the file as a bridge from then on.

## What about `.claude/settings.json` and other Claude-specific config?

Out of scope for this skill. Those files hold model + tool configuration, not project documentation. The skill only manages the Markdown files.

## Why not just symlink CLAUDE.md → AGENTS.md?

- Symlinks confuse Windows users
- Symlinks break shallow git clones on some tools
- The `@AGENTS.md` import syntax is Claude's official mechanism and is designed for exactly this use case
- The bridge file leaves room for legitimate Claude-only content that shouldn't live in AGENTS.md

## Verifying the bridge

`scripts/verify.py` checks rule X2:

- If `CLAUDE.md` exists, it must contain `@AGENTS.md` somewhere
- Warns otherwise (does not fail — some users may intentionally use CLAUDE.md as their canonical file)

## Interop with `.github/copilot-instructions.md`

Copilot reads `.github/copilot-instructions.md`. If the user opts into a Copilot bridge (future flag `--emit-copilot-bridge`), the skill will emit an equivalent one-line file:

```markdown
See [AGENTS.md](../AGENTS.md) for canonical repo guidance.
```

Copilot does not have a native `@`-import, so this is a plain link — not an inline resolution. Reviewers should still keep AGENTS.md as source of truth.
