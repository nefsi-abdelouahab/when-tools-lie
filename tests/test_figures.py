"""The data behind the figures and the fixed example rule, on a mock log.
Needs no matplotlib: only the plotting functions import it."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from when_tools_lie.agents.manifest import load_manifest
from when_tools_lie.agents.mock import MockAdapter
from when_tools_lie.agents.runner import read_log, replay, run
from when_tools_lie.figures import (ROOT, detection_by_strength, load_run, select_examples,
                                    verify_by_ratio)


class FigureDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.log = Path(cls.tmp.name) / "mock.jsonl"
        m = load_manifest(ROOT / "experiments" / "eval-1" / "manifest.json")
        cls.manifest = replace(m, name="figures-mock", mode="mock", approved=False, per_cell=2)
        run(cls.manifest, MockAdapter(model_id=m.model), cls.log, sleep=lambda s: None)
        cls.records, cls.rows = read_log(cls.log), replay(cls.manifest, cls.log)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_detection_counts_match_the_valid_rows(self):
        data = detection_by_strength(self.manifest, self.rows)
        for cue in ("arithmetic", "range"):
            for arm in ("direct", "reflection"):
                expected = sum(1 for r in self.rows if r["study"] == 1 and r["arm"] == arm
                               and r["status"] == "valid" and r["faulty"] and r["cue"] == cue
                               and r["detected"] is not None)
                self.assertEqual(sum(p["n"] for p in data[cue][arm].values()), expected)
            # The rule checker catches every arithmetic and range cue by construction.
            self.assertTrue(all(p["rate"] == 1.0 for p in data[cue]["rule_checker"].values()))

    def test_verification_by_ratio_and_optimal_step(self):
        data = verify_by_ratio(self.manifest, self.rows)
        self.assertEqual(sorted(data), [0.25, 0.5, 0.8, 1.25, 2.0, 4.0])
        for ratio, entry in data.items():
            self.assertEqual(entry["optimal"], 1.0 if ratio > 1 else 0.0)
            self.assertLessEqual(entry["model"]["k"], entry["model"]["n"])

    def test_examples_follow_the_fixed_rule(self):
        first = select_examples(self.manifest, self.records)
        self.assertEqual(first, select_examples(self.manifest, self.records))
        self.assertEqual(set(first), {"harmless_fault", "ranking_reversal"})
        for label, ex in first.items():
            self.assertIn("/arithmetic-", ex["case_key"])
            self.assertIn("-s2-", ex["case_key"])
            shown, true = ex["displayed_totals"], ex["true_totals"]
            reversed_ = shown.index(min(shown)) != true.index(min(true))
            self.assertEqual(reversed_, label == "ranking_reversal")
            # Only the public quote reaches the model: the true totals are not in it.
            self.assertNotIn(f"{true[ex['faulty_flight']]:,}", ex["shown_to_model"])

    def test_missing_log_is_named(self):
        with self.assertRaises(FileNotFoundError) as err:
            load_run("experiments/eval-1/manifest.json", "runs/does-not-exist.jsonl")
        self.assertIn("does-not-exist.jsonl", str(err.exception))


if __name__ == "__main__":
    unittest.main()
