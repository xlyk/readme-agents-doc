"""Tests for heading-anchored managed-section merging in scripts/render.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import render  # noqa: E402


class MergeManaged(unittest.TestCase):
    def test_first_run_returns_rendered_when_file_empty(self):
        rendered = "# Proj\n\ntagline\n\n## Why\n\nbecause.\n"
        self.assertEqual(render.merge_managed("", rendered), rendered)

    def test_managed_section_replaced_in_place(self):
        existing = "# Proj\n\nold tagline\n\n## Why\n\nOLD reason.\n"
        rendered = "# Proj\n\nnew tagline\n\n## Why\n\nNEW reason.\n"
        out = render.merge_managed(existing, rendered)
        self.assertIn("NEW reason.", out)
        self.assertNotIn("OLD reason.", out)
        # preamble is human-owned → preserved from existing, not overwritten
        self.assertIn("old tagline", out)
        self.assertNotIn("new tagline", out)

    def test_human_section_preserved_and_managed_replaced(self):
        existing = (
            "# Proj\n\ntagline\n\n"
            "## Why\n\nold why.\n\n"
            "## Deployment\n\nHand-written human notes.\n"
        )
        rendered = "# Proj\n\ntagline\n\n## Why\n\nnew why.\n"
        out = render.merge_managed(existing, rendered)
        self.assertIn("new why.", out)
        self.assertNotIn("old why.", out)
        # non-managed heading kept verbatim
        self.assertIn("## Deployment", out)
        self.assertIn("Hand-written human notes.", out)

    def test_missing_managed_section_appended(self):
        existing = "# Proj\n\ntagline\n\n## Why\n\nreason.\n"
        rendered = "# Proj\n\ntagline\n\n## Why\n\nreason.\n\n## License\n\nMIT.\n"
        out = render.merge_managed(existing, rendered)
        self.assertIn("## License", out)
        self.assertIn("MIT.", out)

    def test_heading_inside_code_fence_is_not_a_section(self):
        # A '#' comment inside a fenced block must not be treated as a heading.
        existing = (
            "# Proj\n\ntagline\n\n"
            "## Quickstart\n\n```bash\n# install deps\nmake build\n```\n\n"
            "## Notes\n\nhuman note.\n"
        )
        rendered = "# Proj\n\ntagline\n\n## Quickstart\n\n```bash\n# fresh comment\nmake test\n```\n"
        out = render.merge_managed(existing, rendered)
        self.assertIn("make test", out)
        self.assertNotIn("make build", out)
        # the fenced '# install deps' never split a section, so Notes survives
        self.assertIn("## Notes", out)
        self.assertIn("human note.", out)

    def test_heading_match_is_case_and_punctuation_insensitive(self):
        existing = "# Proj\n\ntagline\n\n## gotchas:\n\nold.\n"
        rendered = "# Proj\n\ntagline\n\n## Gotchas\n\nnew.\n"
        out = render.merge_managed(existing, rendered)
        self.assertIn("new.", out)
        self.assertNotIn("old.", out)
        # exactly one gotchas section (matched, not duplicated)
        self.assertEqual(out.lower().count("## gotchas"), 1)


if __name__ == "__main__":
    unittest.main()
