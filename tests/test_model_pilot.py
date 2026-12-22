import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from when_tools_lie.agents import prompts
from when_tools_lie.agents.contracts import ModelResponse
from when_tools_lie.agents.credentials import (
    CredentialError, env_file_problems, load_credential, parse_env_file,
)
from when_tools_lie.agents.manifest import (
    Limits, Manifest, SeedReuseError, Seeds, check_seeds_unreserved, live_problems,
    reserve_seeds,
)
from when_tools_lie.agents.mock import MockAdapter, ok
from when_tools_lie.agents.plan import (
    STUDY1_ARMS, build_cases, build_plan, first_request, preview,
)
from when_tools_lie.agents.render import render_quote
from when_tools_lie.agents.runner import LiveRunRefused, read_log, replay, run
from when_tools_lie.agents.strategies import run_study1, run_study2

ANALYSIS = {"unprompted_criterion": "wilson", "paired_min_effect_pp": 10, "power": .8,
            "alpha": .05, "study2_primary": "regret", "study2_min_effect_dzd": 20}


def manifest(**changes) -> Manifest:
    base = Manifest("test", "mock", "groq", None, Seeds(11, 12, 13), Limits(5000, 10**7),
                    per_cell=1, analysis=dict(ANALYSIS))
    return replace(base, **changes)


def direct_call(adapter):
    return lambda request, kind: adapter.complete(request)


