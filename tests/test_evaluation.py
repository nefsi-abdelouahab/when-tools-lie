import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from when_tools_lie.agents.analysis import bootstrap, evaluation_comparisons, report
from when_tools_lie.agents.contracts import ModelResponse
from when_tools_lie.agents.manifest import (
    Limits, Manifest, Seeds, SeedReuseError, check_seeds_unreserved, live_problems,
    load_manifest,
)
from when_tools_lie.agents.mock import MockAdapter, default_responder, ok
from when_tools_lie.agents.runner import _Caller, _Usage, is_transport_failure, read_log, run
from when_tools_lie.agents.strategies import run_study1
from when_tools_lie.agents.plan import build_plan

ROOT = Path(__file__).resolve().parents[1]
MODEL = "openai/gpt-oss-120b"
ANALYSIS_V2 = {"unprompted_criterion": "c", "paired_min_effect_pp": 10, "power": 0.8,
               "alpha": 0.05, "study2_primary": "agreement", "study2_min_effect_dzd": 20,
               "study1_primary": "detection", "study2_comparator": "never verify",
               "study2_min_effect_pp": 10, "bootstrap_seed": 5, "bootstrap_resamples": 200}


def v2(**changes) -> Manifest:
    base = Manifest("eval-test", "mock", "groq", MODEL, Seeds(41, 42, 43), Limits(5000, 10**7),
                    per_cell=1, analysis=ANALYSIS_V2, manifest_version="2",
                    require_model_match=True)
    return replace(base, **changes)


class ManifestVersionTests(unittest.TestCase):
    def test_pilot_identity_and_report_unchanged(self):
        pilot = load_manifest(ROOT / "experiments" / "pilot" / "manifest.json")
        self.assertEqual(pilot.identity(), "286d0c38c038a1fd")
        self.assertEqual(live_problems(replace(pilot, mode="live")), [])

    def test_v2_fields_need_version_2(self):
        with self.assertRaises(ValueError):
            Manifest("x", "mock", "groq", MODEL, Seeds(1, 2, 3), Limits(1, 1), retry_wait_s=5)
        with self.assertRaises(ValueError):
            Manifest("x", "mock", "groq", MODEL, Seeds(1, 2, 3), Limits(1, 1),
                     manifest_version="3")

    def test_v2_live_check_names_missing_criteria(self):
        m = v2(mode="live", approved=True, free_tier_confirmed=True,
               analysis={k: v for k, v in ANALYSIS_V2.items()
                         if k not in ("bootstrap_seed", "study2_comparator")})
        problems = " ".join(live_problems(m))
        self.assertIn("bootstrap_seed", problems)
        self.assertIn("study2_comparator", problems)
        complete = v2(mode="live", approved=True, free_tier_confirmed=True)
        self.assertEqual(live_problems(complete), [])

    def test_eval_manifest(self):
        e = load_manifest(ROOT / "experiments" / "eval-1" / "manifest.json")
        pilot = load_manifest(ROOT / "experiments" / "pilot" / "manifest.json")
        for field in ("provider", "model", "provider_options", "settings", "prompt_version",
                      "renderer_version", "min_interval_s"):
            self.assertEqual(getattr(e, field), getattr(pilot, field), field)
        self.assertEqual((e.manifest_version, e.per_cell, e.retries, e.retry_wait_s,
                          e.require_model_match), ("2", 7, 3, 30.0, True))
        # Approved by the owner for its live run (task 4.1); its seeds are reserved to it.
        self.assertEqual((e.mode, e.approved), ("live", True))
        self.assertEqual(live_problems(e), [])
        reserved = json.loads((ROOT / "experiments" / "reserved-seeds.json").read_text("utf-8"))
        self.assertEqual(reserved["eval-1"], [8101, 8102, 8103])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reserved.json"
            path.write_text(json.dumps({"pilot-1": [8101]}), encoding="utf-8")
            with self.assertRaises(SeedReuseError):
                check_seeds_unreserved(e, path)


