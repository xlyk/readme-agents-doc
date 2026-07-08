# Command recipes

Copy-paste-able commands the skill uses during recon. Every command here has been chosen to produce compact, machine-parseable output.

## Language & file counting

```sh
# Fast per-language file counts using find (no external deps)
find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' -o -name '*.rs' -o -name '*.go' \) \
  ! -path '*/node_modules/*' ! -path '*/.git/*' ! -path '*/target/*' \
  -exec sh -c 'echo "${0##*.}"' {} \; | sort | uniq -c | sort -rn
```

With RTK:

```sh
rtk gain find . -type f -name '*.py' ! -path '*/node_modules/*' | head -50
```

## Manifests

```sh
# Presence check — one line output
for f in package.json pyproject.toml Cargo.toml go.mod Gemfile pom.xml; do
  [ -f "$f" ] && echo "yes $f" || echo "no  $f"
done

# package.json scripts (compact)
jq -r '.scripts | to_entries[] | "\(.key)\t\(.value)"' package.json 2>/dev/null | head -30

# Cargo.toml deps (compact)
awk '/^\[dependencies\]/,/^\[/' Cargo.toml | sed -n '2,$p' | head -30

# pyproject dependency listing
awk '/^dependencies/,/^]/' pyproject.toml | head -40
```

## Directory map

```sh
# Top-2 levels, file counts
find . -maxdepth 2 -type d ! -path '*/node_modules*' ! -path '*/.git*' \
  ! -path '*/target*' ! -path '*/.venv*' | sort

# File counts per top-level dir
for d in */; do
  echo "${d} $(find "$d" -type f 2>/dev/null | wc -l)"
done | sort -k2 -rn | head -20
```

## Entry points

```sh
# Python
ls src/main.py main.py app.py manage.py wsgi.py asgi.py 2>/dev/null

# Node
jq -r '.main, .bin' package.json 2>/dev/null

# Go
find . -name main.go -not -path '*/vendor/*' | head

# Rust
grep -l 'fn main' src/**/*.rs 2>/dev/null | head
```

## CI

```sh
ls .github/workflows/*.yml 2>/dev/null
ls .gitlab-ci.yml .circleci/config.yml Jenkinsfile 2>/dev/null

# Compact required-status-check discovery from GH Actions
grep -RIn 'name:\|needs:\|runs-on:' .github/workflows/ | head -40
```

## Testing

```sh
# Location by convention
ls tests/ test/ __tests__/ spec/ 2>/dev/null

# One-liner discovery
find . -type d \( -name tests -o -name test -o -name __tests__ -o -name spec \) \
  ! -path '*/node_modules/*' ! -path '*/.venv/*' | head
```

## License

```sh
# Detect SPDX-style header
head -10 LICENSE* COPYING* 2>/dev/null

# Detect from package.json
jq -r '.license' package.json 2>/dev/null
```

## Git remote and metadata

```sh
git config --get remote.origin.url
git rev-parse --abbrev-ref HEAD
git log -1 --pretty='%h %s (%an, %ar)'

# Recent commit subjects (bounded)
git log -20 --pretty=%s

# Compact tag list
git tag --sort=-creatordate | head -5
```

## Ripgrep helpers

```sh
# Bounded gotcha search
rg -n --no-heading -S -e 'TODO|FIXME|HACK|XXX|WARNING|DEPRECATED' \
   --glob '!node_modules' --glob '!target' --glob '!dist' -m 5 -c

# Env var reads
rg -n --no-heading 'os\.environ\[|os\.getenv|process\.env\.' \
   --glob '!node_modules' --glob '!target' | head -40

# Panics / unwraps (Rust only)
rg -n --no-heading '\.unwrap\(\)|\.expect\(|panic!\(' -g '*.rs' | head -40
```

## RTK wrapping

`scripts/run_cmd.sh` wraps any of the above like:

```sh
run_cmd git log -20 --pretty=%s
run_cmd rg -n TODO --glob '!node_modules'
```

When `RTK_MODE=on`, this becomes `rtk gain <cmd>`. Otherwise it's a passthrough. See `references/rtk-integration.md` for the compressor's specifics.

## Output size caps

- Cap ripgrep with `-c` (counts only) when scanning large trees for existence
- Cap `git log` with `-N` and `--pretty=%s`
- Cap `find` with `| head -N`
- Never pipe raw source content into agent context — always summarize by count or type
