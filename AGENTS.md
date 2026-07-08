<!-- managed:readme-agents-doc:section=PURPOSE:BEGIN -->
# AGENTS.md - readme-agents-doc

Generate idempotent README, AGENTS, and CLAUDE docs from repo recon.

Agents working in this repo should read this file before touching code. `SKILL.md` is the product contract; this file is the contributor and agent guide for changing the implementation.
<!-- managed:readme-agents-doc:section=PURPOSE:END -->

<!-- managed:readme-agents-doc:section=ARCHITECTURE:BEGIN -->
## Architecture at a glance

- **Pattern:** filesystem-backed Codex skill package.
- **Languages:** Python for cache/render/verify scripts; Bash for preflight, GitHub intel, RTK wrapping, and ast-grep fallback.
- **Entry points:** `SKILL.md`, `scripts/preflight.sh`, `scripts/inventory.py`, `scripts/extract_purpose.py`, `scripts/gh_intel.sh`, `scripts/render.py`, `scripts/verify.py`.
- **Data stores:** local JSON cache files under `.readme-agents-doc/`.
- **External services:** GitHub through `gh` only when `GH_MODE=on`.
- **Templates:** `templates/README.md.tmpl`, `templates/AGENTS.md.tmpl`, `templates/CLAUDE.md.bridge.tmpl`, and scoped AGENTS templates.

Directory map:

```text
assets/       nested writing skill and attribution files
references/   phase guidance, rubrics, command recipes, and examples
scripts/      recon, purpose, render, verify, and helper scripts
templates/    Markdown and JSON schema templates
tests/        unittest regressions for helper scripts
```
<!-- managed:readme-agents-doc:section=ARCHITECTURE:END -->

<!-- managed:readme-agents-doc:section=BUILD_TEST:BEGIN -->
## Build, test, run

```sh
python3 -m compileall scripts tests
python3 -m unittest discover -s tests
python3 scripts/render.py --help
python3 scripts/verify.py --repo .
```

Use direct script invocations. There is no root package manifest, Makefile, Justfile, or task runner in this repo.
<!-- managed:readme-agents-doc:section=BUILD_TEST:END -->

<!-- managed:readme-agents-doc:section=STYLE:BEGIN -->
## Code style

- Prefer standard-library Python unless a script already depends on a local tool.
- Keep shell scripts in Bash with `set -euo pipefail`.
- Use structured parsers for JSON and TOML. Do not parse those formats with ad hoc string edits.
- Preserve managed-region markers exactly: `<!-- managed:readme-agents-doc:section=NAME:BEGIN -->` and matching `END`.
- Keep generated prose concrete. `scripts/verify.py` fails banned puffery and LLM-tell phrases.
<!-- managed:readme-agents-doc:section=STYLE:END -->

<!-- managed:readme-agents-doc:section=TESTING:BEGIN -->
## Testing

- Framework: Python `unittest`.
- Location: `tests/`.
- Full suite: `python3 -m unittest discover -s tests`.
- Single test file: `python3 tests/test_preflight.py` or `python3 tests/test_gh_intel.py`.
- Syntax check: `python3 -m compileall scripts tests`.

When fixing a script bug, add a regression that fails before the script change and passes after it.
<!-- managed:readme-agents-doc:section=TESTING:END -->

<!-- managed:readme-agents-doc:section=SECURITY:BEGIN -->
## Security & secrets

- Do not commit secrets, tokens, or private repo data.
- `gh_intel.sh` reads GitHub through the user's authenticated `gh` session; never print or persist the token.
- Treat `.readme-agents-doc/pr-intel.json` as generated cache. Review it before committing if the source repo is private because it may contain PR text.
- Optional env vars: `RTK_MODE`, `SG_MODE`, `GH_MODE`, `PREFLIGHT_NONINTERACTIVE`, `PR_LOOKBACK_DAYS`, and `PR_LIMIT`.
- No application auth model exists in this repo.
<!-- managed:readme-agents-doc:section=SECURITY:END -->

<!-- managed:readme-agents-doc:section=PR_CONVENTIONS:BEGIN -->
## PR conventions

- Commit style: freeform in current history.
- Branch naming: use `feature/*`, `fix/*`, or `chore/*` unless the caller asks for another pattern.
- Required labels: none enforced. The GitHub repo currently has default labels such as `bug`, `documentation`, and `enhancement`.
- Required CI checks: none configured in branch protection at generation time.
- PRs should mention regenerated docs, cache files, and verification commands when they change.
<!-- managed:readme-agents-doc:section=PR_CONVENTIONS:END -->

<!-- managed:readme-agents-doc:section=GOTCHAS:BEGIN -->
## Gotchas

- **Command discovery is manifest-limited** - `extract_commands.py` only derives commands from known manifest and task-runner files. For this repo, add direct script commands to docs or cache data deliberately. See [scripts/extract_commands.py](scripts/extract_commands.py:7).
- **Preflight does not mutate future shells** - `preflight.sh` emits export statements on stdout. A separate command still needs `env GH_MODE=on ...` or a shell-level `eval`. See [scripts/preflight.sh](scripts/preflight.sh:143).
- **GitHub intel has three gates** - `GH_MODE=on`, authenticated `gh`, and a GitHub origin are all required before PR mining runs. See [scripts/gh_intel.sh](scripts/gh_intel.sh:40).
- **Unmarked docs are first-run input** - `render.py` replaces a file that has no managed regions. Read existing docs before running it against a non-empty repo. See [scripts/render.py](scripts/render.py:101).
- **The verifier is intentionally blunt** - its regex scan fails certain words and phrases anywhere in README or AGENTS. Reword the docs instead of weakening the scan. See [scripts/verify.py](scripts/verify.py:54).
- **CLAUDE.md should stay thin** - keep Claude-specific notes out unless they truly differ from the root agent instructions. General guidance belongs here, then Claude imports it.
<!-- managed:readme-agents-doc:section=GOTCHAS:END -->

<!-- managed:readme-agents-doc:section=SCOPED:BEGIN -->
## Scoped AGENTS.md files

None. This is a small single-package skill repo.
<!-- managed:readme-agents-doc:section=SCOPED:END -->