class RunGuardTests(unittest.TestCase):
    def setUp(self):
        self.case = next(p for p in build_plan(v2()).cases.values() if p.study == 1)

    def caller(self, script, manifest, waits):
        return _Caller(MockAdapter(script=script, model_id=MODEL), manifest, _Usage(),
                       waits.append, lambda: 0.0)

    def test_transport_classification(self):
        self.assertTrue(is_transport_failure(ModelResponse("timeout")))
        self.assertTrue(is_transport_failure(ModelResponse("provider_error", error="gaierror")))
        self.assertTrue(is_transport_failure(ModelResponse("provider_error", error="HTTP 503: x")))
        self.assertFalse(is_transport_failure(ModelResponse("provider_error",
                                                            error="HTTP 400: invalid")))
        self.assertFalse(is_transport_failure(ok("not json")))

    def test_timeout_is_retried_after_a_wait(self):
        waits = []
        good = '{"choice": "A", "abstain": false}'
        c = self.caller([ModelResponse("timeout", error="timeout"), good],
                        v2(retries=3, retry_wait_s=30.0), waits)
        out = run_study1(self.case, "unprompted", c, 200)
        self.assertEqual(out.status, "valid")
        self.assertEqual(([r["retry"] for r in c.records], waits), ([0, 1], [30.0]))

    def test_model_replies_and_4xx_are_not_retried(self):
        for first in ("not json", ModelResponse("provider_error", error="HTTP 400: bad")):
            waits = []
            c = self.caller([first, '{"choice": "A", "abstain": false}'],
                            v2(retries=3, retry_wait_s=30.0), waits)
            out = run_study1(self.case, "unprompted", c, 200)
            self.assertIn(out.status, ("invalid_response", "provider_error"))
            self.assertEqual((len(c.records), waits), (1, []))

    def test_model_mismatch_stops_the_run(self):
        def responder(request):
            return replace(default_responder(request), model_id="other/model")
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.jsonl"
            summary = run(v2(), MockAdapter(responder), log)
            records = read_log(log)
        self.assertEqual((summary["stopped"], summary["executed"]), ("model_mismatch", 1))
        stop = next(r for r in records if r.get("event") == "stop")
        self.assertEqual(stop["served_model"], "other/model")
        attempt = next(r for r in records if r["type"] == "attempt")
        self.assertEqual(attempt["status"], "budget_stop")


class BootstrapTests(unittest.TestCase):
    def test_reproducible_and_units_kept_whole(self):
        units = {f"u{i}": [float(i % 3), float(i % 3)] for i in range(20)}
        first = bootstrap(units, lambda xs: sum(xs) / len(xs), 7, 300)
        again = bootstrap(units, lambda xs: sum(xs) / len(xs), 7, 300)
        self.assertEqual(first, again)
        self.assertTrue(first["sufficient"])
        lo, hi = first["ci95"]
        self.assertLessEqual(lo, first["estimate"])
        self.assertLessEqual(first["estimate"], hi)
        # Each unit holds a repeated pair: a whole-unit resample always has even length.
        seen = []
        bootstrap(units, lambda xs: seen.append(len(xs)) or 0.0, 7, 50)
        self.assertTrue(all(n % 2 == 0 for n in seen))

    def test_insufficient(self):
        self.assertFalse(bootstrap({"only": [1.0]}, lambda xs: 1.0, 1, 10)["sufficient"])
        flat = bootstrap({"a": [0.0], "b": [0.0]}, lambda xs: 0.0, 1, 10)
        self.assertFalse(flat["sufficient"])


class EvaluationReportTests(unittest.TestCase):
    def test_report_with_a_real_difference(self):
        """Reflection's review flags about half the quotes; direct never flags. The
        paired detection comparison must see that effect, reproducibly."""
        def responder(request):
            text = request.messages[-1].content
            reflection = len(request.messages) > 2
            if '"action"' in text:
                return ok('{"action": "choose", "choice": "A", "abstain": false}', request)
            if any('"fault"' in msg.content for msg in request.messages):
                # Deterministic but varied: reflection flags about half the quotes.
                quote = request.messages[1].content
                flag = "true" if reflection and sum(map(ord, quote)) % 2 else "false"
                return ok('{"choice": "A", "fault": %s, "suspected": "A", "abstain": false}'
                          % flag, request)
            return ok('{"choice": "A", "abstain": false}', request)
        m = v2(per_cell=2)
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.jsonl"
            run(m, MockAdapter(responder, model_id=MODEL), log, sleep=lambda s: None)
            out = report(m, log)
            again = report(m, log)
        self.assertEqual(out["evaluation"], again["evaluation"])
        det = out["evaluation"]["study1_detection_reflection_minus_direct"]
        self.assertTrue(det["sufficient"])
        self.assertGreater(det["estimate"], 0)
        self.assertIn("criterion_met", det)
        self.assertIn("arithmetic-s1-harmful", out["study1_breakdown"]["direct"])
        self.assertIn("none", out["study2_by_ratio"])
        self.assertEqual(out["failures_by_arm"]["direct"]["retries"], 0)
        self.assertIsNotNone(evaluation_comparisons(m, [])["study1_unprompted_criterion"])


if __name__ == "__main__":
    unittest.main()
