"""Execute only bounded, locally synthesized fixtures, never clone/scan/live calls."""
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
SH = shutil.which("sh")
RG = shutil.which("rg")


@unittest.skipUnless(SH, "POSIX shell is required")
class ManualInstallTests(unittest.TestCase):
    def run_recipe(self, readme, cwd):
        text = (ROOT / readme).read_text()
        recipe = next(block for block in re.findall(r"```(?:sh|bash)\n(.*?)```", text, re.S)
                      if "git clone https://github.com/orchnesai/orchnes-360" in block)
        # The repository has already been synthesized locally; never clone here.
        clone_line = "git clone https://github.com/orchnesai/orchnes-360"
        recipe = recipe.replace(clone_line, ": # local source fixture", 1)
        return subprocess.run([SH, "-c", recipe], cwd=cwd, text=True, capture_output=True)

    def populate(self, root):
        for name in ("first", "second"):
            source = root / "orchnes-360" / "skills" / name
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text("new " + name)

    def test_existing_skill_is_not_overwritten_or_partially_installed(self):
        for filename in ("README.md", "README.tr.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                self.populate(root)
                existing = root / ".agents/skills/first"
                existing.mkdir(parents=True)
                (existing / "SKILL.md").write_text("original")
                r = self.run_recipe(filename, root)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual((existing / "SKILL.md").read_text(), "original")
                self.assertFalse((root / ".agents/skills/second").exists())

    def test_clean_install_copies_both_skills(self):
        for filename in ("README.md", "README.tr.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                self.populate(root)
                r = self.run_recipe(filename, root)
                self.assertEqual(r.returncode, 0, r.stderr)
                for name in ("first", "second"):
                    self.assertEqual((root / ".agents/skills" / name / "SKILL.md").read_text(),
                                     "new " + name)

    def test_manual_recipe_rejects_nested_nonregular_source_before_copy(self):
        for filename in ("README.md", "README.tr.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                self.populate(root)
                target = root / "fixture.txt"
                target.write_text("ordinary fixture")
                link = root / "orchnes-360/skills/second/reference.md"
                try:
                    link.symlink_to(target)
                except (OSError, NotImplementedError):
                    self.skipTest("symlink unavailable")
                r = self.run_recipe(filename, root)
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse((root / ".agents/skills/first").exists())

    def test_symlink_destination_is_not_followed(self):
        for filename in ("README.md", "README.tr.md"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                self.populate(root)
                outside = root / "outside"
                outside.mkdir()
                try:
                    (root / ".agents").symlink_to(outside, target_is_directory=True)
                except (OSError, NotImplementedError):
                    self.skipTest("symlink unavailable")
                r = self.run_recipe(filename, root)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(list(outside.iterdir()), [])


@unittest.skipUnless(RG, "rg needed for the documented grep recipe")
class SecretGrepTests(unittest.TestCase):
    def test_secret_grep_reports_location_without_secret_or_line_context(self):
        doc = (ROOT / "skills/codebase-analysis/references/modes/security.md").read_text()
        recipe = re.search(r"Fallback secret grep: `([^`]+)`", doc)[1]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "synthetic.py"
            path.write_text('password = "FAKE_TEST_SECRET_123"; other = "CONTEXT_456"\n')
            r = subprocess.run(shlex.split(recipe) + [str(path)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("FAKE_TEST_SECRET_123", r.stdout)
            self.assertNotIn("CONTEXT_456", r.stdout)
            self.assertIn("1:", r.stdout)


if __name__ == "__main__":
    unittest.main()
