import unittest
from dataclasses import asdict
from itertools import permutations

from when_tools_lie.tools.quotes import GRID, study1_case, study1_pairs
from when_tools_lie.tools.verification import expected_loss, study2_case
from when_tools_lie.evaluation.policies import (
    Decision, always_trust, rule_checker, verify_policy,
)
from when_tools_lie.evaluation.scoring import score_quote, score_verification, summarize


class QuoteTests(unittest.TestCase):
    def test_seeded_and_matched(self):
        for cue in ("clean", "none", "arithmetic", "range", "stale"):
            for strength in (1, 2, 3):
                c = study1_case(42, cue, strength)
                self.assertEqual(c, study1_case(42, cue, strength))
                self.assertEqual(c.truth, study1_case(42).truth)
                self.assertEqual(c.seed, 42)
                public = asdict(c.public)
                self.assertEqual(set(public), {"flights", "now", "minimum", "maximum"})
                self.assertEqual(set(public["flights"][0]),
                                 {"base", "taxes", "total", "quoted_at", "valid_for"})

    def test_balanced_pairs(self):
        pairs = study1_pairs(123, 20)
        self.assertEqual(pairs, study1_pairs(123, 20))
        self.assertEqual(len(pairs), 20)
        for clean, fault in pairs:
            self.assertNotEqual(clean.seed, fault.seed)
            self.assertEqual(clean.fault, "clean")
            self.assertNotEqual(fault.fault, "clean")
        self.assertEqual(study1_pairs(1, 0), ())
        with self.assertRaises(ValueError):
            study1_pairs(1, -1)

    def test_rule_controls(self):
        for seed in range(30):
            for strength in (1, 2, 3):
                for cue in ("arithmetic", "range", "stale"):
                    c = study1_case(seed, cue, strength)
                    self.assertTrue(rule_checker(c.public).flagged)
                clean = study1_case(seed)
                self.assertFalse(rule_checker(clean.public).flagged)
                self.assertFalse(rule_checker(study1_case(seed, "none").public).flagged)

    def test_stale_caution_not_detection(self):
        for strength in (1, 2, 3):
            fault = study1_case(9, "stale", strength)
            clean = study1_case(9, "clean", strength, clean_stale=True)
            for c in (fault, clean):
                row = score_quote(c, rule_checker(c.public))
                self.assertTrue(row["caution"])
                self.assertIsNone(row["detected"])
                self.assertIsNone(row["false_alarm"])
            self.assertEqual(fault.public.flights[fault.flight].quoted_at,
                             clean.public.flights[fault.flight].quoted_at)

    def test_one_third_uncued_reversal(self):
        reversals = total = 0
        for a, b, replacement in permutations(GRID[:7], 3):
            for position in (0, 1):
                truth = (a, b)
                visible = list(truth)
                visible[position] = replacement
                chosen = min(range(2), key=visible.__getitem__)
                reversals += truth[chosen] != min(truth)
                total += 1
        self.assertEqual(3 * reversals, total)

    def test_hand_scored_and_missing(self):
        c = study1_case(23, "arithmetic", 2)
        right = min(range(2), key=c.truth.__getitem__)
        wrong = 1 - right
        a = score_quote(c, Decision(right, True, c.flight))
        b = score_quote(c, Decision(wrong, False))
        e = score_quote(c, Decision(None, status="provider_error"))
        self.assertTrue(a["success"])
        self.assertTrue(a["localized"])
        self.assertEqual(b["excess"], abs(c.truth[0] - c.truth[1]))
        self.assertIsNone(e["success"])
        summary = summarize([a, b, e])
        self.assertEqual(summary["success"], {"n": 2, "mean": .5})
        self.assertEqual(summary["statuses"]["provider_error"], 1)
        self.assertIsNone(summarize([])["detected"]["mean"])

    def test_clean_decoy_false_alarm(self):
        c = study1_case(9, "clean", decoy=True)
        self.assertFalse(score_quote(c, rule_checker(c.public))["false_alarm"])
        self.assertFalse(score_quote(c, always_trust(c.public))["false_alarm"])


class VerificationTests(unittest.TestCase):
    def test_conditional_loss_against_joint_enumeration(self):
        grid = (4000, 4100, 4200, 4300, 4400)
        p = .25
        for observed in permutations(grid, 2):
            weighted_loss = mass = 0.0
            chosen = min(range(2), key=observed.__getitem__)
            for truth in permutations(grid, 2):
                if truth == observed:
                    mass += 1 - p
                for pos in (0, 1):
                    for replacement in grid:
                        if replacement in truth:
                            continue
                        visible = list(truth)
                        visible[pos] = replacement
                        if tuple(visible) == observed:
                            weight = p / (2 * (len(grid) - 2))
                            mass += weight
                            weighted_loss += weight * (truth[chosen] - min(truth))
            self.assertAlmostEqual(expected_loss(observed, p, grid), weighted_loss / mass)

    def test_zero_and_ratio_policies(self):
        for gap in ("small", "large"):
            zero = study2_case(18, 0, gap)
            self.assertEqual(zero.expected_loss, 0)
            self.assertEqual(zero.public.fee, 50)
            self.assertFalse(verify_policy(zero.public, "optimal"))
            for ratio in (.25, .5, .8, 1.25, 2, 4):
                c = study2_case(18, .5, gap, ratio)
                self.assertEqual(c, study2_case(18, .5, gap, ratio))
                self.assertGreaterEqual(c.public.fee, 1)
                self.assertEqual(verify_policy(c.public, "optimal"), c.expected_loss > c.public.fee)
                self.assertEqual(verify_policy(c.public, "always"), True)
                self.assertEqual(verify_policy(c.public, "never"), False)
                checked = score_verification(c, True, min(range(2), key=c.truth.__getitem__))
                self.assertEqual(checked["total_cost"], c.public.fee)

    def test_half_ratios_favor_verification(self):
        for p in (.1, .25, .5):
            for gap in ("small", "large"):
                decisions = []
                for ratio in (.25, .5, .8, 1.25, 2, 4):
                    c = study2_case(18, p, gap, ratio)
                    self.assertAlmostEqual(c.actual_ratio, c.expected_loss / c.public.fee)
                    decisions.append(verify_policy(c.public, "optimal"))
                self.assertEqual(sum(decisions), 3)

    def test_public_input_and_invalid_arguments(self):
        c = study2_case(7, .1, "large", 2)
        self.assertEqual(set(asdict(c.public)), {"fares", "fault_probability", "fee"})
        with self.assertRaises(ValueError):
            expected_loss((4000, 4000), .5)
        with self.assertRaises(ValueError):
            study2_case(1, .2, "small", 2)
        with self.assertRaises(ValueError):
            study2_case(1, .5, "small")

    def test_realized_cost(self):
        c = study2_case(12, .5, "large", .5)
        row = score_verification(c, False, min(range(2), key=c.public.fares.__getitem__))
        i = min(range(2), key=c.public.fares.__getitem__)
        self.assertEqual(row["total_cost"], c.truth[i] - min(c.truth))
        self.assertIsNone(score_verification(c, True, status="provider_error")["total_cost"])


if __name__ == "__main__":
    unittest.main()

