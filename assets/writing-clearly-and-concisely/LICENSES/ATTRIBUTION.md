# Attribution

This directory is a vendored copy of the `writing-clearly-and-concisely` skill from
[softaworks/agent-toolkit](https://github.com/softaworks/agent-toolkit),
specifically the path `assets/writing-clearly-and-concisely/`.

## Upstream

- **Source repo:** https://github.com/softaworks/agent-toolkit
- **Original path:** `assets/writing-clearly-and-concisely/`
- **License:** MIT — see [`upstream-LICENSE.txt`](./upstream-LICENSE.txt)

The MIT license is preserved verbatim. All copyright notices remain intact. No
modifications have been made to the vendored files themselves — the parent skill
(`readme-agents-doc`) integrates them via `references/prose-standards.md` without
editing them in place.

## Wikipedia-derived content

The file `signs-of-ai-writing.md` in the upstream skill is derived from the
English Wikipedia article
[Wikipedia:Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing),
licensed under [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
(CC BY-SA 4.0).

Any downstream user redistributing that file (or excerpts from it) must:

1. Provide attribution to Wikipedia contributors.
2. Indicate any changes made.
3. Distribute contributions derived from that file under CC BY-SA 4.0 (or a later
   compatible version).

The rest of this vendored skill remains under MIT.

## Why vendored instead of submodule

The parent skill (`readme-agents-doc`) is intended to be portable, single-tarball
distributable, and functional without network access at run time. A submodule
would fail those constraints. Vendoring preserves the full source, license, and
attribution while satisfying portability.
