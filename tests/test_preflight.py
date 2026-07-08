#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PreflightTests(unittest.TestCase):
    def test_noninteractive_preflight_writes_json_booleans(self) -> None:
        with tempfile.TemporaryDirectory() as repo:
            env = os.environ.copy()
            env["PREFLIGHT_NONINTERACTIVE"] = "1"

            result = subprocess.run(
                [str(ROOT / "scripts" / "preflight.sh"), "--repo", repo],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            config = json.loads(
                (Path(repo) / ".readme-agents-doc" / "config.json").read_text()
            )
            self.assertIsInstance(config["rtk_installed"], bool)
            self.assertIsInstance(config["sg_installed"], bool)
            self.assertIsInstance(config["gh_installed"], bool)
            self.assertIsInstance(config["gh_authed"], bool)


if __name__ == "__main__":
    unittest.main()
