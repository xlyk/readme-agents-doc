# Example outputs

Grounded samples of what the skill produces. Use these as reference targets when reviewing generated files.

## Example A — a small Python CLI

**Repo:** hypothetical `pipx-manifest` — one-command Python CLI installer.

### README.md (excerpt)

```markdown
# pipx-manifest

Ship a Python CLI as one file — no venvs, no ambiguity.

[![CI](https://img.shields.io/github/actions/workflow/status/acme/pipx-manifest/ci.yml)]() [![PyPI](https://img.shields.io/pypi/v/pipx-manifest)]()

## Why pipx-manifest

Distributing Python CLIs still requires users to guess-install the right Python version and dependency set. pipx-manifest treats a Python CLI as a signed, versioned artifact — one file, one command, one working install. First-time installs drop from six steps to one, and upgrade paths become deterministic.

**Use it when:** shipping an internal CLI to non-Python teammates; distributing a CLI without asking users to manage Python.

**Don't use it for:** libraries meant to be imported; CLIs that require a full compile toolchain at install time.

## Quickstart

```sh
pip install pipx-manifest
pmt build ./my-cli
pmt install ./my-cli.pmt
```

Expected: `my-cli --help` on your PATH within 5 seconds of `install`.

## Gotchas

- **Cold-start latency** — First `--help` after install triggers a one-time index rebuild (~3s). Subsequent invocations are instant.
- **PYTHONPATH pollution** — pmt honors `$PIPX_MANIFEST_ISOLATED=1` to hard-block ambient `PYTHONPATH`. Turn it on in CI.
- **Signed manifests only in v0.3+** — Older `.pmt` files load without signature checks; regenerate with `pmt sign` before shipping.
```

### AGENTS.md (excerpt, thin variant)

```markdown
# AGENTS.md — pipx-manifest

Ship a Python CLI as one file — no venvs, no ambiguity.

Agents working in this repo should read this file before touching code.

## Architecture at a glance

- **Language(s):** Python
- **Framework(s):** click, importlib.metadata
- **Entry point(s):** src/pipx_manifest/__main__.py
- **Data stores:** filesystem (~/.cache/pipx-manifest)
- **External services:** PyPI (read-only)

## Build, test, run

```sh
uv sync                       # build
pytest -q                     # tests
ruff check . && ruff format . # lint
python -m pipx_manifest       # local run
```

All commands above were verified via --help probe at generation time.

## Gotchas — read before editing

- **Manifest schema is frozen at v3** — Migrations live under `migrations/`; do not edit v1/v2 in place.
- **`--isolated` flag flips implementation, not surface** — Same CLI, different backend. Update both paths together.
- **CI matrix pins Python 3.10-3.13** — Add a new version by editing `.github/workflows/ci.yml` and `pyproject.toml`'s `python_requires` together.
```

## Example B — a Rust HTTP service

**Repo:** hypothetical `bandit-proxy` — WebSocket-first ingress proxy.

### AGENTS.md (excerpt, verbose variant)

```markdown
# AGENTS.md — bandit-proxy

A single-binary WebSocket-first ingress with per-connection budget enforcement.

bandit-proxy sits between clients and upstream fleets, translating messy WebSocket traffic into predictable per-connection quotas and per-tenant fair shares. It exists because most L4 proxies punt on WS fairness and most L7 proxies don't understand budgets.

## Architecture

- **Language(s):** Rust (edition 2021)
- **Framework(s):** tokio, axum, tower
- **Entry point(s):** src/main.rs (`bandit-proxy` binary)
- **Data stores:** in-memory LRU (per-tenant), Redis (shared budget)
- **External services:** Prometheus (metrics), Redis (state)

### Request trace

Client WS handshake → axum router (`/v1/ws`) → tenant resolver (JWT claim) → budget middleware (Redis GETSET) → upstream_pool (round-robin) → back-channel LRU on close.

### Directory map

```
src/          primary source
migrations/   Redis schema versioning (Lua)
tests/        integration tests
benches/      Criterion benchmarks
deploy/       Helm chart
docs/         extended docs
```

## Build, test, run

```sh
cargo build --release   # build
cargo test              # tests
cargo clippy -- -D warnings ; cargo fmt --check   # lint
cargo run -- --config config.toml                 # local run
```

## Gotchas — read before editing

- **Every code path touching `Budget::consume` must go through `MoveGuard`** — Missing this is the #1 P1 in this codebase. See [PR #412].
- **The Redis Lua scripts are versioned separately** — Deploy the Lua bump *before* the binary that expects the new version. Rollback order matters.
- **`--tenant-header` default changed in v0.4.0** — Was `X-Tenant-ID`, now `X-Client`. Any downstream service passing the old header breaks silently at v0.4+.
- **Bench harness needs `cargo bench --features bench-only`** — Otherwise the crate compiles but benches are empty binaries.

## PR conventions

- Commit style: conventional-commits
- Branch naming: feature/*, fix/*, hotfix/*
- Required labels: type/*, area/*
- Required CI checks: ci-test, ci-clippy, ci-fmt, ci-bench-smoke
- Reviewer expectations: at least one owner from CODEOWNERS; bench delta reported for perf PRs.
```

## Example C — CLAUDE.md bridge

```markdown
# CLAUDE.md

@AGENTS.md

## Claude-specific notes

- Prefer `cargo check` over `cargo build` for iteration — 5x faster on this workspace.
- The `MoveGuard` invariant (see AGENTS.md → Gotchas) is enforced by a compile-time trait bound. If Claude sees a "trait `MoveGuardCompatible` is not implemented" error, do not remove the bound.
```

## Example D — scoped AGENTS.md (monorepo package)

```markdown
# AGENTS.md — packages/cli/

Scope: `packages/cli/` — the user-facing command-line entry point.

Inherits from root AGENTS.md. Overrides only what differs.

## What's different here

- **Test framework** — this package uses `bun:test` (root uses `vitest`).
- **Entry point** — `bin/cli.ts` (not the workspace default `src/index.ts`).

## Local commands

```sh
bun test packages/cli
bun run --cwd packages/cli build
```

## Local gotchas

- **`--json` flag output must remain single-line NDJSON** — downstream scripts parse it that way; do not pretty-print.
```

## Anti-example — what fails the rubric

```markdown
# my-project

A robust, cutting-edge tool that seamlessly integrates with your workflow. In the ever-evolving landscape of software development, my-project helps you unlock the power of X. It is worth noting that this ensures optimal performance.

## Features
- Blazing-fast performance
- Enterprise-grade reliability
- AI-powered intelligence
```

This fails 6 different rubric rules (R2, R7, R10 for puffery + LLM tells, plus missing Quickstart/Gotchas/License). `verify.py` exits 2.
