#!/usr/bin/env bash
# gh_intel.sh — Phase 3.5 PR intelligence
#
# Runs 8 sub-passes against the current repo's GitHub remote (via `gh`), and
# writes .readme-agents-doc/pr-intel.json following templates/pr-intel.schema.json.
#
# Skipped entirely when:
#   - gh is not installed
#   - GH_MODE != on
#   - Repo has no GitHub remote
#
# Env:
#   RTK_MODE=on|off    (informational — parent wraps with rtk)
#   PR_LOOKBACK_DAYS=90  (default)
#   PR_LIMIT=30          (default)
#
# Usage:
#   gh_intel.sh [--repo PATH] [--out PATH]

set -euo pipefail

REPO_ROOT="."
OUT_PATH=".readme-agents-doc/pr-intel.json"
LOOKBACK_DAYS="${PR_LOOKBACK_DAYS:-90}"
PR_LIMIT="${PR_LIMIT:-30}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO_ROOT="$2"; shift 2 ;;
    --out)  OUT_PATH="$2";  shift 2 ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//' ; exit 0 ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
done

cd "$REPO_ROOT"

# --- Guards -----------------------------------------------------------------

if [[ "${GH_MODE:-off}" != "on" ]]; then
  echo "[gh_intel] GH_MODE=off; skipping" >&2
  exit 0
fi
if ! command -v gh >/dev/null 2>&1; then
  echo "[gh_intel] gh CLI missing; skipping" >&2
  exit 0
fi
if ! gh auth status >/dev/null 2>&1; then
  echo "[gh_intel] gh not authenticated; skipping" >&2
  exit 0
fi

REMOTE_URL="$(git config --get remote.origin.url 2>/dev/null || true)"
if [[ -z "$REMOTE_URL" ]] || ! echo "$REMOTE_URL" | grep -qE '(github\.com|githubusercontent)'; then
  echo "[gh_intel] no GitHub remote; skipping" >&2
  exit 0
fi

mkdir -p "$(dirname "$OUT_PATH")"
TMP="$(mktemp -d)"
export TMP
trap 'rm -rf "$TMP"' EXIT

SINCE_DATE="$(python3 -c "import datetime; print((datetime.date.today() - datetime.timedelta(days=${LOOKBACK_DAYS})).isoformat())")"
NOW="$(date -u +'%Y-%m-%dT%H:%M:%SZ')"

# --- 3.5a: repo metadata baseline -------------------------------------------

echo "[gh_intel] 3.5a repo metadata" >&2
gh repo view --json 'name,owner,description,defaultBranchRef,repositoryTopics,createdAt,pushedAt,stargazerCount,licenseInfo' \
  > "$TMP/repo.json" 2>/dev/null || echo '{}' > "$TMP/repo.json"

# --- 3.5b: recent merged PRs -------------------------------------------------

echo "[gh_intel] 3.5b recent merged PRs" >&2
gh pr list --state merged --limit "$PR_LIMIT" \
  --search "merged:>=$SINCE_DATE" \
  --json 'number,title,url,mergedAt,author,labels,body' \
  > "$TMP/prs.json" 2>/dev/null || echo '[]' > "$TMP/prs.json"

# --- 3.5c: breaking-change PRs ----------------------------------------------

echo "[gh_intel] 3.5c breaking changes" >&2
# Try common breaking-change labels
gh pr list --state merged --limit 15 \
  --search "label:\"breaking-change\" OR label:breaking OR label:major merged:>=$SINCE_DATE" \
  --json 'number,title,url,mergedAt,body' \
  > "$TMP/breaking.json" 2>/dev/null || echo '[]' > "$TMP/breaking.json"

# --- 3.5d: review-thread gotchas --------------------------------------------

echo "[gh_intel] 3.5d review gotchas" >&2
# Fetch top-5 recent PRs' comments and grep for gotcha language.
REVIEW_GOTCHAS_JSON="[]"
if [[ -s "$TMP/prs.json" ]]; then
  REVIEW_GOTCHAS_JSON="$(python3 - <<'PY'
