"""Manifest version 3, scoped plans, seed groups and the cross-run comparison."""
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from when_tools_lie.agents.analysis import bootstrap, compare_runs, holm
from when_tools_lie.agents.manifest import (Manifest, Limits, Seeds, SeedReuseError,
                                            check_seeds_unreserved, live_problems,
                                            load_manifest, reserve_seeds)
from when_tools_lie.agents.plan import build_cases, build_plan

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "experiments" / "robustness-1"


def manifest(tag: str) -> Manifest:
    return load_manifest(RUNS / f"manifest-{tag}.json")


class ManifestV3Tests(unittest.TestCase):
    def test_earlier_identities_and_plans_unchanged(self):
        pilot = load_manifest(ROOT / "experiments" / "pilot" / "manifest.json")
        evaluation = load_manifest(ROOT / "experiments" / "eval-1" / "manifest.json")
        self.assertEqual(pilot.identity(), "286d0c38c038a1fd")
        self.assertEqual(evaluation.identity(), "cc48ba0f8c3a96fa")
        self.assertEqual(len(build_plan(pilot).order), 564)
        self.assertEqual(len(build_plan(evaluation).order), 1316)

    def test_v3_fields_need_version_3(self):
        base = dict(name="x", mode="mock", provider="groq", model="m", seeds=Seeds(1, 2, 3),
                    limits=Limits(1, 1))
        with self.assertRaises(ValueError):
            Manifest(**base, manifest_version="2", seed_group="g")
        with self.assertRaises(ValueError):
            Manifest(**base, manifest_version="3", scope={"study1_cue": ["arithmetic"]})

    def test_three_settings_share_cases_and_differ_only_in_model_and_effort(self):
        low, high, qwen = manifest("low"), manifest("high"), manifest("qwen")
        self.assertEqual(low.analysis["control"], low.name)
        for other in (high, qwen):
            self.assertEqual(other.seeds, low.seeds)
            self.assertEqual(other.scope, low.scope)
            self.assertEqual(other.settings, low.settings)
            self.assertEqual(other.analysis, low.analysis)
            self.assertEqual(sorted(build_cases(other)), sorted(build_cases(low)))
        self.assertEqual((high.model, high.provider_options["reasoning_effort"]),
                         (low.model, "high"))
        self.assertEqual(qwen.model, "qwen/qwen3.8-27b")
        self.assertEqual((low.settings.max_output_tokens, low.analysis["study2_invalid_max"]),
                         (7300, 0.15))

    def test_live_gating_lists_missing_pre_registration(self):
        m = replace(manifest("low"), mode="live", approved=True, free_tier_confirmed=True)
        self.assertEqual(live_problems(m), [])
        analysis = {k: v for k, v in m.analysis.items() if k not in ("control", "multiplicity")}
        problems = " ".join(live_problems(replace(m, analysis=analysis)))
        self.assertIn("control", problems)
        self.assertIn("multiplicity", problems)


class ScopeTests(unittest.TestCase):
    def test_arithmetic_only_plan(self):
        m = manifest("low")
        plan = build_plan(m)
        s1 = [p for p in plan.cases.values() if p.study == 1]
        self.assertEqual(len(s1), 96)
        self.assertTrue(all(k.startswith("s1/arithmetic-") for k in plan.cases if k.startswith("s1/")))
        self.assertEqual({a.arm for a in plan.order if a.study == 1}, {"unprompted", "direct"})
        s2 = [p for p in plan.cases.values() if p.study == 2]
        self.assertEqual(len(s2), 114)
        self.assertEqual(len(plan.order), 306)

    def test_scope_selects_cases_without_moving_them(self):
        m = manifest("low")
        unscoped = Manifest(name="u", mode="mock", provider="groq", model=m.model, seeds=m.seeds,
                            limits=m.limits, per_cell=8)
        full, scoped = build_cases(unscoped), build_cases(m)
        for key, planned in scoped.items():
            if planned.study == 1:
                self.assertEqual(planned.case, full[key].case, key)


