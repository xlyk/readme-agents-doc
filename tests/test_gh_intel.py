#!/usr/bin/env python3
from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class GhIntelTests(unittest.TestCase):
    def test_review_gotcha_pass_can_read_tmp_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://github.com/acme/demo.git"],
                cwd=repo,
                check=True,
                capture_output=True,
            )

            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            fake_gh = bin_dir / "gh"
            fake_gh.write_text(
                textwrap.dedent(
                    """\
                    #!/usr/bin/env bash
                    set -euo pipefail
                    case "$1 $2" in
                      "auth status") exit 0 ;;
                      "repo view") echo '{"name":"demo","owner":{"login":"acme"},"defaultBranchRef":{"name":"main"},"repositoryTopics":[]}' ;;
                      "pr list") echo '[]' ;;
                      "label list") echo '[]' ;;
                      "api repos/{owner}/{repo}/branches/main/protection") echo '{"required_status_checks":{"contexts":[]}}' ;;
                      "release view") echo '{}' ;;
                      "release list") echo '[]' ;;
                      *) echo '{}' ;;
                    esac
                    """
                )
            )
            fake_gh.chmod(fake_gh.stat().st_mode | stat.S_IXUSR)

            env = os.environ.copy()
            env["GH_MODE"] = "on"
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"

            result = subprocess.run(
                [str(ROOT / "scripts" / "gh_intel.sh"), "--repo", str(repo)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((repo / ".readme-agents-doc" / "pr-intel.json").exists())


if __name__ == "__main__":
    unittest.main()
