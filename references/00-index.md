# References Index

Map of which reference to load at each decision point. Load only what you need — every file listed here is standalone and independently useful.

## Load in every run

- `quality-rubric.md` — the north star; every generator and verifier reads this
- `prose-standards.md` — loads nested writing skill before any prose is drafted

## Load by phase

### Phase 0 — Preflight
- `rtk-integration.md` — if user is deciding whether to install RTK
- `ast-grep-patterns.md` — if user is deciding whether to install ast-grep
- `pr-intelligence.md` — if user is deciding whether to install gh

### Phase 1 — Audit
- `managed-regions.md` — heading-anchored sections and the idempotent update algorithm

### Phase 2 — Recon
- `recon-workflow.md` — the 4-phase inventory pass
- `stack-fingerprints.md` — language and framework detection heuristics
- `command-recipes.md` — copy-pasteable shell commands (raw + RTK-wrapped)
- `ast-grep-patterns.md` — per-language sg pattern library (if SG_MODE=on)

### Phase 3 — Purpose & Gotchas
- `purpose-and-gotchas.md` — the 3-pass discovery algorithm
- `interview-questions.md` — exact wording + when-to-ask logic

### Phase 3.5 — PR Intelligence
- `pr-intelligence.md` — full gh workflow (8 sub-passes)
- `gh-query-recipes.md` — copy-pasteable gh queries with RTK-wrapped variants

### Phase 5 — Generate
- `readme-anatomy.md` — 9-section balanced structure
- `agents-md-spec.md` — converged section order, size cap, nested scoping
- `nested-scoping.md` — monorepo per-subsystem file placement
- `claude-md-bridge.md` — `@AGENTS.md` import specification
- `example-outputs.md` — 4 worked examples (Python API, Go CLI, TS monorepo, Rust lib)

### Phase 6 — Verify
- `quality-rubric.md` — pass/warn/fail criteria (again)
- `anti-patterns.md` — consolidated do-nots

## By concept

- **Purpose and gotchas** → `purpose-and-gotchas.md`, `interview-questions.md`, `pr-intelligence.md`
- **Idempotence** → `managed-regions.md`
- **Prose quality** → `prose-standards.md` → `assets/writing-clearly-and-concisely/`
- **Monorepo** → `nested-scoping.md`
- **CI integration** → `pr-intelligence.md`, `command-recipes.md`
