<!-- managed:readme-agents-doc:section=HERO:BEGIN -->
# readme-agents-doc

Generate idempotent README, AGENTS, and CLAUDE docs from repo recon.
<!-- managed:readme-agents-doc:section=HERO:END -->

<!-- managed:readme-agents-doc:section=WHY:BEGIN -->
## Why

Repo documentation drifts when humans, Codex, and Claude Code read different files. readme-agents-doc makes AGENTS.md canonical, builds README.md for humans, and emits a thin CLAUDE.md import from the same recon cache. The pipeline keeps generated regions marked so reruns refresh only agent-owned sections.

**Use it when:** bootstrapping README.md, AGENTS.md, and CLAUDE.md for a repository; refreshing project docs after manifests, commands, or conventions change; checking documentation drift before a branch is handed off or reviewed.

**Don't use it for:** full API reference generation; one-off narrative docs that should never be managed by region markers.
<!-- managed:readme-agents-doc:section=WHY:END -->

<!-- managed:readme-agents-doc:section=QUICKSTART:BEGIN -->
## Quickstart

```sh
python3 -m unittest discover -s tests
env PREFLIGHT_NONINTERACTIVE=1 scripts/preflight.sh
python3 scripts/inventory.py --repo .
python3 scripts/render.py --repo . --emit-claude-bridge
python3 scripts/verify.py --repo .
```

Expected result: the repo has `README.md`, `AGENTS.md`, and `CLAUDE.md`, and verification reports no failures.
<!-- managed:readme-agents-doc:section=QUICKSTART:END -->

<!-- managed:readme-agents-doc:section=FEATURES:BEGIN -->
## Features

- **Recon-first pipeline** - inventories manifests, directories, commands, CI, and optional GitHub signals before writing prose.
- **Managed regions** - wraps generated sections in stable markers so reruns can update agent-owned text without touching the rest of the file.
- **Agent document split** - keeps `AGENTS.md` canonical, `README.md` human-facing, and `CLAUDE.md` as an import bridge.
- **Optional signal sources** - uses RTK, ast-grep, and `gh` when available, and falls back to local-only data when they are missing.
- **Prose guardrails** - checks generated docs for missing sections, secrets, duplicated content, and known AI-writing patterns.
<!-- managed:readme-agents-doc:section=FEATURES:END -->

<!-- managed:readme-agents-doc:section=USAGE:BEGIN -->
## Usage

### Generate docs for a repo

```sh
cd /path/to/repo
env PREFLIGHT_NONINTERACTIVE=1 /path/to/readme-agents-doc/scripts/preflight.sh --repo .
/path/to/readme-agents-doc/scripts/inventory.py --repo .
/path/to/readme-agents-doc/scripts/extract_purpose.py --repo . --skip-interview
/path/to/readme-agents-doc/scripts/render.py --repo . --emit-claude-bridge --skill-root /path/to/readme-agents-doc
```

This creates or refreshes the managed regions in the root documentation files.

### Refresh GitHub-derived context

```sh
env GH_MODE=on /path/to/readme-agents-doc/scripts/gh_intel.sh --repo .
```

Use this only when the repo has a GitHub remote and `gh auth status` succeeds.

### Run the local regression tests

```sh
python3 -m unittest discover -s tests
```

The tests cover helper-script bugs found during real runs.
<!-- managed:readme-agents-doc:section=USAGE:END -->

<!-- managed:readme-agents-doc:section=ARCHITECTURE:BEGIN -->
## Architecture

The project is a filesystem-backed skill package. `SKILL.md` defines the workflow, `references/` holds phase guidance, `scripts/` create cache files under `.readme-agents-doc/`, and `templates/` render Markdown documents from that cache.

```mermaid
graph LR
  Skill["SKILL.md"] --> Scripts["scripts/*"]
  References["references/*"] --> Scripts
  Scripts --> Cache[".readme-agents-doc/*.json"]
  Cache --> Render["render.py"]
  Templates["templates/*.tmpl"] --> Render
  Render --> Docs["README.md / AGENTS.md / CLAUDE.md"]
  Docs --> Verify["verify.py"]
```

**Request path (one trace):** preflight detects tools, inventory and purpose scripts write JSON cache files, render.py fills managed Markdown regions, then verify.py checks the generated docs against the rubric.
<!-- managed:readme-agents-doc:section=ARCHITECTURE:END -->

<!-- managed:readme-agents-doc:section=GOTCHAS:BEGIN -->
## Gotchas

- **Manifest-backed commands only** - Command extraction reads package, Python, Rust, Go, Make, Just, Taskfile, and Gem manifests; this repo has none, so use direct script invocations in docs and tests. ([source](scripts/extract_commands.py:7))
- **Preflight exports are stdout** - `preflight.sh` prints `RTK_MODE`, `SG_MODE`, and `GH_MODE` exports; a normal subprocess does not apply them to the next command, so pass env vars explicitly or evaluate the output in one shell. ([source](scripts/preflight.sh:143))
- **GitHub intel needs live process env** - `gh_intel.sh` skips unless `GH_MODE=on`, `gh` is authenticated, and origin points at GitHub; saved preflight config alone is not enough for that process. ([source](scripts/gh_intel.sh:40))
- **First render replaces unmarked docs** - When an existing README or AGENTS file has no managed markers, `render.py` treats the run as first adoption and replaces the file with rendered content. ([source](scripts/render.py:101))
- **Style checks are regex-enforced** - `verify.py` fails generated docs that contain banned puffery or LLM-tell phrases, so README and AGENTS wording must stay concrete. ([source](scripts/verify.py:54))
<!-- managed:readme-agents-doc:section=GOTCHAS:END -->

<!-- managed:readme-agents-doc:section=DEVELOPMENT:BEGIN -->
## Development

**Prerequisites:** Python 3 and Bash. Optional tools are RTK, ast-grep, and GitHub CLI.

```sh
python3 -m compileall scripts tests
python3 -m unittest discover -s tests
python3 scripts/verify.py --repo .
```

Common tasks:

- `python3 -m compileall scripts tests` - syntax-check Python scripts and tests.
- `python3 -m unittest discover -s tests` - run regression tests.
- `env PREFLIGHT_NONINTERACTIVE=1 scripts/preflight.sh` - refresh local tool preferences.
- `python3 scripts/render.py --repo . --emit-claude-bridge` - render the root docs from cache.
- `python3 scripts/verify.py --repo .` - check generated docs against the rubric.

For agent workflows, contribution norms, and editing rules, see [AGENTS.md](./AGENTS.md).
<!-- managed:readme-agents-doc:section=DEVELOPMENT:END -->

<!-- managed:readme-agents-doc:section=LICENSE:BEGIN -->
## License

MIT, as declared in [SKILL.md](./SKILL.md). A root `LICENSE` file is not present yet.
<!-- managed:readme-agents-doc:section=LICENSE:END -->
