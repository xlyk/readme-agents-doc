# Interview questions — the full bank

`scripts/interview.py` picks from this list only the questions whose answer isn't already known from Passes 1-2 or PR intel. Order matters: identity → audience → limits → surprises → conventions.

## How to run an interview

1. `scripts/extract_purpose.py` produces a partial `purpose.json` and returns exit code 1.
2. `scripts/interview.py --plan --purpose .readme-agents-doc/purpose.json --pr-intel .readme-agents-doc/pr-intel.json --out .readme-agents-doc/interview-plan.json`.
3. Agent presents the plan to the user (one question at a time, with pre-populated candidates).
4. Agent collects answers into a JSON array on stdin.
5. `scripts/interview.py --apply --purpose .readme-agents-doc/purpose.json < answers.json` merges results.

## Question bank

For each question below: `id` is the interview-plan key, `purpose` is the target field in `purpose.json`, `required` marks blocking questions.

### 1. `one_liner` — required

**Prompt:** In one sentence (≤ 140 chars), what does this project do that a similar project doesn't?

**Skip when:** `one_line_purpose` ≥ 15 chars.
**Candidates from Pass 1:** manifest description, gh description, README intro.

### 2. `why_exists` — required

**Prompt:** Why did this project need to exist? (2-4 sentences — problem, insight, payoff)

**Skip when:** `purpose_paragraph` ≥ 60 chars.
**Candidates from Pass 1:** first paragraph of existing README.

### 3. `use_when` — required

**Prompt:** Name 2-3 situations where a user should reach for this project.

**Skip when:** `use_when` list non-empty.

### 4. `use_not_for` — required

**Prompt:** Name 1-2 situations where this project is the wrong tool.

**Skip when:** `use_not_for` list non-empty.

### 5. `audience` — optional

**Prompt:** Who is the primary user? (developer / operator / researcher / end-user / agent)

**Skip when:** `audience` list non-empty.

### 6. `differentiators` — optional

**Prompt:** Name 1-3 things that set this project apart from obvious alternatives.

**Skip when:** `differentiators` list non-empty.

### 7. `gotchas_top` — required

**Prompt:** Name the 1-3 gotchas a new contributor is most likely to trip on. Candidates from code/PRs are pre-populated below — confirm, edit, or replace.

**Skip when:** `gotchas` ≥ 3 items.
**Candidates:** Pass-2 marker findings + PR review-thread quotes + breaking-change titles.

### 8. `architecture_note` — optional

**Prompt:** In one sentence, describe the request/data path end-to-end. (e.g. "browser → CDN → edge worker → API → Postgres → response")

**Skip when:** never auto-skipped; user can decline.

### 9. `security` — optional

**Prompt:** Any auth/secrets/threat-model notes an agent must respect? (env vars, secret file locations, do-not-touch surfaces)

**Skip when:** never auto-skipped; user can decline.

### 10. `pr_conventions` — optional

**Prompt:** Any PR/commit/branch conventions? (Commit format, required labels, reviewer expectations)

**Skip when:** never auto-skipped; user can decline.
**Candidates from Phase 3.5:** detected commit style, label taxonomy, required CI checks.

## Guidance for the presenting agent

- Present **one question at a time**, not the whole plan at once.
- **Always show candidate answers** with numbered options: "1. use this / 2. edit this / 3. type fresh / 4. skip".
- **Never invent gotchas.** Only capture what the user confirms.
- **Reject purpose paragraphs that fail prose standards** (see `prose-standards.md`) and re-prompt.
- **Time-box the whole interview to 5 questions max** in first-time runs — the user can add more later.

## When to bail early

If the user answers "I don't know" or "skip" to `one_liner` or `why_exists`, halt the pipeline. Do not generate a README without those two fields — the alternative is inventing them.