import json, os, subprocess, re, sys
prs = json.load(open(os.environ["TMP"] + "/prs.json"))
patterns = re.compile(r"\b(gotcha|footgun|watch out|note that|beware|caveat|do not|don't|breaks?)\b", re.I)
out = []
for pr in prs[:5]:
    num = pr.get("number")
    if not num: continue
    try:
        r = subprocess.run(
            ["gh", "pr", "view", str(num), "--json", "reviews,reviewThreads,comments,url"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        if r.returncode != 0 or not r.stdout.strip():
            continue
        data = json.loads(r.stdout)
    except Exception:
        continue
    url = data.get("url", "")
    for coll_name in ("reviews", "comments"):
        for c in data.get(coll_name, []) or []:
            body = (c.get("body") or "").strip()
            if patterns.search(body) and 20 < len(body) < 400:
                out.append({
                    "pr_number": num,
                    "url": url,
                    "quote": body[:280],
                    "author": (c.get("author") or {}).get("login", ""),
                })
    for rt in data.get("reviewThreads", []) or []:
        for c in rt.get("comments", []) or []:
            body = (c.get("body") or "").strip()
            if patterns.search(body) and 20 < len(body) < 400:
                out.append({
                    "pr_number": num,
                    "url": url,
                    "quote": body[:280],
                    "author": (c.get("author") or {}).get("login", ""),
                })
print(json.dumps(out[:12]))
PY
)"
fi
echo "$REVIEW_GOTCHAS_JSON" > "$TMP/review_gotchas.json"

# --- 3.5e: label taxonomy ---------------------------------------------------

echo "[gh_intel] 3.5e labels" >&2
gh label list --limit 60 --json 'name,description,color' \
  > "$TMP/labels.json" 2>/dev/null || echo '[]' > "$TMP/labels.json"

# --- 3.5f: commit conventions -----------------------------------------------

echo "[gh_intel] 3.5f commit conventions" >&2
COMMIT_SAMPLE="$(git log -30 --pretty=%s 2>/dev/null || echo "")"
COMMIT_STYLE="unknown"
if [[ -n "$COMMIT_SAMPLE" ]]; then
  if echo "$COMMIT_SAMPLE" | grep -qE '^(feat|fix|chore|docs|test|refactor|build|ci|perf|revert|style)(\([^)]+\))?!?:'; then
    COMMIT_STYLE="conventional-commits"
  elif echo "$COMMIT_SAMPLE" | grep -qE '^:[a-z_]+:'; then
    COMMIT_STYLE="gitmoji"
  elif echo "$COMMIT_SAMPLE" | grep -qE '^\[[A-Z]+-[0-9]+\]'; then
    COMMIT_STYLE="jira-prefixed"
  else
    COMMIT_STYLE="freeform"
  fi
fi
COMMIT_SAMPLE_JSON="$(printf '%s' "$COMMIT_SAMPLE" | python3 -c 'import sys,json; print(json.dumps([l for l in sys.stdin.read().splitlines() if l][:10]))')"

# --- 3.5g: required CI checks -----------------------------------------------

echo "[gh_intel] 3.5g required CI checks" >&2
CI_CHECKS_JSON="[]"
DEFAULT_BRANCH="$(python3 -c 'import json,sys; d=json.load(open(sys._getframe().f_globals["__file__"] if False else "'"$TMP"'/repo.json")); r=d.get("defaultBranchRef") or {}; print(r.get("name") or "")')"
if [[ -n "$DEFAULT_BRANCH" ]]; then
  # Read branch-protection required checks (may fail if user lacks admin)
  CI_CHECKS_JSON="$(gh api "repos/{owner}/{repo}/branches/$DEFAULT_BRANCH/protection" 2>/dev/null \
    | python3 -c 'import json,sys
try:
    d=json.load(sys.stdin)
    print(json.dumps(((d.get("required_status_checks") or {}).get("contexts")) or []))
except Exception:
    print("[]")' 2>/dev/null || echo "[]")"
fi
echo "$CI_CHECKS_JSON" > "$TMP/ci_checks.json"

# --- 3.5h: release cadence --------------------------------------------------

echo "[gh_intel] 3.5h release cadence" >&2
LATEST_RELEASE="$(gh release view --json 'tagName,publishedAt' 2>/dev/null || echo '{}')"
RELEASE_COUNT_YEAR="$(gh release list --limit 100 --json 'publishedAt' 2>/dev/null \
  | python3 -c 'import json,sys,datetime
try:
    d=json.load(sys.stdin)
except Exception:
    print(0); sys.exit(0)
cut=datetime.datetime.utcnow()-datetime.timedelta(days=365)
c=0
for r in d:
    p=r.get("publishedAt","")
    try:
        if datetime.datetime.strptime(p[:19],"%Y-%m-%dT%H:%M:%S") > cut:
            c+=1
    except Exception:
        pass
print(c)' 2>/dev/null || echo 0)"

# --- Compose pr-intel.json ---------------------------------------------------

TMP="$TMP" NOW="$NOW" COMMIT_STYLE="$COMMIT_STYLE" \
COMMIT_SAMPLE_JSON="$COMMIT_SAMPLE_JSON" \
LATEST_RELEASE="$LATEST_RELEASE" RELEASE_COUNT_YEAR="$RELEASE_COUNT_YEAR" \
python3 <<'PY' > "$OUT_PATH"
import json, os
tmp = os.environ["TMP"]
def rj(name, default):
    try:
        return json.load(open(f"{tmp}/{name}"))
    except Exception:
        return default

repo = rj("repo.json", {})
prs  = rj("prs.json", [])
brk  = rj("breaking.json", [])
rg   = rj("review_gotchas.json", [])
lbls = rj("labels.json", [])
ci   = rj("ci_checks.json", [])
latest = json.loads(os.environ.get("LATEST_RELEASE","{}") or "{}")
count_yr = int(os.environ.get("RELEASE_COUNT_YEAR","0") or "0")

payload = {
    "generated_at": os.environ["NOW"],
    "repo": {
        "owner": (repo.get("owner") or {}).get("login",""),
        "name":  repo.get("name",""),
        "description": repo.get("description",""),
        "default_branch": (repo.get("defaultBranchRef") or {}).get("name",""),
        "topics": [t.get("name","") for t in (repo.get("repositoryTopics") or [])],
        "created_at": repo.get("createdAt",""),
        "pushed_at": repo.get("pushedAt",""),
        "stars": repo.get("stargazerCount",0),
        "license": (repo.get("licenseInfo") or {}).get("spdxId","") if repo.get("licenseInfo") else "",
    },
    "recent_merged_prs": [
        {
            "number": p.get("number"),
            "title": p.get("title",""),
            "url": p.get("url",""),
            "merged_at": p.get("mergedAt",""),
            "author": (p.get("author") or {}).get("login",""),
            "labels": [l.get("name","") for l in (p.get("labels") or [])],
            "body_snippet": (p.get("body") or "")[:400],
        } for p in prs
    ],
    "breaking_changes": [
        {
            "number": p.get("number"),
            "title": p.get("title",""),
            "url": p.get("url",""),
            "date": p.get("mergedAt",""),
            "description": (p.get("body") or "")[:300],
        } for p in brk
    ],
    "review_gotchas": rg,
    "labels": [
        {"name": l.get("name",""), "description": l.get("description",""), "color": l.get("color","")}
        for l in lbls
    ],
    "commit_conventions": {
        "style": os.environ["COMMIT_STYLE"],
        "sample": json.loads(os.environ["COMMIT_SAMPLE_JSON"] or "[]"),
    },
    "required_ci_checks": ci,
    "release_cadence": {
        "count_last_year": count_yr,
        "latest_version": latest.get("tagName",""),
        "latest_date": latest.get("publishedAt",""),
    },
}
print(json.dumps(payload, indent=2))
PY

echo "[gh_intel] wrote $OUT_PATH" >&2