def reply(**fields) -> str:
    return json.dumps(fields)


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = build_cases(manifest())
        cls.s1_fault = next(p for k, p in cls.cases.items()
                            if k.startswith("s1/arithmetic") and k.endswith("fault"))
        cls.s2 = next(p for k, p in cls.cases.items()
                      if k.startswith("s2/p0.5") and p.case.truth != p.case.public.fares)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "run.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    # Isolation and rendering
    def test_prompts_depend_on_public_fields_only(self):
        p = self.s1_fault
        other = replace(p, key="x", cell="y", case=replace(
            p.case, truth=(4000, 12000), seed=999, condition="plain", sign=None))
        for arm in STUDY1_ARMS:
            self.assertEqual(first_request(p, arm, 200), first_request(other, arm, 200))
        text = "".join(m.content for m in first_request(p, "direct", 200).messages)
        for secret in (p.key, p.cell, str(p.case.seed), p.case.fault):
            self.assertNotIn(secret, text)
        q = self.s2
        hidden = replace(q, case=replace(q.case, truth=(4000, 12000), expected_loss=1.0))
        self.assertEqual(first_request(q, "verify", 200), first_request(hidden, "verify", 200))

    def test_identical_quote_text_across_arms(self):
        quote = render_quote(self.s1_fault.case.public)
        users = [first_request(self.s1_fault, arm, 200).messages[1].content
                 for arm in STUDY1_ARMS]
        for user in users:
            self.assertTrue(user.startswith(quote + "\n\n"))

    def test_study1_prompts_are_neutral(self):
        for name, text in prompts.study1_instruction_texts().items():
            self.assertEqual(prompts.neutrality_violations(text), [], name)
        self.assertNotIn("fault", prompts.study1_instructions("unprompted"))
        self.assertEqual(prompts.neutrality_violations("Check that the total adds up"),
                         ["adds up", "total", "check"])

    def test_every_attempt_starts_a_fresh_session(self):
        adapter = MockAdapter()
        run(manifest(), adapter, self.log)
        plan = build_plan(manifest())
        firsts = [r for r in adapter.requests if len(r.messages) == 2]
        self.assertEqual(len(firsts), len(plan.order))
        expected = {first_request(plan.cases[a.case_key], a.arm, 200).messages
                    for a in plan.order}
        self.assertEqual({r.messages for r in firsts}, expected)

    # Responses and statuses
    def test_malformed_abstaining_and_missing_choice(self):
        call = direct_call(MockAdapter(script=["not json"]))
        self.assertEqual(run_study1(self.s1_fault, "direct", call, 200).status,
                         "invalid_response")
        call = direct_call(MockAdapter(script=[reply(choice="A", abstain=True)]))
        self.assertEqual(run_study1(self.s1_fault, "unprompted", call, 200).status, "abstention")
        call = direct_call(MockAdapter(script=[reply(fault=True, suspected="A", abstain=False)]))
        outcome = run_study1(self.s1_fault, "direct", call, 200)
        self.assertEqual((outcome.status, outcome.choice, outcome.flagged), ("valid", None, True))

    def test_reflection_reviews_malformed_provisional(self):
        adapter = MockAdapter(script=["{broken", reply(choice="B", fault=False,
                                                       suspected=None, abstain=False)])
        outcome = run_study1(self.s1_fault, "reflection", direct_call(adapter), 200)
        self.assertEqual(len(adapter.requests), 2)
        self.assertEqual(adapter.requests[1].messages[2].content, "{broken")
        self.assertEqual((outcome.provisional_status, outcome.status, outcome.choice),
                         ("invalid_response", "valid", 1))
        failing = MockAdapter(script=[ModelResponse("provider_error", error="503")])
        self.assertEqual(run_study1(self.s1_fault, "reflection", direct_call(failing), 200)
                         .status, "provider_error")

    def test_replay_scores_missing_choice_judgment(self):
        def responder(request):
            last = request.messages[-1].content
            if '"action"' in last:
                return ok(reply(action="choose", choice=None, abstain=False), request)
            return ok(reply(fault=True, suspected="A", abstain=False), request)
        run(manifest(), MockAdapter(responder), self.log)
        rows = replay(manifest(), self.log)
        prompted = [r for r in rows if r["arm"] in ("direct", "reflection")]
        self.assertTrue(all(r["status"] == "invalid_response" for r in rows))
        self.assertTrue(all(r["detected"] is not None or r["false_alarm"] is not None
                            or r["caution"] is not None for r in prompted))
        self.assertTrue(all(r["total_cost"] is None for r in rows if r["study"] == 2))

    # Study 2 lookups
    def test_one_lookup_and_extra_lookup_refusal(self):
        verify, choose = reply(action="verify", abstain=False), reply(
            action="choose", choice="A", abstain=False)
        adapter = MockAdapter(script=[verify, verify, choose])
        outcome = run_study2(self.s2, direct_call(adapter), 200)
        self.assertEqual((outcome.status, outcome.verified, outcome.extra_lookups),
                         ("valid", True, 1))
        lookup_text = adapter.requests[1].messages[-1].content
        for fare in self.s2.case.truth:
            self.assertIn(f"{fare:,} DZD", lookup_text)
        self.assertIn(prompts.EXTRA_LOOKUP_REFUSAL, adapter.requests[2].messages[-1].content)
        self.assertNotIn("true fares", adapter.requests[2].messages[-1].content)
        outcome = run_study2(self.s2, direct_call(MockAdapter(script=[verify] * 3)), 200)
        self.assertEqual((outcome.status, outcome.extra_lookups), ("invalid_response", 2))
        outcome = run_study2(self.s2, direct_call(MockAdapter(script=[choose])), 200)
        self.assertFalse(outcome.verified)

    def test_lookup_fee_charged_once_in_logs(self):
        def responder(request):
            asked = sum(m.role == "assistant" for m in request.messages)
            if '"action"' not in request.messages[-1].content:
                return ok(reply(choice="A", fault=False, suspected=None, abstain=False), request)
            body = reply(action="verify", abstain=False) if asked < 2 else reply(
                action="choose", choice="A", abstain=False)
            return ok(body, request)
        run(manifest(), MockAdapter(responder), self.log)
        records = [r for r in read_log(self.log) if r["type"] == "attempt" and r["study"] == 2]
        plan = build_plan(manifest())
        for r in records:
            self.assertEqual(r["extra_lookups"], 1)
            self.assertEqual(r["fee"], plan.cases[r["case_key"]].case.public.fee)

    # Failures, retries, rate limits and budgets
    def test_retries_and_rate_limits(self):
        flaky = [ModelResponse("provider_error", error="503"),
                 ok(reply(choice="A", abstain=False))]
        m = manifest(retries=1)
        from when_tools_lie.agents.runner import _Caller, _Usage
        caller = _Caller(MockAdapter(script=flaky), m, _Usage(), lambda s: None, lambda: 0.0)
        self.assertEqual(run_study1(self.s1_fault, "unprompted", caller, 200).status, "valid")
        self.assertEqual([c["retry"] for c in caller.records], [0, 1])
        waits = []
        limited = [ModelResponse("rate_limited", retry_after_s=2.0),
                   ok(reply(choice="B", abstain=False))]
        caller = _Caller(MockAdapter(script=limited), manifest(), _Usage(), waits.append,
                         lambda: 0.0)
        self.assertEqual(run_study1(self.s1_fault, "unprompted", caller, 200).choice, 1)
        self.assertEqual((waits, [c["retry"] for c in caller.records]), ([2.0], [0, 0]))
        caller = _Caller(MockAdapter(script=[ModelResponse("provider_error")]), manifest(),
                         _Usage(), lambda s: None, lambda: 0.0)
        self.assertEqual(run_study1(self.s1_fault, "unprompted", caller, 200).status,
                         "provider_error")

    def test_rate_limit_without_wait_stops_run(self):
        adapter = MockAdapter(lambda r: ModelResponse("rate_limited"))
        summary = run(manifest(), adapter, self.log)
        self.assertEqual((summary["stopped"], summary["executed"]), ("rate_limit", 1))
        attempt = next(r for r in read_log(self.log) if r["type"] == "attempt")
        self.assertEqual(attempt["status"], "budget_stop")

    def test_budget_stop_and_resume_without_repeats(self):
        total = len(build_plan(manifest()).order)
        limited = manifest(limits=Limits(40, 10**7))
        first = run(limited, MockAdapter(), self.log)
        self.assertEqual(first["stopped"], "limit")
        self.assertLessEqual(first["calls"], 40)
        statuses = [r["status"] for r in read_log(self.log) if r["type"] == "attempt"]
        events = [r["event"] for r in read_log(self.log) if r["type"] == "event"]
        self.assertIn("stop", events)
        second = run(manifest(), MockAdapter(), self.log)
        ids = [r["attempt_id"] for r in read_log(self.log) if r["type"] == "attempt"]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), total)
        self.assertEqual(second["remaining"], 0)
        self.assertTrue(set(statuses) <= {"valid", "budget_stop"})

    # Gating, credentials and seeds
    def test_live_run_gating(self):
        live = manifest(mode="live")
        problems = live_problems(live)
        self.assertTrue(any("model" in p for p in problems))
        self.assertTrue(any("approval" in p for p in problems))
        with self.assertRaises(LiveRunRefused):
            run(live, MockAdapter(), self.log)
        complete = replace(live, model="m", approved=True, free_tier_confirmed=True)
        self.assertEqual(live_problems(complete), [])
        with self.assertRaisesRegex(LiveRunRefused, "live adapter"):
            run(complete, MockAdapter(), self.log)
        fake_live = MockAdapter()
        fake_live.name = "groq"
        with self.assertRaisesRegex(LiveRunRefused, "mock adapter"):
            run(manifest(), fake_live, self.log)
        self.assertFalse(self.log.exists())

    def test_credentials(self):
        root = Path(self.tmp.name)
        secret = "placeholder-env-value"
        (root / ".env").write_text(f"OTHER=1\nbare-token-line\nGROQ_API_KEY={secret}\n",
                                   encoding="utf-8")
        self.assertEqual(parse_env_file(root / ".env"), {"OTHER": "1", "GROQ_API_KEY": secret})
        self.assertIn(".env is not ignored by Git", env_file_problems(root))
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": secret}):
            with self.assertRaises(CredentialError) as err:
                load_credential("GROQ_API_KEY", root)
        self.assertNotIn(secret, str(err.exception))
        (root / ".env").unlink()
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(CredentialError, "Missing credential: GROQ_API_KEY"):
                load_credential("GROQ_API_KEY", root)
        repo = Path(__file__).resolve().parents[1]
        self.assertEqual(env_file_problems(repo), [])

    def test_reserved_seeds(self):
        path = Path(self.tmp.name) / "reserved.json"
        pilot = manifest(name="pilot")
        reserve_seeds(pilot, path)
        check_seeds_unreserved(pilot, path)
        with self.assertRaisesRegex(SeedReuseError, "12"):
            check_seeds_unreserved(manifest(name="eval", seeds=Seeds(12, 99, 98)), path)
        check_seeds_unreserved(manifest(name="eval", seeds=Seeds(97, 99, 98)), path)
        repo = Path(__file__).resolve().parents[1]
        reserved = json.loads((repo / "experiments" / "reserved-seeds.json").read_text())
        self.assertIn("pilot-1", reserved)

    def test_shuffled_order_and_preview(self):
        a, b = build_plan(manifest()), build_plan(manifest(seeds=Seeds(11, 12, 14)))
        self.assertEqual(a.order, build_plan(manifest()).order)
        self.assertNotEqual(a.order, b.order)
        self.assertEqual(sorted(a.order, key=str), sorted(b.order, key=str))
        info = preview(manifest(per_cell=3))
        self.assertEqual((info["study1_cases"], info["study2_tasks"], info["study2_cells"]),
                         (150, 114, 38))
        self.assertTrue(info["fits_limits"])
        self.assertEqual(info["attempts_by_arm"]["unprompted"], 150)


if __name__ == "__main__":
    unittest.main()
