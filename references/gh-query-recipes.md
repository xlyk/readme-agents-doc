# gh CLI query recipes

Compact, machine-parseable `gh` invocations. Every recipe here selects the smallest useful field set to keep context load minimal.

## Repo baseline

```sh
gh repo view --json \
  'name,owner,description,defaultBranchRef,repositoryTopics,createdAt,pushedAt,stargazerCount,licenseInfo,homepageUrl'
```

## Latest PRs

```sh
# Last 30 merged
gh pr list --state merged --limit 30 \
  --json 'number,title,url,mergedAt,author,labels,body'

# Merged since a date
SINCE=$(date -v-90d +%F 2>/dev/null || date -d '90 days ago' +%F)
gh pr list --state merged --limit 30 --search "merged:>=$SINCE" \
  --json 'number,title,url,mergedAt,author,labels'

# By label
gh pr list --state merged --limit 15 \
  --search 'label:"breaking-change" merged:>=2024-01-01' \
  --json 'number,title,url'
```

## Per-PR review threads

```sh
gh pr view $N --json 'title,body,url,labels,reviews,reviewThreads,comments'
```

Notes:

- `reviews` = PR-level reviews (approve/changes-requested/comment)
- `reviewThreads` = inline threaded discussions on diff hunks
- `comments` = PR conversation-tab comments (not on diff)

## Labels

```sh
gh label list --limit 100 --json 'name,description,color'

# Just names
gh label list --limit 100 --json 'name' -q '.[].name'
```

## Branch protection & required checks

```sh
DEFAULT_BRANCH=$(gh repo view --json defaultBranchRef -q '.defaultBranchRef.name')
gh api "repos/{owner}/{repo}/branches/$DEFAULT_BRANCH/protection"

# Just the required check names
gh api "repos/{owner}/{repo}/branches/$DEFAULT_BRANCH/protection" \
  -q '.required_status_checks.contexts[]?'
```

## Releases

```sh
# Latest
gh release view --json 'tagName,publishedAt,name'

# Count in last year
gh release list --limit 100 --json 'publishedAt' \
  | jq '[.[] | select(.publishedAt > (now - 31536000 | todate))] | length'
```

## Files, contributors, commits

```sh
# Top contributors (proxy for maintainer surface)
gh api "repos/{owner}/{repo}/contributors" --paginate \
  --jq '.[] | {login, contributions}' | head -10

# Recent commits
gh api "repos/{owner}/{repo}/commits" --jq '.[] | {sha: .sha[0:7], msg: .commit.message}' \
  | head -20

# Recently modified files (proxy for hot areas)
gh api "repos/{owner}/{repo}/stats/participation" >/dev/null 2>&1  # touch stats
gh api "repos/{owner}/{repo}/commits?per_page=30" \
  --jq '[.[].sha][:30]'
```

## Discussions and issues

```sh
# Common issue types via labels
gh issue list --state open --limit 50 --json 'title,labels' -q '.[].labels[].name' \
  | sort | uniq -c | sort -rn | head -10
```

## Rate-limit check

```sh
gh api rate_limit --jq '.rate | {remaining, limit, reset: (.reset | strftime("%FT%TZ"))}'
```

## Token compression fit

Every recipe above is already minimal. RTK will typically save 30-50% additional bytes on `gh pr view` outputs and 60-90% on `gh repo view` JSON. See `references/rtk-integration.md` for wrapping.

## Failure modes

| Command | Failure | Behavior |
|---|---|---|
| `gh repo view` | 404 | Repo is deleted or private w/o access — skip Phase 3.5 |
| `gh pr list` | 0 results | Fresh repo — proceed with empty PR data |
| `gh api branches/protection` | 404 | No branch protection or non-admin token — treat as "no required checks" |
| `gh release view` | 404 | No releases yet — leave release cadence empty |
| `gh auth status` | non-zero | Not logged in — skip whole phase |
