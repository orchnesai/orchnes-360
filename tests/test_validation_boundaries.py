"""Regression fixtures use disposable directories only."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate
import evaluate_skills as ev
sys.path.pop(0)

GOOD = "---\nname: demo\ndescription: Demonstration skill\n---\n# Demo\n"


class ValidationBoundaries(unittest.TestCase):
    def make_repo(self, target):
        root = target / "repo"
        skill = root / "skills" / "demo"
        (skill / "references").mkdir(parents=True)
        (root / "evals").mkdir()
        (skill / "SKILL.md").write_text(GOOD)
        (skill / "references" / "guide.md").write_text("reference")
        (root / "evals" / "demo.md").write_text(
            "# Evals: demo\n\n## D1 — sample\nPrompt: safe\n- [ ] sample rubric\n")
        (root / "README.md").write_text("skills/demo/SKILL.md")
        return root, skill

    def validate_dir(self, root, skill):
        with patch.object(validate, "ROOT", root):
            return validate.check(skill)

    def test_good_skill_still_valid(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            self.assertEqual(self.validate_dir(root, skill), [])
            self.assertIn("demo", ev.load_catalog(root))

    def test_crlf_checkout_is_supported_without_normalizing_hash(self):
        import hashlib
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            evaluation = root / "evals/demo.md"
            raw = evaluation.read_bytes().replace(b"\n", b"\r\n")
            evaluation.write_bytes(raw)
            (skill / "SKILL.md").write_bytes(GOOD.encode().replace(b"\n", b"\r\n"))
            self.assertEqual(self.validate_dir(root, skill), [])
            self.assertEqual(ev.load_catalog(root)["demo"]["eval_sha256"],
                             hashlib.sha256(raw).hexdigest())

    def test_duplicate_key_rejected_in_both_validators(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD.replace("name: demo", "name: bad\nname: demo"))
            self.assertTrue(self.validate_dir(root, skill))
            with self.assertRaises(ValueError):
                ev.load_catalog(root)

    def test_non_delimiter_cannot_close_frontmatter(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD.replace("---\n# Demo", "---not-a-delimiter\n# Demo"))
            self.assertTrue(self.validate_dir(root, skill))

    def test_malformed_ignored_line_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD.replace("name: demo", "name: demo\nmalformed line"))
            self.assertTrue(self.validate_dir(root, skill))

    def test_quoted_blank_description_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD.replace("Demonstration skill", '""'))
            self.assertTrue(self.validate_dir(root, skill))

    def test_quoted_name_and_hash_inside_description_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(
                GOOD.replace("name: demo", 'name: "demo"')
                .replace("Demonstration skill", '"Use label #A for demo"'))
            self.assertEqual(self.validate_dir(root, skill), [])
            self.assertIn("demo", ev.load_catalog(root))

    def test_yaml_nonstring_plain_description_is_rejected(self):
        for value in ("0x10", "0b11", ".5", "2027-01-01 10:20:30"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temp:
                root, skill = self.make_repo(Path(temp))
                (skill / "SKILL.md").write_text(GOOD.replace("Demonstration skill", value))
                self.assertTrue(self.validate_dir(root, skill))

    def test_metadata_must_be_mapping_not_null(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD.replace("---\n# Demo", "metadata:\n---\n# Demo"))
            self.assertTrue(self.validate_dir(root, skill))

    def test_simple_string_metadata_is_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(
                GOOD.replace("---\n# Demo", 'metadata:\n  author: "Demo"\n  version: "1.0"\n---\n# Demo'))
            self.assertEqual(self.validate_dir(root, skill), [])
            self.assertEqual(validate.parse_frontmatter((skill / "SKILL.md").read_text())["metadata"],
                             {"author": "Demo", "version": "1.0"})

    def test_reference_traversal_rejected_even_when_target_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD + "`references/../../../README.md`\n")
            self.assertTrue(self.validate_dir(root, skill))
            with self.assertRaises(ValueError):
                ev.load_catalog(root)

    def test_missing_reference_is_rejected_by_evaluator_too(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text(GOOD + "`references/missing.md`\n")
            self.assertTrue(self.validate_dir(root, skill))
            with self.assertRaises(ValueError):
                ev.load_catalog(root)

    def test_symlink_skill_file_reference_and_eval_rejected(self):
        for relative in ["skills/demo/SKILL.md", "skills/demo/references/guide.md",
                         "evals/demo.md"]:
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as temp:
                parent = Path(temp)
                root, skill = self.make_repo(parent)
                original = root / relative
                outside = parent / "outside"
                outside.write_bytes(original.read_bytes())
                original.unlink()
                try:
                    original.symlink_to(outside)
                except (OSError, NotImplementedError):
                    self.skipTest("symlink unavailable on this platform")
                if relative.endswith("guide.md"):
                    (skill / "SKILL.md").write_text(GOOD + "`references/guide.md`\n")
                self.assertTrue(self.validate_dir(root, skill))
                with self.assertRaises(ValueError):
                    ev.load_catalog(root)

    def test_symlink_directory_rejected_even_if_no_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            root, skill = self.make_repo(parent)
            outside = parent / "outside"
            outside.mkdir()
            try:
                (skill / "external").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlink unavailable on this platform")
            self.assertTrue(self.validate_dir(root, skill))
            with self.assertRaises(ValueError):
                ev.load_catalog(root)

    def test_body_name_does_not_substitute_for_frontmatter(self):
        with tempfile.TemporaryDirectory() as temp:
            root, skill = self.make_repo(Path(temp))
            (skill / "SKILL.md").write_text("# No metadata\nname: demo\n")
            with self.assertRaises(ValueError):
                ev.load_catalog(root)

    def test_empty_catalog_does_not_pass_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "skills").mkdir()
            with patch.object(validate, "ROOT", root), contextlib.redirect_stdout(io.StringIO()):
                self.assertNotEqual(validate.main(), 0)

    def test_deep_json_errors_use_documented_exit_2_without_traceback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "deep.json"
            path.write_text("[" * 10000 + "0" + "]" * 10000)
            r = subprocess.run([sys.executable, str(ROOT / "scripts/evaluate_skills.py"),
                                "--observations", str(path)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
