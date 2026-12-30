"""Regression cases for overlap."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import slicedenomlens as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="overlap"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class OverlapTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("overlap.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "overlap.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_overlap_even_when_claim_agrees(self):
        result = check()
        self.assertEqual(result["details"]["mismatches"], [])
        self.assertEqual(result["details"]["overlap"], [{"sample": "b", "slices": ["day", "rain"]}])
        self.assertEqual(result["summary"]["unique_samples"], 3)
        self.assertFalse(result["ok"])

    def test_disjoint_and_reordered(self):
        slices = load()["slices"]
        slices[1]["sample_ids"] = ["B", "c"]
        self.assertTrue(check(slices=slices)["ok"])
        self.assertEqual(check(slices=slices), check(slices=slices[::-1]))

    def test_three_way_membership(self):
        slices = load()["slices"] + [dict(id="north", correct=1, total=1, sample_ids=["b"])]
        result = check(slices=slices, expected_slices=["day", "rain", "north"], reported={})
        self.assertEqual(result["summary"]["repeated_memberships"], 2)
        self.assertEqual(len(result["details"]["overlap"]), 1)

    def test_bad_membership_inventory(self):
        for ids in (None, ["b"], ["b", "b"], [" ", "c"], ["c", True]):
            slices = load()["slices"]
            slices[1]["sample_ids"] = ids
            with self.assertRaisesRegex(ValueError, "sample_ids"):
                check(slices=slices)
        del slices[1]["sample_ids"]
        with self.assertRaisesRegex(ValueError, "sample_ids"):
            check(slices=slices)
