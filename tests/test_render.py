"""Tests for heading-anchored managed-region merging in scripts/render.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import render  # noqa: E402


def test_first_run_returns_rendered_when_file_empty():
    rendered = "# Proj\n\ntagline\n\n## Why\n\nbecause.\n"
    assert render.merge_managed("", rendered) == rendered


def test_managed_section_replaced_in_place():
    existing = "# Proj\n\nold tagline\n\n## Why\n\nOLD reason.\n"
    rendered = "# Proj\n\nnew tagline\n\n## Why\n\nNEW reason.\n"
    out = render.merge_managed(existing, rendered)
    assert "NEW reason." in out
    assert "OLD reason." not in out
    # preamble is human-owned → preserved from existing, not overwritten
    assert "old tagline" in out
    assert "new tagline" not in out


def test_human_section_preserved_and_managed_replaced():
    existing = (
        "# Proj\n\ntagline\n\n"
        "## Why\n\nold why.\n\n"
        "## Deployment\n\nHand-written human notes.\n"
    )
    rendered = "# Proj\n\ntagline\n\n## Why\n\nnew why.\n"
    out = render.merge_managed(existing, rendered)
    assert "new why." in out
    assert "old why." not in out
    # non-managed heading kept verbatim
    assert "## Deployment" in out
    assert "Hand-written human notes." in out


def test_missing_managed_section_appended():
    existing = "# Proj\n\ntagline\n\n## Why\n\nreason.\n"
    rendered = "# Proj\n\ntagline\n\n## Why\n\nreason.\n\n## License\n\nMIT.\n"
    out = render.merge_managed(existing, rendered)
    assert "## License" in out
    assert "MIT." in out


def test_heading_inside_code_fence_is_not_a_section():
    # A '#' comment inside a fenced block must not be treated as a heading.
    existing = (
        "# Proj\n\ntagline\n\n"
        "## Quickstart\n\n```bash\n# install deps\nmake build\n```\n\n"
        "## Notes\n\nhuman note.\n"
    )
    rendered = "# Proj\n\ntagline\n\n## Quickstart\n\n```bash\n# fresh comment\nmake test\n```\n"
    out = render.merge_managed(existing, rendered)
    assert "make test" in out
    assert "make build" not in out
    # the fenced '# install deps' never split a section, so Notes survives intact
    assert "## Notes" in out
    assert "human note." in out


def test_heading_match_is_case_and_punctuation_insensitive():
    existing = "# Proj\n\ntagline\n\n## gotchas:\n\nold.\n"
    rendered = "# Proj\n\ntagline\n\n## Gotchas\n\nnew.\n"
    out = render.merge_managed(existing, rendered)
    assert "new." in out
    assert "old." not in out
    # exactly one gotchas section (matched, not duplicated)
    assert out.lower().count("## gotchas") == 1
