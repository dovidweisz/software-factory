import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.base / "target"
        self.target.mkdir()
        self.git(self.target, "init", "-q")
        self.exclude = self.target / ".git/info/exclude"
        self.source = self.base / "source"
        self.source.mkdir()
        self.git(self.source, "init", "-q")
        for file in (
            "factory/constitution.md", "factory/owner.md", "factory/workflow.md",
            "factory/catalog.md", "factory/onboarding.md", "factory/templates/project.md",
            "factory/templates/obsolete.md", "scripts/verify.py",
            ".codex/agents/ux.toml", ".agents/skills/factory-ux/SKILL.md",
        ):
            path = self.source / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('name = "ux"\n' if file.endswith(".toml") else file)
        self.v1 = self.commit(self.source)
        (self.source / "factory/templates/obsolete.md").unlink()
        (self.source / "factory/workflow.md").write_text("second version")
        for script in ("check_commits.py", "coordinate.py"):
            (self.source / "scripts" / script).write_text("# fixture tool")
        self.v2 = self.commit(self.source)
        self.enterContext(patch.object(install, "SOURCE", self.source))
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def git(self, root, *args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    def commit(self, root):
        self.git(root, "add", "-A")
        self.git(root, "-c", "user.name=Factory Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "fixture release")
        return self.git(root, "rev-parse", "HEAD")

    def run_cli(self, operation, revision=None, apply=False):
        args = ["install.py", operation, str(self.target)]
        if revision:
            args.extend(["--revision", revision])
        if apply:
            args.append("--apply")
        with patch.object(sys, "argv", args):
            return install.main()

    def test_preview_install_status_and_repeat(self):
        self.assertEqual(self.run_cli("install", self.v1), 0)
        self.assertEqual(list(self.target.iterdir()), [self.target / ".git"])
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        manifest = self.target / install.MANIFEST
        inventory = json.loads(manifest.read_text())
        self.assertEqual(inventory["version"], self.v1)
        self.assertIn(".codex/agents/factory-ux.toml", inventory["files"])
        self.assertEqual((self.target / ".codex/agents/factory-ux.toml").read_text(),
                         'name = "factory-ux"\n')
        stamp = manifest.stat().st_mtime_ns
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        self.assertEqual(manifest.stat().st_mtime_ns, stamp)
        self.assertEqual(self.run_cli("status"), 0)

    def test_exclusions_are_automatic_literal_and_preserve_unrelated_bytes(self):
        original = b"# local rules\r\n/local-note"
        self.exclude.write_bytes(original)
        self.exclude.chmod(0o640)
        (self.target / "local-note").write_text("workspace note")
        (self.target / ".gitignore").write_text("/personal\n")
        self.commit(self.target)
        self.assertEqual(self.run_cli("install", self.v1), 0)
        self.assertIn("Would update Git info/exclude", self.output.getvalue())
        self.assertEqual(self.exclude.read_bytes(), original)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        managed = json.loads((self.target / install.MANIFEST).read_text())["files"]
        entries = [f"/{file}".encode() for file in sorted([*managed, install.MANIFEST])]
        self.assertEqual(self.exclude.read_bytes().splitlines()[:-2],
                         [install.EXCLUDE_BEGIN, *entries, install.EXCLUDE_END])
        self.assertEqual(self.git(self.target, "status", "--porcelain"), "")
        self.assertEqual(self.exclude.stat().st_mode & 0o777, 0o640)

        later = b"\n/later-local-note\n"
        with self.exclude.open("ab") as file:
            file.write(later)
        self.assertEqual(self.run_cli("uninstall", apply=True), 0)
        self.assertEqual(self.exclude.read_bytes(), original + later)
        self.assertEqual((self.target / "local-note").read_text(), "workspace note")
        self.assertEqual((self.target / ".gitignore").read_text(), "/personal\n")

    def test_edited_managed_section_blocks_mutation(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        modified = self.exclude.read_bytes().replace(install.EXCLUDE_END,
                                                     b"/other\n" + install.EXCLUDE_END)
        self.exclude.write_bytes(modified)
        self.assertEqual(self.run_cli("upgrade", self.v2, apply=True), 1)
        self.assertEqual(self.run_cli("uninstall", apply=True), 1)
        self.assertEqual(self.exclude.read_bytes(), modified)
        self.assertTrue((self.target / install.MANIFEST).exists())

    def test_project_negation_conflict_rolls_install_back(self):
        ignore = self.target / ".gitignore"
        ignore.write_text("!/.factory-runtime/manifest.json\n")
        self.commit(self.target)
        original = self.exclude.read_bytes()
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertIn("project ignore rules expose", self.errors.getvalue())
        self.assertEqual(self.exclude.read_bytes(), original)
        self.assertEqual(ignore.read_text(), "!/.factory-runtime/manifest.json\n")
        self.assertEqual(self.git(self.target, "status", "--porcelain"), "")

    def test_exclude_symlink_blocks_before_payload_writes(self):
        unrelated = self.base / "unrelated"
        unrelated.write_text("outside repository")
        self.exclude.unlink()
        self.exclude.symlink_to(unrelated)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertEqual(unrelated.read_text(), "outside repository")
        self.assertFalse((self.target / install.MANIFEST).exists())

    def test_strict_status_checks_project_pin_and_installed_bytes(self):
        self.assertEqual(self.run_cli("status", self.v1), 1)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        self.assertEqual(self.run_cli("status", self.v1), 0)
        self.assertEqual(self.run_cli("status", self.v2), 1)
        (self.target / ".factory-runtime/scripts/verify.py").write_text("unauthorized")
        self.assertEqual(self.run_cli("status", self.v1), 1)
        self.assertIn("modified or missing managed files", self.errors.getvalue())

    def test_status_reports_unowned_factory_discovery_file_without_removing_it(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        path = self.target / ".codex/agents/factory-unowned.toml"
        path.write_text("unowned role")
        self.assertEqual(self.run_cli("status", self.v1), 1)
        self.assertIn("factory-namespaced files missing from inventory", self.errors.getvalue())
        self.assertEqual(self.run_cli("uninstall", apply=True), 0)
        self.assertEqual(path.read_text(), "unowned role")

    def test_upgrade_removes_obsolete_file_and_can_return_to_old_pin(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        obsolete = self.target / ".factory-runtime/factory/templates/obsolete.md"
        self.assertEqual(self.run_cli("upgrade", self.v2), 0)
        self.assertTrue(obsolete.exists())
        self.assertEqual(self.run_cli("upgrade", self.v2, apply=True), 0)
        self.assertFalse(obsolete.exists())
        self.assertNotIn(b"/.factory-runtime/factory/templates/obsolete.md\n", self.exclude.read_bytes())
        for script in ("check_commits.py", "coordinate.py"):
            self.assertTrue((self.target / ".factory-runtime/scripts" / script).is_file())
        self.assertEqual((self.target / ".factory-runtime/factory/workflow.md").read_text(), "second version")
        self.assertEqual(self.run_cli("upgrade", self.v1, apply=True), 0)
        self.assertTrue(obsolete.is_file())
        self.assertFalse((self.target / ".factory-runtime/scripts/coordinate.py").exists())
        self.assertEqual(self.run_cli("status"), 0)

    def test_existing_project_and_other_discovery_files_survive_uninstall(self):
        paths = ("AGENTS.md", ".factory/project.md", ".factory/decisions/001.md",
                 ".factory/exceptions/001.md", ".factory/debt.md", "checks.json",
                 ".codex/agents/application.toml", ".agents/skills/application/SKILL.md")
        for name in paths:
            path = self.target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"project: {name}")
        self.commit(self.target)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        self.assertEqual(self.run_cli("uninstall"), 0)
        self.assertTrue((self.target / install.MANIFEST).exists())
        self.assertEqual(self.run_cli("uninstall", apply=True), 0)
        self.assertFalse((self.target / install.MANIFEST).exists())
        for name in paths:
            self.assertEqual((self.target / name).read_text(), f"project: {name}")
        self.assertEqual(self.git(self.target, "status", "--porcelain"), "")

    def test_drift_blocks_status_upgrade_and_uninstall(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        path = self.target / ".factory-runtime/factory/workflow.md"
        path.write_text("local edits")
        self.assertEqual(self.run_cli("status"), 1)
        self.assertEqual(self.run_cli("upgrade", self.v2, apply=True), 1)
        self.assertEqual(self.run_cli("uninstall", apply=True), 1)
        self.assertEqual(path.read_text(), "local edits")

    def test_missing_manifest_does_not_hide_a_partial_installation(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        (self.target / install.MANIFEST).unlink()
        self.assertEqual(self.run_cli("status"), 1)
        self.assertEqual(self.run_cli("uninstall", apply=True), 1)
        self.assertTrue((self.target / ".factory-runtime/scripts/verify.py").is_file())

    def test_manifest_tampering_cannot_claim_an_unowned_path(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        path = self.target / install.MANIFEST
        manifest = json.loads(path.read_text())
        manifest["files"]["AGENTS.md"] = "fake digest"
        path.write_bytes(install.json_bytes(manifest))
        self.assertEqual(self.run_cli("uninstall", apply=True), 1)

    def test_conflicts_are_detected_before_writes(self):
        conflict = self.target / ".codex/agents/factory-ux.toml"
        conflict.parent.mkdir(parents=True)
        conflict.write_text("user file")
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertEqual(conflict.read_text(), "user file")
        self.assertFalse((self.target / ".factory-runtime").exists())
        self.commit(self.target)
        conflict.unlink()
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertFalse(conflict.exists())

    def test_staged_removal_cannot_make_a_project_file_installable(self):
        path = self.target / ".codex/agents/factory-ux.toml"
        path.parent.mkdir(parents=True)
        path.write_text("project file")
        self.commit(self.target)
        self.git(self.target, "rm", str(path))
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertFalse(path.exists())

    def test_git_replace_cannot_substitute_pinned_payload(self):
        self.git(self.source, "replace", self.v1, self.v2)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        workflow = self.target / ".factory-runtime/factory/workflow.md"
        self.assertEqual(workflow.read_text(), "factory/workflow.md")
        self.assertEqual(self.run_cli("status"), 0)

    def test_symlink_blocks_without_writing_through_it(self):
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        (self.target / ".factory-runtime").symlink_to(elsewhere, target_is_directory=True)
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 1)
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_interrupted_upgrade_can_roll_back_or_preserve_later_edits(self):
        self.assertEqual(self.run_cli("install", self.v1, apply=True), 0)
        original = install.replace
        old_exclusions = self.exclude.read_bytes()
        failure = "simulated interruption"

        def interrupt(root, scratch, name, before, after):
            if name.endswith("workflow.md"):
                raise OSError(failure)
            original(root, scratch, name, before, after)

        with patch.object(install, "replace", side_effect=interrupt):
            self.assertEqual(self.run_cli("upgrade", self.v2, apply=True), 1)
        obsolete = self.target / ".factory-runtime/factory/templates/obsolete.md"
        self.assertFalse(obsolete.exists())
        self.assertNotEqual(self.exclude.read_bytes(), old_exclusions)
        self.assertEqual(self.run_cli("status"), 1)
        self.assertEqual(self.run_cli("rollback"), 0)
        self.assertFalse(obsolete.exists())

        obsolete.write_text("someone's new file")
        self.assertEqual(self.run_cli("rollback", apply=True), 1)
        self.assertEqual(obsolete.read_text(), "someone's new file")
        obsolete.unlink()
        self.assertEqual(self.run_cli("rollback", apply=True), 0)
        self.assertTrue(obsolete.exists())
        self.assertEqual(self.exclude.read_bytes(), old_exclusions)
        self.assertEqual(self.run_cli("status"), 0)
        self.assertEqual(self.run_cli("upgrade", self.v2, apply=True), 0)


if __name__ == "__main__":
    unittest.main()
