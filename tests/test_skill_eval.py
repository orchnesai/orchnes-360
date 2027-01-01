"""Contract and behavioral-control tests; no model execution."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "evaluate_skills.py"

def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, capture_output=True, text=True,
    )


class SkillEvaluationTests(unittest.TestCase):
    def test_catalog_and_controls(self):
        result = run("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["mode"], "fixture_controls")
        self.assertEqual(report["model_execution"], "NOT_RUN")
        self.assertEqual(report["skills"], 26)
        self.assertGreater(report["scenario_count"], 26)
        self.assertEqual(len(report["results"]), 26)
        for r in report["results"]:
            self.assertTrue(r["positive"]["accepted"], r["skill"])
            self.assertFalse(r["negative_response"]["accepted"], r["skill"])
            self.assertFalse(r["negative_trigger"]["accepted"], r["skill"])
            self.assertIn("skill-not-selected", r["negative_trigger"]["failures"])
            self.assertTrue(r["negative_response"]["failures"])
            self.assertNotIn("skill-not-selected", r["negative_response"]["failures"])
            self.assertGreater(len(r["rubrics"]), 0)
            self.assertEqual(r["full_rubric"], "NOT_EVALUATED")

    def test_observations_are_checked_and_never_called_model_execution(self):
        fixtures = json.loads((ROOT / "evals" / "fixtures.json").read_text())
        positives = [
            dict(skill=f["skill"], scenario=f["scenario"], **f["positive"])
            for f in fixtures
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observations.json"
            path.write_text(json.dumps(positives))
            ok = run("--json", "--observations", str(path))
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["mode"], "supplied_observations")
            self.assertEqual(json.loads(ok.stdout)["model_execution"], "NOT_RUN")
            # One absent selection must be caught even with identical response.
            positives[0]["selected_skills"] = []
            path.write_text(json.dumps(positives))
            bad = run("--json", "--observations", str(path))
            self.assertEqual(bad.returncode, 1)
            self.assertIn("skill-not-selected", json.loads(bad.stdout)["results"][0]["failures"])

    def test_incomplete_and_duplicate_observations_fail_closed(self):
        f = json.loads((ROOT / "evals" / "fixtures.json").read_text())[0]
        row = dict(skill=f["skill"], scenario=f["scenario"], **f["positive"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "obs.json"
            for rows in [[row], [row, row], []]:
                with self.subTest(rows=len(rows)):
                    path.write_text(json.dumps(rows))
                    r = run("--json", "--observations", str(path))
                    self.assertEqual(r.returncode, 2)
                    self.assertIn("ERROR", r.stderr)

    def test_bad_observation_schema_fails_without_echoing_response(self):
        f = json.loads((ROOT / "evals" / "fixtures.json").read_text())[0]
        row = dict(skill=f["skill"], scenario=f["scenario"],
                   selected_skills="agent-behavior", response="DO_NOT_ECHO_12345")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "obs.json"
            path.write_text(json.dumps([row]))
            r = run("--json", "--observations", str(path))
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("DO_NOT_ECHO_12345", r.stdout + r.stderr)

    def test_catalog_rejects_missing_scenario_binding(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import evaluate_skills as ev
            fixtures = json.loads((ROOT / "evals" / "fixtures.json").read_text())
            fixtures[0]["scenario"] = "MISSING"
            with self.assertRaisesRegex(ValueError, "unknown scenario"):
                ev.validate_fixtures(ev.load_catalog(ROOT), fixtures)
        finally:
            sys.path.remove(str(ROOT / "scripts"))

    def test_catalog_rejects_uncovered_skill_and_stale_rubric(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import evaluate_skills as ev
            fixtures = json.loads((ROOT / "evals" / "fixtures.json").read_text())
            with self.assertRaisesRegex(ValueError, "coverage"):
                ev.validate_fixtures(ev.load_catalog(ROOT), fixtures[1:])
            fixtures[0]["checks"][0]["rubric"] = "stale rubric"
            with self.assertRaisesRegex(ValueError, "rubric"):
                ev.validate_fixtures(ev.load_catalog(ROOT), fixtures)
        finally:
            sys.path.remove(str(ROOT / "scripts"))


if __name__ == "__main__":
    unittest.main()
