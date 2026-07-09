# Nested scoping — per-subsystem AGENTS.md

Monorepos should carry one `AGENTS.md` at the root plus one per subsystem that genuinely differs. `scripts/detect_scopes.py` decides which subdirectories qualify.

## Qualification rules

A subdirectory qualifies for its own `AGENTS.md` when it satisfies ≥ 2 of these, at least one of which must be the "manifest" or "monorepo-root" reason:

1. **Has its own manifest** — `package.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, `setup.py`, `composer.json`, `pom.xml`, `build.gradle`
2. **Sits under a monorepo root** — `packages/`, `apps/`, `services/`, `libs/`, `crates/`, `modules/`, `cmd/`
3. **Has its own README.md**
4. **Contains ≥ 20 source files**

## Inheritance model

Scoped `AGENTS.md` files inherit from the root. They should:

- Restate their **scope path** and **one-line purpose** at the top
- List **only fields that differ** from the root (`OVERRIDES` section)
- Include local commands if the parent's commands don't work in this dir
- Include local gotchas that don't apply repo-wide

Scoped files should be short — 30-60 lines is a good target. If a scoped file grows past ~100 lines, promote its content up to the root or split further.

## Root AGENTS.md's role

The root file lists all scoped children in a `SCOPED` section:

```markdown
## Scoped AGENTS.md files

- [`packages/cli/AGENTS.md`](packages/cli/AGENTS.md) — the user-facing command-line entry point
- [`packages/server/AGENTS.md`](packages/server/AGENTS.md) — HTTP + WebSocket server
- [`packages/shared/AGENTS.md`](packages/shared/AGENTS.md) — shared types and utilities
```

This section is populated automatically from `scope-plan.json`.

## What NOT to put in a scoped file

- Repo-wide security/auth notes — those live at root
- License information — root only
- Anything already true at root and inherited — don't restate

## Discovery for editing agents

Editing agents (Codex, Cursor, Aider, Claude Code) load AGENTS.md files from:

1. Repo root
2. The directory of every file they open

This makes scoping powerful: opening `packages/cli/bin/cli.ts` pulls both the root AGENTS.md and `packages/cli/AGENTS.md`. Agents should treat the scoped file as overriding root on any conflicting field.

## Migration path for existing repos

If a repo already has ad-hoc `packages/*/README.md` files but no `AGENTS.md`:

1. Run the skill at repo root — it creates `AGENTS.md` at root and scoped files under `packages/*/`
2. Existing per-package `README.md` content stays intact (any heading the templates don't own is preserved)
3. First-time run merges the skill's sections in alongside the existing per-package README content if the user opts in

## When NOT to scope

- Small repos (< 50 files) — one root AGENTS.md is enough
- Monorepos where every package uses identical conventions — root file plus a note "all packages follow the same rules" is enough
- Single-language repos where "packages" is just a naming convention — no need to duplicate

## Debugging scope detection

Force a re-scan:

```sh
rm .readme-agents-doc/scope-plan.json
scripts/detect_scopes.py --repo .
cat .readme-agents-doc/scope-plan.json
```

If a subdirectory you expected to be scoped isn't listed, check:

- Does it have a manifest? (Add `pyproject.toml` if it should)
- Is its parent one of the recognized monorepo roots? (Add to `MONOREPO_ROOTS` in `detect_scopes.py` if using non-standard layout)
- Does it have ≥ 20 files? (Some very small subsystems intentionally won't qualify.)

## Field-level inheritance

Not every AGENTS field must be overridden. Guidance:

| Field | Override in scoped file? |
|---|---|
| Purpose | Yes if the subsystem has its own reason to exist |
| Build/test/run | Yes if different runner or path |
| Style / Testing framework | Yes if the subsystem uses different tools |
| Security | Rarely — usually root-level policy |
| PR conventions | Rarely — usually repo-wide |
| Gotchas | Yes for subsystem-specific surprises |
