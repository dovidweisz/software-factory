import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "scripts" / "verify.py"


class AcceptanceTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(directory) / "candidate"
        self.root.mkdir()
        self.git("init", "-q")
        self.manifest = self.root / "checks.json"
        self.attestation_path = Path(directory) / "protected.json"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True).strip()

    def commit(self, script="pass"):
        manifest = dict(
            impacts=["api"],
            escalation=dict(risk="high", reason="Breaking API contract"),
            checks=[dict(id="test", required=True, argv=[sys.executable, "-c", script])],
        )
        self.manifest.write_text(json.dumps(manifest))
        self.git("add", "checks.json")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "fixture")
        revision = self.git("rev-parse", "HEAD")
        self.attestation = dict(
            revision=revision,
            manifest="checks.json",
            implementers=["forge:1"],
            decisions=[
                dict(role=role, principal=f"forge:{number}", revision=revision,
                     decision="approve", source=f"forge:review/{number}")
                for number, role in enumerate(("cohesion", "verification", "backend", "owner"), 2)
            ],
        )

    def gate(self, *options):
        self.attestation_path.write_text(json.dumps(self.attestation))
        result = subprocess.run(
            [sys.executable, str(RUNNER), str(self.manifest), "--trust-manifest",
             "--accept", "--trusted-attestation", str(self.attestation_path), *options],
            capture_output=True, text=True, check=False,
        )
        return result.returncode, json.loads(result.stdout)

    def test_checks_and_acceptance_have_distinct_exit_codes(self):
        self.commit()
        self.assertEqual(self.gate()[0], 0)
        self.attestation["decisions"].pop()
        self.attestation["owner_approval"] = "I approve"
        code, report = self.gate()
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "pass")
        self.assertEqual(report["acceptance_status"], "blocked")
        self.assertEqual(report["review_status"]["owner"], "blocked")

    def test_overlay_pin_requires_matching_protected_input_and_attestation(self):
        pin = "a" * 40
        (self.root / ".factory").mkdir()
        (self.root / ".factory/factory-revision").write_text(pin + "\n")
        self.git("add", ".factory/factory-revision")
        self.commit()
        self.assertEqual(self.gate()[1]["check_status"], "not_run")
        self.assertEqual(self.gate("--factory-revision", pin)[0], 2)
        self.attestation["factory_revision"] = "b" * 40
        self.assertEqual(self.gate("--factory-revision", pin)[0], 2)
        self.assertEqual(self.gate("--factory-revision", "b" * 40)[0], 2)
        self.attestation["factory_revision"] = pin
        code, report = self.gate("--factory-revision", pin)
        self.assertEqual(code, 0)
        self.assertEqual(report["attested_factory_revision"], pin)

    def test_protected_pin_requires_attestation_even_without_tracked_pin(self):
        self.commit()
        pin = "a" * 40
        self.assertEqual(self.gate("--factory-revision", pin)[0], 2)
        self.attestation["factory_revision"] = pin
        self.assertEqual(self.gate("--factory-revision", pin)[0], 0)

    def test_trusted_decisions_cannot_override_required_failure(self):
        self.commit("raise SystemExit(7)")
        code, report = self.gate()
        self.assertEqual(code, 1)
        self.assertEqual(report["acceptance_status"], "fail")

    def test_stale_attestation_or_wrong_manifest_cannot_be_replayed(self):
        self.commit()
        stale = self.attestation
        self.commit("print('new revision')")
        self.attestation = stale
        self.assertEqual(self.gate()[0], 2)
        self.attestation["revision"] = self.git("rev-parse", "HEAD")
        self.assertEqual(self.gate()[0], 2)
        self.attestation["manifest"] = "other.json"
        code, report = self.gate()
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "not_run")

    def test_each_required_review_needs_independence_and_provenance(self):
        self.commit()
        record = self.attestation["decisions"][0]
        self.attestation["implementers"].append("forge:20")
        for changes in (dict(principal=" FORGE:20 "), dict(source=""),
                        dict(decision="request_changes")):
            with self.subTest(changes=changes):
                self.attestation["decisions"][0] = dict(record, **changes)
                code, report = self.gate()
                self.assertEqual(code, 2)
                self.assertEqual(report["review_status"]["cohesion"], "blocked")

    def test_candidate_supplied_attestation_is_rejected(self):
        self.commit()
        self.attestation_path = self.root / "protected.json"
        self.attestation_path.write_text(json.dumps(self.attestation))
        self.git("add", "protected.json")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "candidate attestation")
        self.attestation["revision"] = self.git("rev-parse", "HEAD")
        result = subprocess.run(
            [sys.executable, str(RUNNER), str(self.manifest), "--trust-manifest",
             "--accept", "--trusted-attestation", str(self.attestation_path)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside the candidate checkout", json.loads(result.stdout)["error"])

    def test_dirty_checkout_blocks_before_and_after_checks(self):
        self.commit("from pathlib import Path; Path('generated').touch()")
        code, report = self.gate()
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "pass")
        code, report = self.gate()
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "not_run")


    def test_ignored_outputs_only_allowed_after_checks(self):
        (self.root / ".gitignore").write_text("/build/\n")
        self.git("add", ".gitignore")
        self.commit("from pathlib import Path; Path('build').mkdir(); Path('build/output').touch()")
        self.assertEqual(self.gate("--allow-ignored-output", "build")[0], 0)
        code, report = self.gate("--allow-ignored-output", "build")
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "not_run")

    def test_allowance_does_not_cover_unignored_or_other_ignored_outputs(self):
        (self.root / ".gitignore").write_text("/cache/\n")
        self.git("add", ".gitignore")
        for directory in ("cache", "build"):
            with self.subTest(directory=directory):
                setting = f"from pathlib import Path; Path({directory!r}).mkdir()"
                self.commit(f"{setting}; Path({directory!r}, 'output').touch()")
                code, report = self.gate("--allow-ignored-output", "build")
                self.assertEqual(code, 2)
                self.assertEqual(report["check_status"], "pass")
                (self.root / directory / "output").unlink()
                (self.root / directory).rmdir()

    def test_allowance_does_not_cover_symlinks_or_changed_tracked_files(self):
        (self.root / ".gitignore").write_text("/build/*\n!/build/keep\n")
        (self.root / "build").mkdir()
        (self.root / "build/keep").write_text("tracked")
        self.git("add", ".gitignore", "build/keep")
        self.commit("from pathlib import Path; Path('build/link').symlink_to('../../external')")
        self.assertEqual(self.gate("--allow-ignored-output", "build")[0], 2)
        (self.root / "build/link").unlink()
        self.commit("from pathlib import Path; Path('build/keep').write_text('changed')")
        code, report = self.gate("--allow-ignored-output", "build")
        self.assertEqual(code, 2)
        self.assertEqual(report["check_status"], "pass")

    def test_git_flags_cannot_hide_a_modified_manifest(self):
        self.commit("raise SystemExit(7)")
        original = self.manifest.read_text()
        for flag in ("assume-unchanged", "skip-worktree"):
            with self.subTest(flag=flag):
                self.git("update-index", f"--{flag}", "checks.json")
                self.manifest.write_text(original.replace("raise SystemExit(7)", "pass"))
                self.assertEqual(self.git("status", "--porcelain"), "")
                code, report = self.gate()
                self.assertEqual(code, 2)
                self.assertEqual(report["check_status"], "not_run")
                self.manifest.write_text(original)
                self.git("update-index", f"--no-{flag}", "checks.json")
