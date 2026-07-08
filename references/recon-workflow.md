# Recon workflow — Phase 2

Recon is Glob/Grep-only. Never full-file reads except for manifest files, LICENSE, and top-level README/CHANGELOG. This constraint keeps cost low, output stable, and forces the skill to derive facts from *structure* rather than *summary*.

## Order of operations

1. `scripts/inventory.py` — languages, manifests, frameworks, entry points, CI, style config, directory map, monorepo detection, git remote.
2. `scripts/extract_commands.py` — pull build/test/lint/run commands from every manifest.
3. `scripts/verify_commands.py` — probe each command with `which` and `make -n` dry-run. Mark `verified: true` when runner is present.
4. `scripts/detect_scopes.py` — enumerate subdirectories that deserve their own scoped `AGENTS.md`.

Every step writes to `.readme-agents-doc/inventory.json` (or `scope-plan.json`) — never to source files.

## Discovery hierarchy — trust the top, verify the rest

```
Trust:   Manifests > CI config > entry-point paths > directory names > README claims > commit messages
Verify: `which <runner>` for every extracted command before advertising it
```

Manifests are ground truth for names, versions, and script targets. README claims are the least trusted signal — they drift as fast as the code. Never quote a command from an existing README without re-verifying its runner exists.

## What we do NOT do in recon

- **No full-file reads of source code.** If a specific paragraph of behavior needs confirming, defer to Phase 3 (Purpose & Gotchas) or Phase 4 (Extract & Verify) — those phases have targeted, scoped reads.
- **No unbounded ripgrep across the whole tree.** Only bounded pattern lists (see `stack-fingerprints.md`).
- **No LLM summarization of directories.** Directory purpose comes from name-based heuristics (`guess_dir_purpose` in `inventory.py`). If a name is ambiguous, leave the purpose blank rather than guess.

## Fast-path when RTK is on

`RTK_MODE=on` doesn't change what recon does — only how expensive it is. `scripts/run_cmd.sh` wraps every shell in `rtk` to compress the output before it hits the agent's context. Expect 60-90% savings on `git log`, `grep -R`, and ripgrep output.

## ast-grep integration

When `SG_MODE=on`, recon uses `scripts/sg_query.sh` to run three structural checks not achievable with regex:

1. Deprecation attribute/decorator search (`@deprecated`, `#[deprecated]`)
2. Public API surface — function/class declarations at module top level
3. Panic/unwrap/expect surfaces — Rust-only "reads-like-a-bug" scan

Full pattern list in `ast-grep-patterns.md`.

## Cache invalidation

`.readme-agents-doc/inventory.json` is regenerated on every skill run. To force a fresh recon, delete it. To pin one for CI, commit `.readme-agents-doc/inventory.json` and pass `--reuse-inventory` to downstream scripts (planned).

## Failure modes and recovery

| Symptom | Cause | Recovery |
|---|---|---|
| Empty `languages` array | Repo has no source under top-3 levels or all extensions unknown | Extend `LANG_EXTS` in `inventory.py` |
| `commands.build` empty | No manifest with a discoverable build script | Ask user in interview Phase 3, treat as "no build step" |
| `git_remote` empty | Not a git repo, or no `origin` remote | Skip Phase 3.5 entirely |
| Monorepo not detected but expected | Non-standard root (e.g. `subprojects/`) | Add to `MONOREPO_ROOTS` in `detect_scopes.py` |
| Manifest parse error | Malformed TOML/JSON in the repo | Log `parse_error` field; downstream renderers must tolerate empty fields |
