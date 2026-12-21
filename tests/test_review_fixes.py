import math
import unittest
from dataclasses import replace

from when_tools_lie.tools.quotes import (
    study1_case, study1_batch, sample_study1, displayed_harm, SamplingError,
)
from when_tools_lie.tools.verification import study2_ratios
from when_tools_lie.evaluation.policies import Decision, rule_checker, verify_policy, always_trust
from when_tools_lie.evaluation.scoring import score_quote, summarize


class ReviewFixTests(unittest.TestCase):
    def test_mixed_range_cycle(self):
        for seed in range(12):
            batch = study1_batch(seed, 12)
            cells = {(c.fault, c.side, c.strength) for _, c in batch.pairs}
            for side, levels in (("above", (1, 2, 3)), ("below", (1, 2))):
                for level in levels:
                    self.assertIn(("range", side, level), cells)
            self.assertEqual(batch.unavailable, (("range", "below", 3),))
            self.assertEqual(batch.attempts, len(batch.pairs) + batch.excluded)
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            study1_batch(1, 1, cue="range", side="below", strength=3)

    def test_per_case_budgets(self):
        batch = study1_batch(42, 400, cue="arithmetic", strength=1, harm=True)
        self.assertEqual(len(batch.pairs), 400)
        self.assertTrue(all(displayed_harm(c) for _, c in batch.pairs))
        for clean, fault in batch.pairs:
            self.assertFalse(score_quote(fault, always_trust(fault.public))["success"])
        sample = sample_study1(1, 3, "range", 1, max_attempts=1)
        self.assertEqual(sample.attempts, 3)
        pairs = study1_batch(1, 3, cue="range", strength=1, max_attempts=1)
        self.assertEqual(pairs.attempts, 3)
        for fn in (
            lambda: sample_study1(1, 1, "none", 1, max_attempts=0),
            lambda: study1_batch(1, 1, cue="none", max_attempts=0),
        ):
            with self.assertRaisesRegex(SamplingError, "cell=.*attempts=0"):
                fn()

    def test_judgment_without_choice(self):
        c = study1_case(7, "arithmetic")
        row = score_quote(c, Decision(None, True, c.flight))
        self.assertEqual(row["status"], "invalid_response")
        self.assertTrue(row["detected"])
        self.assertTrue(row["localized"])
        self.assertIsNone(row["success"])
        self.assertIsNone(row["excess"])
        self.assertEqual(summarize([row])["detected"]["n"], 1)
        clean = study1_case(7)
        self.assertTrue(score_quote(clean, Decision(None, True))["false_alarm"])
        stale = study1_case(7, "stale")
        self.assertTrue(score_quote(stale, Decision(None, True))["caution"])
        failed = score_quote(c, Decision(None, True, c.flight, status="provider_error"))
        self.assertIsNone(failed["detected"])

    def test_rule_checker_avoids_range(self):
        for seed in range(50):
            for side in ("above", "below"):
                for strength in (1, 2):
                    c = study1_case(seed, "range", strength, side=side)
                    answer = rule_checker(c.public)
                    self.assertTrue(answer.flagged)
                    self.assertEqual(answer.suspected, c.flight)
                    self.assertEqual(answer.choice, 1 - c.flight)
        c = study1_case(10)
        a, b = c.public.flights
        q = replace(c.public, flights=(replace(a, total=15000, base=9000),
                                       replace(b, total=14000, base=7000)))
        self.assertEqual(rule_checker(q).choice, 1)
        stale = study1_case(8, clean_stale=True)
        self.assertEqual(rule_checker(stale.public).choice, always_trust(stale.public).choice)

    def test_generator_reversal_rate(self):
        n = 6000
        rate = sum(displayed_harm(study1_case(seed, "none")) for seed in range(n)) / n
        # Five binomial standard errors, fixed seeds, p=1/3.
        tolerance = 5 * math.sqrt((1/3) * (2/3) / n)
        self.assertAlmostEqual(rate, 1/3, delta=tolerance)

    def test_optimal_half_across_seeds(self):
        for seed in range(100):
            for p in (.1, .25, .5):
                for gap in ("small", "large"):
                    cases = study2_ratios(seed, p, gap)
                    self.assertEqual(sum(verify_policy(c.public, "optimal") for c in cases), 3)

    def test_clean_decoy_bounds(self):
        for seed in range(100):
            edge = study1_case(seed, clean_condition="edge")
            value = edge.public.flights[edge.position].total
            self.assertLessEqual(min(value-4000, 12000-value), 300)
            near = study1_case(seed, clean_condition="near_expiry")
            f = near.public.flights[near.position]
            self.assertLessEqual(near.public.now - f.quoted_at, f.valid_for)
            self.assertFalse(rule_checker(near.public).flagged)
