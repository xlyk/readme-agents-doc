# Prose standards — bridge to the nested writing skill

Every prose section this skill generates — README hero, Why paragraph, Feature descriptions, Gotcha descriptions, AGENTS purpose, Architecture blurb — must pass the rules in the nested skill at [`assets/writing-clearly-and-concisely/`](../assets/writing-clearly-and-concisely/).

## When to load what

**Always load before any prose write:**

- [`assets/writing-clearly-and-concisely/SKILL.md`](../assets/writing-clearly-and-concisely/SKILL.md) — the entry point. Read it before starting Phase 5.

**Load these when applicable:**

| Situation | Reference file |
|---|---|
| Any generated prose | [`signs-of-ai-writing.md`](../assets/writing-clearly-and-concisely/signs-of-ai-writing.md) — full detection catalog |
| Sentence-level rules | [`elements-of-style/02-elementary-rules-of-usage.md`](../assets/writing-clearly-and-concisely/elements-of-style/02-elementary-rules-of-usage.md) |
| Paragraph-level structure | [`elements-of-style/03-elementary-principles-of-composition.md`](../assets/writing-clearly-and-concisely/elements-of-style/03-elementary-principles-of-composition.md) |
| Word-choice pitfalls | [`elements-of-style/05-words-and-expressions-commonly-misused.md`](../assets/writing-clearly-and-concisely/elements-of-style/05-words-and-expressions-commonly-misused.md) |

## Non-negotiables

These are enforced by `scripts/verify.py`; violations fail the run.

1. **No puffery.** Ban words: *seamless, robust, cutting-edge, best-in-class, revolutionary, delve, tapestry, in the ever-evolving landscape, at the forefront of, unleash, harness the power of, elevate, unlock*.
2. **No LLM tells.** No em-dash-heavy contrast constructions (*not X, but Y*), no *it's worth noting that*, no *in conclusion*, no *this ensures that*, no *by leveraging*.
3. **Active voice by default.** Passive only when the object matters more than the actor.
4. **Concrete over abstract.** Prefer named tools, exact numbers, verified commands.
5. **Sentence length variance.** Mix short and long. Avoid strings of identical-length sentences.
6. **One idea per sentence.** Split compound sentences that carry multiple claims.

## Render-time hook

`scripts/render.py` treats every filled-in prose field as a candidate for revision:

1. Fill the template placeholder.
2. Run the resulting paragraph through the anti-pattern regex list from `signs-of-ai-writing.md` (embedded in `scripts/verify.py`).
3. If any match, rewrite in place before writing to disk.

## Verify-time hook

`scripts/verify.py` re-scans the final files. Findings become one of three severities:

- **fail** — banned word or LLM tell present → exit 2
- **warn** — sentence length variance too low or one-idea rule violated → exit 1
- **info** — style suggestion → logged only

See [`quality-rubric.md`](./quality-rubric.md) for the full R1–R10 / A1–A13 mapping.

## Licensing

The nested skill is MIT-licensed with one CC BY-SA 4.0 file. Full attribution at
[`assets/writing-clearly-and-concisely/LICENSES/ATTRIBUTION.md`](../assets/writing-clearly-and-concisely/LICENSES/ATTRIBUTION.md).
