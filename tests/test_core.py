import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from slicedenomlens import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "slicedenomlens",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "slicedenomlens", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_micro_macro_distinct(self):
        r = analyze(GOOD, ROOT)["summary"]
        self.assertAlmostEqual(r["micro"], 10 / 12)
        self.assertAlmostEqual(r["macro"], 0.7)

    def test_missing(self):
        self.assertEqual(analyze(BAD, ROOT)["details"]["missing"], ["c"])

    def test_weighted(self):
        x = {
            "expected_slices": ["a", "b"],
            "slices": [
                {"id": "a", "correct": 0, "total": 1, "weight": 1},
                {"id": "b", "correct": 1, "total": 1, "weight": 3},
            ],
        }
        self.assertAlmostEqual(analyze(x, ROOT)["summary"]["weighted"], 0.75)

    def test_duplicate_slice_rejected(self):
        with self.assertRaises(ValueError):
            analyze(
                {"expected_slices": ["a"], "slices": [{"id": "a", "total": 1, "correct": 1}] * 2},
                ROOT,
            )
