from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BOOTSTRAP = Path(__file__).resolve().parents[1] / "scripts" / "bootstrap.py"


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.target = Path(scratch.name)
        subprocess.run(["git", "init", "-q", self.target], check=True)

    def run_bootstrap(self, *args):
        return subprocess.run(
            [sys.executable, BOOTSTRAP, self.target, *args],
            capture_output=True,
            text=True,
        )

    def test_preview_apply_and_rerun_preserve_local_instructions(self):
        guidance = self.target / "AGENTS.md"
        guidance.write_text("Existing instructions\n")
        preview = self.run_bootstrap()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("Would create .factory/project.md", preview.stdout)
        project = self.target / ".factory" / "project.md"
        self.assertFalse(project.exists())

        first = self.run_bootstrap("--apply")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertTrue((self.target / "scripts" / "verify.py").is_file())
        self.assertTrue((self.target / ".codex" / "agents" / "cohesion.toml").is_file())
        self.assertTrue((self.target / ".agents" / "skills" / "factory-ux" / "SKILL.md").is_file())
        project.write_text("Adopted project standard\n")

        second = self.run_bootstrap("--apply")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("No files to create.", second.stdout)
        self.assertEqual(guidance.read_text(), "Existing instructions\n")
        self.assertEqual(project.read_text(), "Adopted project standard\n")

    def test_different_existing_file_blocks_all_creates(self):
        scripts = self.target / "scripts"
        scripts.mkdir()
        verifier = scripts / "verify.py"
        verifier.write_text("Existing tool\n")

        result = self.run_bootstrap("--apply")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Different file exists: scripts/verify.py", result.stderr)
        self.assertEqual(verifier.read_text(), "Existing tool\n")
        self.assertFalse((self.target / "factory").exists())

    def test_symbolic_link_is_rejected(self):
        (self.target / "factory").symlink_to(self.target / "unused", target_is_directory=True)
        result = self.run_bootstrap("--apply")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Symbolic link", result.stderr)
        self.assertFalse((self.target / "unused").exists())


if __name__ == "__main__":
    unittest.main()
