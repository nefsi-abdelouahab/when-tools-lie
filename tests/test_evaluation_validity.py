import unittest

from when_tools_lie.tools.quotes import study1_case
from when_tools_lie.tools.verification import (
    RATIOS, fee_for_ratio, study2_batch, study2_case, study2_ratios,
)
from when_tools_lie.evaluation.policies import Decision, scripted_verification
from when_tools_lie.evaluation.scoring import (
    score_quote, score_verification, summarize, summarize_strata,
)


class EvaluationValidityTests(unittest.TestCase):
    def test_whole_dinar_floor_and_shared_cases(self):
        self.assertEqual(fee_for_ratio(20, 4), 5)
        self.assertEqual(fee_for_ratio(1, 4), 1)
        for seed in range(30):
            for p in (.1, .25, .5):
                for gap in ("small", "large"):
                    cases = study2_ratios(seed, p, gap)
                    self.assertEqual(tuple(c.target_ratio for c in cases), RATIOS)
                    self.assertEqual(len({(c.public.fares, c.truth) for c in cases}), 1)
                    for c in cases:
                        self.assertEqual(c, study2_case(seed, p, gap, c.target_ratio))
                        self.assertEqual(c.actual_ratio, c.expected_loss / c.public.fee)
                        self.assertGreaterEqual(c.public.fee, 1)
        batch = study2_batch(7, 3, .5, "small")
        self.assertEqual(len(batch.cases), 18)
        self.assertEqual(batch.attempts, batch.excluded + 3)
        self.assertEqual(len(study2_ratios(1, 0, "large")), 1)

    def test_missing_choices_and_fees(self):
        quote = study1_case(5, "arithmetic")
        row = score_quote(quote, Decision(None, True))
        self.assertEqual(row["status"], "invalid_response")
        self.assertIsNone(row["success"])
        self.assertEqual(summarize([row])["statuses"]["invalid_response"], 1)
        case = study2_case(5, .5, "small", 2)
        for bad in (None, -1, 2, True):
            row = score_verification(case, True, bad, incurred_fees=2 * case.public.fee)
            self.assertEqual(row["status"], "invalid_response")
            self.assertIsNone(row["total_cost"])
            self.assertIsNone(row["regret"])
            self.assertEqual(row["fees"], 2 * case.public.fee)

    def test_scripted_regret_and_strata(self):
        case = study2_case(12, .5, "large", 2)
        optimum = scripted_verification(case, "optimal")
        best = score_verification(case, optimum.verified, optimum.choice)
        self.assertEqual(best["regret"], 0)
        for policy in ("never", "always"):
            decision = scripted_verification(case, policy)
            score = score_verification(case, decision.verified, decision.choice)
            self.assertEqual(score["regret"], score["total_cost"] - best["total_cost"])
        rows = [score_quote(study1_case(i, "stale", clean_stale=False),
                            Decision(0, True)) for i in range(3)]
        rows.append(score_quote(study1_case(8, "clean", clean_stale=True), Decision(0, True)))
        groups = summarize_strata(rows, keys=("stale", "faulty"))
        self.assertEqual(groups[(True, True)]["caution"]["n"], 3)
        self.assertEqual(groups[(True, False)]["caution"]["n"], 1)


if __name__ == "__main__":
    unittest.main()
