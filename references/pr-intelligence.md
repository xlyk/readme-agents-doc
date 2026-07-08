# PR intelligence — Phase 3.5

The signal buried in merged PRs, review threads, and label taxonomies is
extraordinary for a doc-generator: it captures *what actually changed and why*
rather than *what the code looks like right now*. `scripts/gh_intel.sh` mines
this signal in 8 sub-passes and writes `.readme-agents-doc/pr-intel.json`.

## Prerequisites

- `gh` CLI installed and authenticated (`gh auth status` returns 0)
- `GH_MODE=on` in `.readme-agents-doc/config.json`
- Repo has a GitHub remote

If any prerequisite fails, the entire phase is skipped and downstream renderers behave as if PR intel returned zero results.

## The 8 sub-passes

### 3.5a — Repo metadata baseline

```sh
gh repo view --json 'name,owner,description,defaultBranchRef,repositoryTopics,createdAt,pushedAt,stargazerCount,licenseInfo'
```

Feeds: hero badges, one-line purpose candidates, audience hints (via topics), license section.

### 3.5b — Recent merged PRs

```sh
gh pr list --state merged --limit 30 --search "merged:>=$SINCE_DATE" \
  --json 'number,title,url,mergedAt,author,labels,body'
```

Default lookback: 90 days. Feeds: purpose-evolution timeline, gotcha candidates from PR bodies.

### 3.5c — Breaking changes

```sh
gh pr list --state merged --limit 15 \
  --search 'label:"breaking-change" OR label:breaking OR label:major merged:>=$SINCE_DATE' \
  --json 'number,title,url,mergedAt,body'
```

Feeds: verbose AGENTS.md "Recent breaking changes" section; interview candidate gotchas.

### 3.5d — Review-thread gotchas

For the 5 most recent merged PRs:

```sh
gh pr view $N --json reviews,reviewThreads,comments,url
```

Then grep every comment body against:

```
gotcha | footgun | watch out | note that | beware | caveat | do not | don't | breaks
```

Keeps hits between 20-400 chars. Feeds: the interview's pre-populated `gotchas_top` candidates.

### 3.5e — Label taxonomy

```sh
gh label list --limit 60 --json 'name,description,color'
```

Convention detection:
- `type/*` prefix → issue-type taxonomy
- `area/*` prefix → subsystem taxonomy
- `breaking-change` / `major` / `semver:major` → breaking-change convention
- `good-first-issue` / `help-wanted` → contributor-onboarding surface

Feeds: PR conventions section of AGENTS.md.

### 3.5f — Commit convention detection

Sample the last 30 commit subjects and classify:

| Style | Regex hint |
|---|---|
| Conventional Commits | `^(feat|fix|chore|docs|test|refactor|build|ci|perf|revert|style)(\(.+\))?!?:` |
| Gitmoji | `^:[a-z_]+:` |
| Jira-prefixed | `^\[[A-Z]+-[0-9]+\]` |
| Freeform | none of the above |

Feeds: PR conventions section, interview candidate.

### 3.5g — Required CI checks

```sh
gh api "repos/{owner}/{repo}/branches/$DEFAULT_BRANCH/protection"
```

Extract `required_status_checks.contexts`. May 404 for non-admins — that's expected; the field falls back to empty.

Feeds: AGENTS.md CI section. If empty, the doc says "no required checks configured" instead of fabricating.

### 3.5h — Release cadence

```sh
gh release view --json tagName,publishedAt
gh release list --limit 100 --json publishedAt   # count last-year
```

Feeds: README badges (latest version), verbose AGENTS.md maturity note.

## Rate-limit hygiene

`gh` uses the authenticated user's GitHub token. Default rate is 5,000 requests/hour — the 8 sub-passes make at most ~20 API calls, so limits are irrelevant on interactive runs. Skip 3.5d when running in CI to save quota; set `PR_LOOKBACK_DAYS=30` for tighter lookbacks.

## Privacy note

`pr-intel.json` may contain PR review quotes. Since PR data is already public (for public repos) or private (for private repos, requiring auth), no additional privacy exposure is created. Do not commit `pr-intel.json` for private repos — `.readme-agents-doc/` should be in `.gitignore`.

## When it saves the most work

- Multi-contributor projects with active review culture
- Repos where PR titles use Conventional Commits (highest signal-to-noise)
- Projects with disciplined label taxonomies (`type/*`, `area/*`)

## When it saves the least work

- Single-committer repos with terse PRs
- Projects that squash-merge without preserving the PR body
- Very young repos with < 10 merged PRs

In both low-signal cases the pipeline still runs and simply produces a mostly-empty `pr-intel.json`.