class SeedGroupTests(unittest.TestCase):
    def test_group_members_share_seeds_and_outsiders_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reserved.json"
            path.write_text(json.dumps({"eval-1": [8101, 8102, 8103]}), encoding="utf-8")
            reserve_seeds(manifest("low"), path)
            self.assertEqual(json.loads(path.read_text("utf-8"))["robustness-1"],
                             [9101, 9102, 9103])
            for tag in ("low", "high", "qwen"):
                check_seeds_unreserved(manifest(tag), path)
            outsider = replace(manifest("low"), name="other", seed_group="other-group")
            with self.assertRaises(SeedReuseError):
                check_seeds_unreserved(outsider, path)


def s1_row(index: int, success: bool) -> dict:
    return {"attempt_id": f"s1/arithmetic-above-s1-harmful/{index}/fault|unprompted",
            "study": 1, "arm": "unprompted", "status": "valid", "faulty": True,
            "harmful": True, "cue": "arithmetic", "success": success}


def s2_row(draw: int, ratio: str, verified: bool) -> dict:
    cell = f"p0.1-small-r{ratio}"
    return {"attempt_id": f"s2/{cell}/{draw}|verify", "study": 2, "status": "valid",
            "cell": cell, "verified": verified}


class CrossRunTests(unittest.TestCase):
    def test_holm(self):
        decisions = holm({"a": 0.001, "b": 0.02, "c": 0.03, "d": None}, 0.05)
        # Thresholds 0.05/3, 0.05/2, 0.05/1: a passes, b (0.02 <= 0.025) passes, c passes.
        self.assertEqual(decisions, {"a": True, "b": True, "c": True, "d": None})
        # 0.03 > 0.05/2 stops the procedure, so 0.04 is not rejected either.
        self.assertEqual(holm({"a": 0.03, "b": 0.04}, 0.05), {"a": False, "b": False})

    def test_bootstrap_p_value(self):
        clear = bootstrap({str(i): [1.0 if i % 4 else 0.5] for i in range(20)},
                          lambda xs: sum(xs) / len(xs), 1, 500, with_p=True)
        self.assertEqual(clear["p_two_sided"], 0.0)
        self.assertNotIn("p_two_sided", bootstrap({"a": [1.0], "b": [0.0]},
                                                  lambda xs: sum(xs) / len(xs), 1, 50))

    def test_paired_differences(self):
        low, high = manifest("low"), manifest("high")
        control = [s1_row(i, False) for i in range(10)]
        treatment = [s1_row(i, i < 6) for i in range(10)]
        for d in range(8):
            control += [s2_row(d, "0.5", d % 2 == 0), s2_row(d, "2", d % 2 == 0)]
            treatment += [s2_row(d, "0.5", d < 2), s2_row(d, "2", True)]
        result = compare_runs(low, control, high, treatment)
        self.assertAlmostEqual(result["s1_unprompted_harmful_arithmetic"]["estimate"], 0.6)
        # Treatment: 8/8 above 1 minus 2/8 below = 0.75; control: 0.5 - 0.5 = 0.
        self.assertAlmostEqual(result["s2_fee_sensitivity"]["estimate"], 0.75)
        self.assertIn("p_two_sided", result["s2_fee_sensitivity"])

    def test_only_items_valid_in_both_runs(self):
        low, high = manifest("low"), manifest("high")
        control = [s1_row(i, False) for i in range(4)]
        treatment = [s1_row(i, True) for i in range(4)]
        treatment[0]["status"] = "invalid_response"
        result = compare_runs(low, control, high, treatment)
        self.assertEqual(result["s1_unprompted_harmful_arithmetic"]["units"], 3)

    def test_different_seed_groups_refused(self):
        low = manifest("low")
        with self.assertRaises(ValueError):
            compare_runs(low, [], replace(low, seed_group="other"), [])


if __name__ == "__main__":
    unittest.main()
