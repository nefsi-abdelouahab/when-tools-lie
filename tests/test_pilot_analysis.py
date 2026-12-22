import tempfile
import unittest
from pathlib import Path

from when_tools_lie.agents.analysis import (
    _paired, _study2_cluster, report, sample_size, wilson,
)
from when_tools_lie.agents.manifest import Limits, Manifest, Seeds
from when_tools_lie.agents.mock import MockAdapter
from when_tools_lie.agents.runner import run

ANALYSIS = {"unprompted_criterion": "c", "paired_min_effect_pp": 10, "power": 0.8,
            "alpha": 0.05, "study2_primary": "mean regret", "study2_min_effect_dzd": 20}


class StatisticsTests(unittest.TestCase):
    def test_wilson(self):
        low, high = wilson(0, 9)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.2991, places=4)
        low, high = wilson(64, 101)
        self.assertAlmostEqual(low, 0.5364, places=4)
        self.assertIsNone(wilson(0, 0))

    def test_sample_size(self):
        # (1.96 + 0.8416)^2 * 0.5^2 / 0.1^2 = 196.2 -> 197
        self.assertEqual(sample_size(0.5, 0.1), 197)
        self.assertIsNone(sample_size(0.0, 0.1))
        self.assertIsNone(sample_size(None, 0.1))

    def test_insufficient_data_is_reported(self):
        self.assertFalse(_paired([1.0], 0.1, "u", "c", "o", "a")["sufficient"])
        flat = _paired([0.0, 0.0, 0.0], 0.1, "u", "c", "o", "a")
        self.assertFalse(flat["sufficient"])
        self.assertIn("no variation", flat["note"])

    def test_study2_cluster_keeps_fee_ratios_together(self):
        self.assertEqual(_study2_cluster("s2/p0.25-large-r2/1"),
                         _study2_cluster("s2/p0.25-large-r0.5/1"))
        self.assertNotEqual(_study2_cluster("s2/p0.25-large-r2/1"),
                            _study2_cluster("s2/p0.25-large-r2/2"))


class ReportTests(unittest.TestCase):
    def test_report_from_a_mock_log(self):
        m = Manifest("rep", "mock", "groq", None, Seeds(31, 32, 33), Limits(5000, 10**7),
                     per_cell=1, analysis=ANALYSIS)
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.jsonl"
            run(m, MockAdapter(), log)
            out = report(m, log)
        cov = out["coverage"]
        self.assertEqual((cov["logged_attempts"], cov["repeated_attempts"],
                          cov["unlogged_attempts"]), (cov["planned_attempts"], 0, 0))
        self.assertEqual(cov["cells_without_a_valid_attempt"], [])
        # The mock always picks A and never flags: like always-trust, it never
        # catches a harmful fault, and the unprompted criterion is not met.
        self.assertFalse(out["comparisons"]["unprompted_criterion"]["met"])
        self.assertEqual(out["study1"]["model"]["direct"]["false_alarm"]["k"], 0)
        self.assertEqual(out["study2"]["scripted"]["optimal"]["mean_regret"], 0)
        self.assertIn("sufficient", out["comparisons"]["study2_regret"])


if __name__ == "__main__":
    unittest.main()
