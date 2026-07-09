# Quality Rubric

The north-star document. `scripts/verify.py` reads this file and reports pass/fail per criterion. Every generated `README.md` and `AGENTS.md` must satisfy the criteria below.

## README.md rubric

| # | Criterion | Rule | Verifier check |
|---|---|---|---|
| R1 | **Why this exists** | One-paragraph problem statement, ≤ 60 words. States the problem the project solves. | Section present under `## Why this exists` or `## Overview`. Word count ≤ 60. |
| R2 | **Identity** | Title + one-line pitch in hero. Pitch ≤ 15 words. No puffery. | H1 present. First non-heading line ≤ 15 words. Pattern scan for puffery terms fails if found. |
| R3 | **Audience** | States who the project is *for* and, when useful, who it is *not for*. | Section or callout mentions "Built for", "For", "Not for". |
| R4 | **Quickstart** | Install + run in ≤ 5 commands. Every command verified via `--help`. | Fenced code block under `## Quickstart` with ≤ 5 commands. Each command tested. |
| R5 | **Usage example** | At least one working code snippet. | Fenced code block under `## Usage` or subsection thereof. |
| R6 | **Architecture at a glance** | One paragraph plus a Mermaid diagram (if project is non-trivial). | Section present. `mermaid` fenced block for projects with > 20 source files. |
| R7 | **Gotchas** | Non-obvious behaviors, footguns, or migration hazards. Cite sources when possible. | Section `## Gotchas` present. At least one bullet OR explicit "None yet — please report" note. |
| R8 | **Development** | Links to `AGENTS.md`. Does not duplicate its content. | Section links to `AGENTS.md`. Content overlap with AGENTS.md < 20% by line similarity. |
| R9 | **License & credits** | License name + attribution list. | Section present. License string matches `LICENSE` file if present. |
| R10 | **Prose quality** | No puffery, no LLM tells, active voice, positive form. | Grep against `assets/writing-clearly-and-concisely/signs-of-ai-writing.md` patterns. |

## AGENTS.md rubric

| # | Criterion | Rule | Verifier check |
|---|---|---|---|
| A1 | **Purpose (agent-facing)** | One paragraph, ≤ 40 words. Terser than README's Why. | First section after H1. Word count ≤ 40. |
| A2 | **Architecture pattern** | One line naming the pattern (monolith, monorepo, microservice, serverless, library). | Section present with pattern name. |
| A3 | **Build & test** | Verified commands with exact invocations. | Every command runs `--help` cleanly during verify. |
| A4 | **Code style** | Points at linter config path. No inline style rules. | Section references `.ruff.toml`, `.eslintrc`, `rustfmt.toml`, `.golangci.yml`, etc. Fails if it contains > 3 style rule bullets. |
| A5 | **Testing conventions** | How to run + naming pattern + location. | Section present with command + pattern. |
| A6 | **Security** | Env vars, secret handling, notable auth patterns. | Section present. If `.env.example` exists, all vars are documented. |
| A7 | **PR & commit conventions** | Format, branch strategy, commit convention. | Section present. Convention name matches PR-intel finding when available. |
| A8 | **Gotchas** | Non-obvious behaviors. Cite PR numbers when discovered from `gh`. | Section present. Every bullet either cites a source or is marked `[human-added]`. |
| A9 | **Size cap** | ≤ 32 KiB (Codex limit). | Byte count. |
| A10 | **Line budget** | Root file 100–200 lines. | Line count between 100 and 200 inclusive. |
| A11 | **Managed sections** | Every generated section is a distinct `##` heading; no HTML-comment markers. | Regex scan finds no `<!-- managed:` markers; managed headings present. |
| A12 | **Nested scoping** | Monorepos have per-subsystem `AGENTS.md`. | If > 1 subsystem detected in `inventory.json`, scoped files exist. |
| A13 | **Prose quality** | Same as R10. | Same grep. |

## Cross-file rubric

| # | Criterion | Rule | Verifier check |
|---|---|---|---|
| X1 | **No duplication** | README and AGENTS.md do not repeat content. | Line-similarity ratio < 20%. |
| X2 | **Consistent commands** | Build/test commands agree across README, AGENTS, and CI configs. | Command strings identical across files. |
| X3 | **No secrets** | No API keys, tokens, or credentials in any generated file. | Regex scan for common secret patterns (Secretlint-style). |
| X4 | **CLAUDE.md is a bridge** | If present, contains `@AGENTS.md` import and ≤ 20 non-import lines. | Line count + import presence. |
| X5 | **Sources cited** | Every gotcha from `pr-intel.json` links back to its PR URL. | Every bullet in Gotchas either has a `#NNN` PR ref, a file path, or `[human-added]`. |

## Severity tiers

Verifier exit codes:

- **0** — all criteria pass
- **1** — one or more warnings (e.g., missing Mermaid on a small project; missing R6 diagram on 10-file project). Docs written, warnings printed.
- **2** — one or more failures (missing required section, exceeded size cap, prose fails AI-pattern scan). Docs NOT written; user prompted to fix or override.
- **3** — secrets detected. Hard fail. Docs NOT written under any circumstance.

## How the rubric is applied at each phase

- **Phase 5 (render)**: templates are structured so R1–R9 and A1–A11 sections are always emitted as `##` headings (empty state uses "None yet" placeholders that pass the check)
- **Phase 6 (verify)**: full scan, produces per-criterion pass/warn/fail report
- **Drift mode**: verify runs against existing files without writing; report shows which criteria degraded since last run
