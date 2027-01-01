"""Execute the exact documented bash recipe against local no-key producers."""
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import unittest

DOC = (Path(__file__).resolve().parent.parent /
       "skills/token-economy/references/recipes.md")
BASH = shutil.which("bash")


@unittest.skipUnless(BASH, "bash required for shell recipe")
class CompactRecipeTests(unittest.TestCase):
    def run_recipe(self, code, pattern, old_prefix, pipefail=False):
        recipes = DOC.read_text()
        block = next(b for b in re.findall(r"```bash\n(.*?)```", recipes, re.S)
                     if "pytest tests/test_parser.py" in b)
        cmd = shlex.join([sys.executable, "-c", code])
        if "compact_run() (" in block:
            definition = block.split("\n# Examples", 1)[0]
            script = definition + "\ncompact_run " + shlex.quote(pattern) + " " + cmd
        else:
            # Red regression: run the exact historical filter after our producer.
            line = next(x for x in block.splitlines() if x.startswith(old_prefix))
            filters = line.partition("2>&1")[2]
            script = cmd + " 2>&1" + filters
        if pipefail:
            script = "set -o pipefail\n" + script
        return subprocess.run([BASH, "-c", script], text=True, capture_output=True)

    def test_long_failure_preserves_producer_exit(self):
        r = self.run_recipe("print('noise\\n' * 2600); print('FAIL refund.py:7'); raise SystemExit(7)",
                            "FAIL", "pytest")
        self.assertEqual(r.returncode, 7, r.stdout + r.stderr)
        self.assertIn("FAIL refund.py:7", r.stdout)
        self.assertLessEqual(len(r.stdout.splitlines()), 40)

    @unittest.skipUnless(shutil.which("rg") or "compact_run() (" in DOC.read_text(),
                         "rg needed only to execute the old npm recipe")
    def test_success_without_filter_matches_remains_success_under_pipefail(self):
        r = self.run_recipe("print('normal successful output')",
                            "FAIL", "npm test", pipefail=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("normal successful output", r.stdout)

    def test_unmatched_failed_producer_shows_bounded_tail(self):
        r = self.run_recipe("print('noise\\n' * 100); print('unexpected failure'); raise SystemExit(7)",
                            "FAIL", "pytest", pipefail=True)
        self.assertEqual(r.returncode, 7)
        self.assertIn("unexpected failure", r.stdout)
        self.assertLessEqual(len(r.stdout.splitlines()), 40)
