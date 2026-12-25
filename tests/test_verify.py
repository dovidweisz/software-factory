import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "verify.py"


class VerifyTest(unittest.TestCase):
    def run_manifest(self, impacts, checks, trust=True, **fields):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "checks.json"
            manifest.write_text(json.dumps(dict(impacts=impacts, checks=checks, **fields)))
            command = [sys.executable, str(RUNNER), str(manifest)]
            if trust:
                command.append("--trust-manifest")
            completed = subprocess.run(command, capture_output=True, text=True, check=False)
            return completed.returncode, json.loads(completed.stdout), completed.stderr

    def check(self, *argv, required=True, **options):
        return dict(id="sample", required=required, argv=list(argv), **options)

    def test_ui_runs_in_manifest_directory_and_routes_without_backend(self):
        check = self.check(sys.executable, "-c",
                           "from pathlib import Path; assert Path('checks.json').is_file(); print('ok')")
        code, report, log = self.run_manifest(["ui"], [check])
        self.assertEqual(code, 0)
        self.assertIn("ok", log)
        self.assertEqual(report["risk"], "low")
        self.assertEqual(report["skills"], ["factory-ux"])
        self.assertEqual(report["acceptance_status"], "not_evaluated")

    def test_schema_failure_blocks_approval_and_routes_backend(self):
        failing = self.check(sys.executable, "-c", "raise SystemExit(7)")
        code, report, _ = self.run_manifest(["schema"], [failing])
        self.assertEqual(code, 1)
        self.assertEqual(report["risk"], "high")
        self.assertEqual(report["skills"], ["factory-backend"])
        self.assertEqual(report["checks"][0]["exit_code"], 7)
        self.assertEqual(report["acceptance_status"], "not_evaluated")

    def test_missing_required_tool_blocks_and_optional_skip_is_visible(self):
        missing = self.check("factory-test-inexistent-executable")
        skip = dict(self.check("also-missing", required=False, skip_reason="Optional tool"), id="optional")
        code, report, _ = self.run_manifest(["behavior"], [missing, skip])
        self.assertEqual(code, 2)
        self.assertEqual(report["risk"], "standard")
        self.assertEqual([result["status"] for result in report["checks"]], ["blocked", "skipped"])

    def test_timeout_blocks(self):
        check = self.check(sys.executable, "-c", "import time; time.sleep(10)", timeout_seconds=0.1)
        code, report, _ = self.run_manifest(["behavior"], [check])
        self.assertEqual(code, 2)
        self.assertEqual(report["checks"][0]["reason"], "Check timed out")

    def test_required_skip_blocks(self):
        check = self.check(sys.executable, "-c", "pass", skip_reason="Not run")
        code, report, _ = self.run_manifest(["behavior"], [check])
        self.assertEqual(code, 2)
        self.assertEqual(report["checks"][0]["status"], "skipped")

    def test_untrusted_manifest_does_not_execute(self):
        check = self.check(sys.executable, "-c", "print('must not run')")
        code, report, log = self.run_manifest(["ui"], [check], trust=False)
        self.assertEqual(code, 2)
        self.assertIn("--trust-manifest", report["error"])
        self.assertNotIn("must not run", log)

    def test_backend_api_and_sql_without_schema_select_specialist(self):
        check = self.check(sys.executable, "-c", "pass")
        for impact in ("backend", "api", "sql"):
            with self.subTest(impact=impact):
                code, report, _ = self.run_manifest([impact], [check])
                self.assertEqual(code, 0)
                self.assertEqual(report["risk"], "standard")
                self.assertEqual(report["skills"], ["factory-backend"])
                self.assertIn("backend", report["required_reviews"])

    def test_explicit_escalation_raises_risk_without_loading_unrelated_skills(self):
        check = self.check(sys.executable, "-c", "pass")
        high = dict(risk="high", reason="Breaking product behavior")
        _, report, _ = self.run_manifest(["ui"], [check], escalation=high)
        self.assertEqual(report["risk"], "high")
        self.assertEqual(report["skills"], ["factory-ux"])

        standard = dict(risk="standard", reason="Review requested")
        _, report, _ = self.run_manifest(["schema"], [check], escalation=standard)
        self.assertEqual(report["risk"], "high")

        code, report, _ = self.run_manifest(["ui"], [check], escalation={"risk": "high"})
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "not_run")

    def test_invalid_manifest_runs_no_checks(self):
        check = self.check(sys.executable, "-c", "print('must not run')")
        code, report, log = self.run_manifest(["ui"], [check, check])
        self.assertEqual(code, 2)
        self.assertIn("unique", report["error"])
        self.assertNotIn("must not run", log)


if __name__ == "__main__":
    unittest.main()
