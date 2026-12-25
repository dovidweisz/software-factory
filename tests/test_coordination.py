import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts/coordinate.py"


class CoordinationTest(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.directory = directory
        self.repo = directory / "main"
        self.repo.mkdir()
        self.git(self.repo, "init", "-q", "-b", "main")
        self.git(self.repo, "config", "user.name", "Fixture")
        self.git(self.repo, "config", "user.email", "fixture@example.invalid")
        (self.repo / "example.txt").write_text("baseline\n")
        self.commit(self.repo, "test: establish baseline")

    def git(self, repo, *args):
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE, text=True).strip()

    def commit(self, repo, message):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", message)

    def worktree(self, name):
        checkout = self.directory / name
        self.git(self.repo, "worktree", "add", "-qb", name, str(checkout))
        return checkout

    def command(self, repo, *arguments):
        return [sys.executable, "-B", str(TOOL), "--repo", str(repo), *arguments]

    def call(self, repo, *arguments, code=0):
        result = subprocess.run(self.command(repo, *arguments), capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def registration(self, task, area, kind="refactor"):
        common = ["register", task, "--type", kind, "--owner", task + "-session", "--area", area]
        if kind == "refactor":
            common.extend(["--base", "refs/heads/main", "--baseline-evidence", "fixture baseline passed"])
        return common

    def simultaneous(self, left, right):
        processes = [subprocess.Popen(self.command(repo, *args), stdout=subprocess.PIPE, text=True)
                     for repo, args in (left, right)]
        for process in processes:
            process.communicate(timeout=15)
        return sorted(process.returncode for process in processes)

    def test_exclusive_claim_is_atomic_in_two_worktrees(self):
        one, two = self.worktree("first"), self.worktree("second")
        outcomes = self.simultaneous(
            (one, self.registration("first", "module/billing")),
            (two, self.registration("second", "module/billing/invoice")),
        )
        self.assertEqual(outcomes, [0, 2])
        records = self.call(self.repo, "list")
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]["claim_active"])

    def test_independent_refactors_and_overlapping_features_can_each_run(self):
        one, two = self.worktree("one"), self.worktree("two")
        self.assertEqual(self.simultaneous(
            (one, self.registration("one", "module/invoices")),
            (two, self.registration("two", "module/payments")),
        ), [0, 0])
        three, four = self.worktree("three"), self.worktree("four")
        self.assertEqual(self.simultaneous(
            (three, self.registration("three", "module/search", "feature")),
            (four, self.registration("four", "module/search", "feature")),
        ), [0, 0])
        claims = {task["id"]: task["claim_active"] for task in self.call(three, "list")}
        self.assertEqual(claims, dict(one=True, two=True, three=False, four=False))

    def test_feature_defers_and_waits_until_merged_base_is_integrated(self):
        feature, refactor, peer, late = (
            self.worktree(name) for name in ("feature", "refactor", "peer", "late")
        )
        self.call(feature, *self.registration("feature", "module/billing", "feature"))
        request = self.registration("refactor", "module/billing")
        self.call(refactor, *request, code=2)
        self.call(refactor, *request, "--for-task", "feature")
        request = self.registration("peer", "module/billing", "feature")
        self.call(peer, *request, code=2)
        self.call(peer, *request, "--depends-on", "refactor")
        self.call(feature, "ready", "feature", code=2)

        (refactor / "example.txt").write_text("refactored\n")
        self.commit(refactor, "refactor: clarify example")
        completion = ("complete", "refactor", "--owner", "refactor-session", "--evidence", "review fixture")
        self.call(refactor, *completion, code=2)
        self.git(self.repo, "merge", "--no-ff", "-m", "chore: integrate reviewed refactor", "refactor")
        result = self.call(refactor, *completion)
        self.assertEqual(result["status"], "merged")
        self.assertEqual(result["integrated_revision"], self.git(self.repo, "rev-parse", "HEAD"))
        self.assertFalse(next(task for task in self.call(peer, "list") if task["id"] == "refactor")["claim_active"])
        self.call(feature, "ready", "feature", code=2)
        self.git(feature, "merge", "--ff-only", "main")
        self.call(feature, "ready", "feature")
        self.call(peer, "ready", "peer", code=2)
        late_task = self.call(late, *self.registration("late", "module/billing", "feature"))
        self.assertEqual(late_task["dependencies"], ["refactor"])
        self.call(late, "ready", "late", code=2)

    def test_integration_base_rejects_revision_expressions_and_branch_aliases(self):
        refactor = self.worktree("refactor")
        request = self.registration("refactor", "module/billing")
        base_index = request.index("--base") + 1
        self.git(refactor, "symbolic-ref", "refs/heads/alias", "refs/heads/refactor")
        for base in ("refs/heads/refactor^{commit}", "refs/heads/alias"):
            with self.subTest(base=base):
                request[base_index] = base
                self.call(refactor, *request, code=2)
        self.assertEqual(self.call(refactor, "list"), [])

    def test_stale_claim_requires_independent_recovery_and_reacquisition(self):
        one, two = self.worktree("old"), self.worktree("replacement")
        self.call(one, *self.registration("old", "module/search"))
        request = ("recover", "old", "--reviewer", "independent", "--reason", "Confirmed abandoned session")
        self.call(two, *request, code=2)
        with sqlite3.connect(self.repo / ".git/factory-tasks.sqlite3") as database:
            row = database.execute("SELECT record FROM tasks WHERE id = 'old'").fetchone()
            record = json.loads(row[0])
            record["updated_at"] = time.time() - 90000
            database.execute("UPDATE tasks SET record = ? WHERE id = 'old'", (json.dumps(record),))
        self.call(one, "recover", "old", "--reviewer", "old-session", "--reason", "self", code=2)
        self.call(two, *request)
        self.call(two, *self.registration("replacement", "module/search"))
        self.call(one, "renew", "old", "--owner", "old-session", code=2)

    def test_behavioral_regression_fails_existing_verifier(self):
        fixture = self.directory / "pricing"
        shutil.copytree(ROOT / "fixtures/refactor", fixture)
        command = [sys.executable, str(ROOT / "scripts/verify.py"), str(fixture / "checks.json"),
                   "--trust-manifest"]

        def check(exit_code):
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
            return json.loads(result.stdout)["check_status"]

        self.assertEqual(check(0), "pass")
        code = fixture / "pricing.py"
        code.write_text("def quote_cents(unit_price, quantity):\n"
                        "    shipping = 500 if quantity < 3 else 0\n"
                        "    return unit_price * quantity + shipping\n")
        self.assertEqual(check(0), "pass")
        code.write_text(code.read_text().replace("quantity < 3", "quantity <= 3"))
        self.assertEqual(check(1), "fail")


if __name__ == "__main__":
    unittest.main()
