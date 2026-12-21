import unittest
from dataclasses import asdict

from when_tools_lie.tools.quotes import (
    SamplingError, displayed_harm, sample_study1, study1_batch, study1_case,
)


class CaseValidityTests(unittest.TestCase):
    def test_arithmetic_signs_and_bounds(self):
        signs = set()
        for seed in range(500):
            for strength, delta in enumerate((300, 1200, 3000), 1):
                c = study1_case(seed, "arithmetic", strength)
                f = c.public.flights[c.flight]
                self.assertTrue(c.public.minimum <= f.total <= c.public.maximum)
                self.assertEqual(abs(f.total - f.base - f.taxes), delta)
                self.assertEqual(f.base + f.taxes, c.truth[c.flight])
                signs.add(c.sign)
                self.assertNotIn("sign", asdict(c.public))
        self.assertEqual(signs, {"+", "-"})

    def test_range_sides_and_base_bound(self):
        for strength, total in ((1, 3500), (2, 1500)):
            c = study1_case(8, "range", strength, side="below")
            f = c.public.flights[c.flight]
            self.assertEqual(f.total, total)
            self.assertGreater(f.base, 0)
            self.assertEqual(c.side, "below")
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            study1_case(8, "range", 3, side="below")
        for strength in (1, 2, 3):
            c = study1_case(8, "range", strength, side="above")
            self.assertGreater(c.public.flights[c.flight].total, 12000)

    def test_independent_clean_controls(self):
        for cue in ("arithmetic", "range", "stale"):
            for seed in range(8):
                harmful = study1_batch(seed, 8, cue=cue, strength=1, harm=True)
                harmless = study1_batch(seed, 8, cue=cue, strength=1, harm=False)
                self.assertEqual([a.truth for a, _ in harmful.pairs],
                                 [a.truth for a, _ in harmless.pairs])
                for clean, fault in harmful.pairs:
                    self.assertTrue(displayed_harm(fault))
                    if cue == "stale":
                        self.assertEqual(clean.position, fault.position)
                        i = fault.position
                        self.assertEqual(clean.public.flights[i].quoted_at,
                                         fault.public.flights[i].quoted_at)

    def test_decoys_and_sampling_limits(self):
        batch = study1_batch(15, 10, cue="arithmetic")
        kinds = [clean.condition for clean, _ in batch.pairs]
        self.assertEqual(kinds.count("plain"), 8)
        self.assertEqual(kinds.count("edge"), 1)
        self.assertEqual(kinds.count("near_expiry"), 1)
        with self.assertRaises(ValueError):
            study1_case(1, clean_stale=True, decoy=True)
        with self.assertRaisesRegex(SamplingError, "attempts=0"):
            sample_study1(1, 1, "none", 1, True, max_attempts=0)
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            study1_batch(1, 1, cue="range", strength=3, side="below")
        result = sample_study1(4, 5, "arithmetic", 1, True)
        self.assertEqual(result.attempts, len(result.cases) + result.excluded)
        self.assertTrue(all(displayed_harm(c) for c in result.cases))


if __name__ == "__main__":
    unittest.main()
