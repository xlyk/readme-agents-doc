# Purpose & Gotchas — the deliverable-critical fields

The two fields that most often determine whether a README/AGENTS is useful:

1. **Purpose** — why this project exists, in one line and one paragraph.
2. **Gotchas** — the surprises that trip up first-time users and new contributors.

Both are **required** in every generated file. Missing either fails the rubric (R2, R7, A1, A9 in [`quality-rubric.md`](./quality-rubric.md)).

## The 3-pass discovery model

Each pass narrows the gap. The interview only runs when Passes 1-2 leave holes.

### Pass 1 — existing signals

Cheap, deterministic, offline. In order of trust:

| Source | Signal | Strength |
|---|---|---|
| `package.json` / `pyproject.toml` / `Cargo.toml` — `description` field | one-line purpose candidate | high |
| `README.md` first non-heading paragraph | purpose-paragraph candidate | high |
| `gh repo view --json description,repositoryTopics` | one-liner + audience | high (when available) |
| `CHANGELOG.md` H2 headings | purpose-drift signal | medium |
| `git log -20 --pretty=%s` | recent focus, feature evolution | medium |
| Existing badges | maturity, CI, coverage, publish targets | low but useful |

`scripts/extract_purpose.py` runs all of these. It never overwrites human prose — only fills holes.

### Pass 2 — structural signals

Detected via ripgrep (fast) or ast-grep (structural). Every match becomes a gotcha candidate.

**Comment markers to grep:**

- `TODO`, `FIXME`, `HACK`, `XXX`, `WARNING`, `WARN`, `BUG`
- `DEPRECATED`, `@deprecated`, `#[deprecated]`
- Prose markers: *gotcha*, *footgun*, *watch out*, *note that*, *caveat*, *beware*, *do not*

**Structural markers (ast-grep only, when `SG_MODE=on`):**

- Python: `@deprecated` decorator, `warnings.warn(` calls, `raise NotImplementedError`
- JS/TS: `@deprecated` JSDoc, `console.warn(` calls, `throw new Error(` at file scope
- Rust: `#[deprecated]` attribute, `panic!(` calls, `unimplemented!()`

**Env-var guards** — often carry gotchas:

- `if os.environ.get("X"):` — flags user must set
- `process.env.NODE_ENV === "production"` — mode-conditional behavior
- `#[cfg(feature = "X")]` — Cargo features that change behavior

**Version pins** — often carry gotchas:

- Peer-dep ranges (`react ">=17 <19"`)
- `python_requires` boundaries in `setup.py`
- `edition = "2021"` / `rust-version` fields

Cap results at ~50 candidates to avoid drowning the interview.

### Pass 3 — targeted interview

Only runs when Passes 1-2 fail to populate required fields. Fields are considered populated when:

| Field | Sufficient? |
|---|---|
| `one_line_purpose` | ≥ 15 chars, ≤ 140 chars |
| `purpose_paragraph` | ≥ 60 chars |
| `use_when` | ≥ 1 item |
| `use_not_for` | ≥ 1 item |
| `gotchas` | ≥ 3 items |

The interview presents pre-populated candidates from Pass 1 + Pass 2 + PR intel (Phase 3.5). The user picks one, rewrites one, or provides fresh input.

Interview questions live in [`interview-questions.md`](./interview-questions.md).

## Anti-patterns for the Purpose paragraph

- **Description-shaped** — "A library for X." → too thin. Instead, say what problem it solves.
- **Feature-shaped** — "Has fast startup, plugins, and TypeScript support." → features aren't purpose.
- **Marketing-shaped** — "The best solution for enterprise-grade X." → drop puffery, cite proof.
- **AI-shaped** — Any of the LLM tells in `signs-of-ai-writing.md`. Fails verify.

**Good purpose paragraph shape (3 beats):**

1. *Problem* — the pain a specific reader has today.
2. *Insight* — the specific bet this project takes that others don't.
3. *Payoff* — what changes when they use it.

Example (Python packaging tool):

> Distributing Python CLIs still requires users to guess-install the right Python
> version and dependency set. `pipx-manifest` treats a Python CLI as a signed,
> versioned artifact — one file, one command, one working install. First-time
> installs drop from six steps to one, and upgrade paths become deterministic.

## Anti-patterns for Gotchas

Bad gotchas describe the code. Good gotchas describe the *behavior that surprises a user*.

- **Bad:** "The retry loop uses exponential backoff." (implementation detail; not a gotcha)
- **Good:** "First request after a cold start can take 8-12s while the model warms; downstream callers must set a ≥ 15s timeout."

Every gotcha should answer: *what breaks or looks broken if you don't know this?*

## Merging Passes 1-2 with PR intelligence

Phase 3.5 (`scripts/gh_intel.sh`) writes a `pr-intel.json` file with:

- `breaking_changes[]` — pre-populated gotcha candidates
- `review_gotchas[]` — quoted PR review comments matching gotcha/note/watch-out/footgun
- `commit_conventions` — feeds `pr_conventions` interview candidates
- `required_ci_checks` — feeds `pr_conventions` interview candidates
- `labels[]` — feeds `pr_conventions` interview candidates

`scripts/interview.py` reads `pr-intel.json` alongside `purpose.json` and pre-fills the `gotchas_top` and `pr_conventions` questions with candidates the user only needs to confirm.

## Success criteria

Before Phase 5 begins:

- [ ] `purpose.json` exists and validates against `templates/purpose.schema.json`
- [ ] `one_line_purpose` present and passes prose standards
- [ ] `purpose_paragraph` present and passes prose standards
- [ ] `use_when` ≥ 2 items
- [ ] `use_not_for` ≥ 1 item
- [ ] `gotchas` ≥ 3 items (or user explicitly waived)
