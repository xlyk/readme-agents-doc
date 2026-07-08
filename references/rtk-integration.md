# RTK integration

RTK (Rust Token Killer) compresses long shell output before the agent reads it. This skill wraps recon commands through `scripts/run_cmd.sh` so any command benefits when `RTK_MODE=on`.

## Why RTK matters here

Recon and PR intel commands can produce hundreds of KB of output:

- `git log -100 --stat`
- `gh pr view N --json reviews,reviewThreads,comments`
- `rg -n TODO --glob '!node_modules'` on a large monorepo

Every byte flows through the agent's context budget. RTK's compressor typically achieves:

| Command | Uncompressed | With RTK | Savings |
|---|---|---|---|
| `git log -50 --stat` | ~40 KB | ~8 KB | ~80% |
| `gh pr view <N> --json …` | ~15 KB | ~2 KB | ~87% |
| `gh repo view --json …` | ~4 KB | ~0.5 KB | ~87% |
| `rg -n <pattern>` bulk | ~30 KB | ~10 KB | ~66% |

(Exact numbers depend on repo size and query.)

## How the skill uses it

Every recon/PR-intel invocation goes through `scripts/run_cmd.sh`:

```sh
scripts/run_cmd.sh git log -20 --pretty=%s
scripts/run_cmd.sh gh pr list --state merged --limit 20 --json 'number,title'
scripts/run_cmd.sh rg -n TODO --glob '!node_modules'
```

`run_cmd.sh` is a passthrough when `RTK_MODE=off`; when `RTK_MODE=on` and `rtk` is on `$PATH`, it prepends `rtk gain`.

## Installing RTK

macOS (Homebrew):

```sh
brew install rtk
```

Linux/other: check the RTK release page for prebuilt binaries or `cargo install rtk` if you have a Rust toolchain.

## Enabling / disabling

Persistent config lives in `.readme-agents-doc/config.json`:

```json
{
  "rtk_mode": "on"
}
```

Toggle for a single run via env:

```sh
RTK_MODE=off scripts/render.py --repo .
```

## What RTK does NOT do

- **Not required.** The skill runs end-to-end on repos where RTK isn't installed. Verifying commands without RTK just costs more tokens.
- **Not a lossy compressor of source.** RTK compresses stdout, never modifies files.
- **Not a network hop.** It's a local binary; no data leaves the machine.

## When to leave it off

- CI runs — where token cost is a non-issue and startup latency matters
- Repos where recon output is small (single manifest, < 50 files)
- If you don't trust the binary source — a valid concern, and the skill respects your "skip forever" choice

## Debugging

If a wrapped command returns unexpected output:

```sh
RTK_MODE=off scripts/run_cmd.sh <cmd>   # bypass compression
```

If `rtk` command itself is broken, `run_cmd.sh` will crash. Fix by running preflight again:

```sh
scripts/preflight.sh
```

## Rollback

To completely uninstall RTK integration from your run:

```sh
python3 -c '
import json; p=".readme-agents-doc/config.json"
c=json.load(open(p)); c["rtk_mode"]="off"; json.dump(c,open(p,"w"),indent=2)'
```
