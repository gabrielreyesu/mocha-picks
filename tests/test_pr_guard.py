"""Regression tests for the generated-file pull-request guard."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_SCRIPT = REPO_ROOT / ".github" / "scripts" / "check_generated_files.sh"
PROTECTED_FILES = (
    "docs/index.html",
    "docs/progreso.html",
    "PREDICCIONES.md",
)


class GeneratedFilesGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)
        self.git("init", "-b", "main")
        self.git("config", "user.name", "pr-guard test")
        self.git("config", "user.email", "pr-guard-test@example.invalid")

    def tearDown(self):
        self.temp_dir.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.repo,
            check=True,
            capture_output=True,
            text=True,
        )

    def seed_generated_files(self):
        for path in PROTECTED_FILES:
            target = self.repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("generated baseline\n", encoding="utf-8")
        self.git("add", *PROTECTED_FILES)
        self.git("commit", "-m", "baseline")
        return self.git("rev-parse", "HEAD").stdout.strip()

    def run_guard(self, base_sha, head_sha):
        env = os.environ.copy()
        env["PR_BASE_SHA"] = base_sha
        env["PR_HEAD_SHA"] = head_sha
        return subprocess.run(
            ["bash", str(GUARD_SCRIPT)],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_main_generated_commit_is_not_attributed_to_pr(self):
        base_sha = self.seed_generated_files()

        # The PR changes an ordinary source file, not generated output.
        self.git("checkout", "-b", "pr")
        (self.repo / "README.md").write_text("PR source change\n", encoding="utf-8")
        self.git("add", "README.md")
        self.git("commit", "-m", "source change")
        pr_head_sha = self.git("rev-parse", "HEAD").stdout.strip()

        # main advances after the PR event and a bot refreshes a generated file.
        self.git("checkout", "main")
        target = self.repo / "PREDICCIONES.md"
        target.write_text("updated by main bot\n", encoding="utf-8")
        self.git("add", "PREDICCIONES.md")
        self.git("commit", "-m", "main bot refresh")

        # A synthetic test merge reproduces the old false positive:
        # diff(base...merge-HEAD) includes the generated change from main.
        self.git("checkout", "-b", "test-merge")
        self.git("merge", "--no-ff", "pr", "-m", "synthetic PR merge")
        old_diff = self.git(
            "diff", "--name-only", f"{base_sha}...HEAD", "--", *PROTECTED_FILES
        ).stdout
        self.assertIn("PREDICCIONES.md", old_diff)

        # The event's PR head SHA excludes the unrelated main-side bot commit.
        result = self.run_guard(base_sha, pr_head_sha)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: el PR no toca archivos generados.", result.stdout)

    def test_real_generated_file_changes_in_pr_are_rejected(self):
        base_sha = self.seed_generated_files()
        self.git("checkout", "-b", "pr")

        for path in PROTECTED_FILES:
            target = self.repo / path
            target.write_text("changed by PR\n", encoding="utf-8")
        self.git("add", *PROTECTED_FILES)
        self.git("commit", "-m", "PR changes generated files")
        pr_head_sha = self.git("rev-parse", "HEAD").stdout.strip()

        result = self.run_guard(base_sha, pr_head_sha)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for path in PROTECTED_FILES:
            self.assertIn(path, result.stdout)


if __name__ == "__main__":
    unittest.main()
