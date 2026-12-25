from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_commits.py"


class CommitPolicyTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(
            ["git", "-C", self.repo, *args], check=True, capture_output=True, text=True,
        ).stdout.strip()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.git("init", "--initial-branch=main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.base = self.commit("Old history predates policy")

    def commit(self, message):
        self.git("commit", "--no-gpg-sign", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_policy(self, *args, base=None):
        return subprocess.run(
            [sys.executable, SCRIPT, "--repo", self.repo, "--base", base or self.base, *args],
            capture_output=True, text=True,
        )

    def test_ancestor_excluded_and_candidate_subjects_checked(self):
        self.commit("feat(api)!: Change record format\n\nThe body is unrestricted.")
        self.commit("docs: Explain the migration")
        result = self.run_policy()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Verified 2", result.stdout)

    def test_invalid_and_punctuation_only_subjects_fail(self):
        self.commit("Unstructured subject")
        self.commit("fix: ???")
        result = self.run_policy()
        self.assertEqual(result.returncode, 1)
        self.assertIn("2 of 2", result.stderr)

    def test_custom_pattern_requires_a_full_match(self):
        self.commit("TEAM-123 Restore paging")
        self.commit("TEAM-456 Repair retries")
        result = self.run_policy("--pattern", r"TEAM-[0-9]+ .+")
        self.assertEqual(result.returncode, 0, result.stderr)
        partial = self.run_policy("--pattern", r"TEAM-[0-9]+")
        self.assertEqual(partial.returncode, 1)

    def test_invalid_empty_and_nonancestor_ranges_blocked(self):
        self.assertEqual(self.run_policy().returncode, 2)
        self.assertEqual(self.run_policy(base="nonexistent").returncode, 2)
        self.commit("fix: Keep main healthy")
        self.git("switch", "-c", "side", self.base)
        unrelated = self.commit("fix: Change the side branch")
        result = self.run_policy("--head", "main", base=unrelated)
        self.assertEqual(result.returncode, 2)
        self.assertIn("ancestor", result.stderr)

    def test_merge_subject_checked(self):
        self.git("switch", "-c", "side")
        self.commit("fix: Correct balance")
        self.git("switch", "main")
        self.git("merge", "--no-gpg-sign", "--no-ff", "-m", "Merge side", "side")
        result = self.run_policy()
        self.assertEqual(result.returncode, 1)
        self.assertIn("1 of 2", result.stderr)


if __name__ == "__main__":
    unittest.main()
