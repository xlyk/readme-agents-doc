"""Tests for scripts/check_update.sh — stale-install detection."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
CHECK = SCRIPTS / "check_update.sh"


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def commit(repo, msg):
    (repo / "SKILL.md").write_text(f"# {msg}\n")
    git(repo, "add", "-A")
    git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", msg)
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


class CheckUpdate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # fake source repo on `main`, no origin → script compares to local main
        self.src = self.tmp / "src"
        self.src.mkdir()
        git(self.src, "init", "-b", "main")
        self.sha0 = commit(self.src, "v0")
        # installed copy: just needs scripts/check_update.sh + .install-meta.json
        self.dst = self.tmp / "installed"
        (self.dst / "scripts").mkdir(parents=True)
        shutil.copy(CHECK, self.dst / "scripts" / "check_update.sh")

    def write_meta(self, sha):
        (self.dst / ".install-meta.json").write_text(
            json.dumps({"source_repo": str(self.src), "installed_sha": sha})
        )

    def run_check(self):
        p = subprocess.run(["bash", str(self.dst / "scripts" / "check_update.sh")],
                           capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_up_to_date(self):
        self.write_meta(self.sha0)
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertTrue(out["checked"])
        self.assertFalse(out["update_available"])
        self.assertEqual(out["behind"], 0)

    def test_behind_when_source_advances(self):
        self.write_meta(self.sha0)
        sha1 = commit(self.src, "v1")
        code, out = self.run_check()
        self.assertEqual(code, 10)
        self.assertTrue(out["update_available"])
        self.assertEqual(out["behind"], 1)
        self.assertEqual(out["latest"], sha1)

    def test_no_metadata_is_best_effort(self):
        # no .install-meta.json written
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertFalse(out["checked"])


if __name__ == "__main__":
    unittest.main()
