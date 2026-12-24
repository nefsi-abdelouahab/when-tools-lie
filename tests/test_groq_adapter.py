import io
import json
import socket
import tempfile
import unittest
import urllib.error
from dataclasses import replace
from email.message import Message as Headers
from pathlib import Path

from when_tools_lie.agents.contracts import Message, ModelRequest, ModelResponse
from when_tools_lie.agents.groq import URL, GroqAdapter
from when_tools_lie.agents.manifest import Limits, Manifest, Seeds
from when_tools_lie.agents.mock import MockAdapter, ok
from when_tools_lie.agents.runner import read_log, run
from when_tools_lie.agents.schemas import SCHEMAS

SECRET = "placeholder-credential-for-tests"
REQUEST = ModelRequest((Message("system", "s"), Message("user", "u")), 1024, 0.0, 7,
                       "study1_prompted")


def headers(**values) -> Headers:
    h = Headers()
    for k, v in values.items():
        h[k.replace("_", "-")] = str(v)
    return h


class FakeResponse:
    def __init__(self, body: dict, hdrs: Headers):
        self._body, self.headers = json.dumps(body).encode(), hdrs

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener_returning(result, seen: list):
    def opener(req, timeout):
        seen.append((req, timeout))
        if isinstance(result, BaseException):
            raise result
        return result
    return opener


def http_error(code: int, hdrs: Headers, body: dict | None = None):
    payload = io.BytesIO(json.dumps(body or {}).encode())
    return urllib.error.HTTPError(URL, code, "error", hdrs, payload)


OK_BODY = {"model": "openai/gpt-oss-120b", "x_groq": {"id": "req_1"},
           "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                             "content": '{"choice":"A"}'}}],
           "usage": {"prompt_tokens": 115, "completion_tokens": 25,
                     "completion_tokens_details": {"reasoning_tokens": 8}}}


class GroqAdapterTests(unittest.TestCase):
    def adapter(self, result, seen):
        return GroqAdapter(SECRET, "openai/gpt-oss-120b", timeout_s=60,
                           options={"reasoning_effort": "low", "include_reasoning": False},
                           opener=opener_returning(result, seen), clock=lambda: 0.0)

    def test_request_body_and_headers(self):
        seen = []
        resp = self.adapter(FakeResponse(OK_BODY, headers(x_ratelimit_remaining_requests=99)),
                            seen).complete(REQUEST)
        req, timeout = seen[0]
        body = json.loads(req.data)
        self.assertEqual((req.full_url, req.get_method(), timeout), (URL, "POST", 60))
        self.assertEqual(req.get_header("Authorization"), f"Bearer {SECRET}")
        self.assertEqual(body["max_completion_tokens"], 1024)
        self.assertNotIn("max_tokens", body)
        self.assertEqual((body["seed"], body["temperature"]), (7, 0.0))
        self.assertEqual(body["response_format"]["json_schema"],
                         {"name": "study1_prompted", "strict": True,
                          "schema": SCHEMAS["study1_prompted"]})
        self.assertEqual((body["reasoning_effort"], body["include_reasoning"]), ("low", False))
        self.assertEqual(body["messages"], [{"role": "system", "content": "s"},
                                            {"role": "user", "content": "u"}])
        self.assertEqual((resp.status, resp.text, resp.input_tokens, resp.output_tokens,
                          resp.model_id), ("ok", '{"choice":"A"}', 115, 25,
                                           "openai/gpt-oss-120b"))
        self.assertEqual((resp.extra["remaining_requests"], resp.extra["request_id"],
                          resp.extra["reasoning_tokens"], resp.extra["finish_reason"]),
                         (99, "req_1", 8, "stop"))

    def test_error_mapping_never_exposes_the_key(self):
        cases = [
            (http_error(429, headers(retry_after=4)), "rate_limited"),
            (http_error(500, headers(), {"error": {"type": "server_error",
                                                   "message": "boom"}}), "provider_error"),
            (http_error(401, headers(), {"error": {"type": "invalid_api_key"}}),
             "provider_error"),
            (socket.timeout(), "timeout"),
            (urllib.error.URLError(socket.timeout()), "timeout"),
            (urllib.error.URLError(ConnectionRefusedError()), "provider_error"),
        ]
        for error, status in cases:
            resp = self.adapter(error, []).complete(REQUEST)
            self.assertEqual(resp.status, status)
            self.assertNotIn(SECRET, repr(resp))
        limited = self.adapter(http_error(429, headers(retry_after=4)), []).complete(REQUEST)
        self.assertEqual(limited.retry_after_s, 4.0)
        server = self.adapter(http_error(500, headers(), {"error": {"type": "server_error"}}),
                              []).complete(REQUEST)
        self.assertEqual(server.error, "HTTP 500: server_error")
        self.assertNotIn(SECRET, repr(self.adapter(None, [])))

    def test_reset_while_reading_is_a_retryable_transport_failure(self):
        from when_tools_lie.agents.runner import is_transport_failure
        resp = self.adapter(ConnectionResetError(10054, "reset"), []).complete(REQUEST)
        self.assertEqual((resp.status, resp.error), ("provider_error", "ConnectionResetError"))
        self.assertTrue(is_transport_failure(resp))

    def test_schema_failure_is_an_invalid_response(self):
        err = http_error(400, headers(), {"error": {
            "type": "invalid_request_error", "code": "json_validate_failed",
            "message": "Failed to generate JSON", "failed_generation": '{"choice": 3}'}})
        resp = self.adapter(err, []).complete(REQUEST)
        self.assertEqual((resp.status, resp.text, resp.extra["rejected_output"],
                          resp.extra["failed_generation"]),
                         ("ok", None, "json_validate_failed", '{"choice": 3}'))
        from when_tools_lie.agents.parsing import parse_study1
        self.assertEqual(parse_study1(resp.text, True).status, "invalid_response")
        other = http_error(400, headers(), {"error": {"type": "invalid_request_error",
                                                      "code": "model_not_found"}})
        self.assertEqual(self.adapter(other, []).complete(REQUEST).error,
                         "HTTP 400: invalid_request_error/model_not_found")

    def test_missing_content_and_usage(self):
        body = {"choices": [{"finish_reason": "length", "message": {"content": None}}]}
        resp = self.adapter(FakeResponse(body, headers()), []).complete(REQUEST)
        self.assertEqual((resp.status, resp.text, resp.input_tokens), ("ok", None, None))
        self.assertEqual(resp.extra["finish_reason"], "length")


class KeyRotationTests(unittest.TestCase):
    KEYS = ["placeholder-one", "placeholder-two", "placeholder-three"]

    def pool(self, script, now):
        """script: per-call results in order; records which key each call used."""
        used = []

        def opener(req, timeout):
            used.append(self.KEYS.index(req.get_header("Authorization")[7:]) + 1)
            result = script.pop(0)
            if isinstance(result, BaseException):
                raise result
            return result
        adapter = GroqAdapter(self.KEYS, "openai/gpt-oss-120b", opener=opener,
                              clock=lambda: now["t"])
        return adapter, used

    def test_round_robin_and_failover_on_429(self):
        now = {"t": 0.0}
        okr = lambda left: FakeResponse(OK_BODY, headers(x_ratelimit_remaining_requests=left))
        script = [okr(90), http_error(429, headers(retry_after=30)), okr(80), okr(70), okr(60)]
        adapter, used = self.pool(script, now)
        first = adapter.complete(REQUEST)
        second = adapter.complete(REQUEST)   # key 2 is limited, so key 3 serves it
        self.assertEqual((first.extra["key_index"], first.extra["rate_limited_hops"]), (1, 0))
        self.assertEqual((second.status, second.extra["key_index"],
                          second.extra["rate_limited_hops"]), ("ok", 3, 1))
        self.assertIsNone(second.extra["remaining_requests"])  # key 2 never reported
        third = adapter.complete(REQUEST)    # back to key 1; key 2 still cooling
        self.assertEqual(third.extra["key_index"], 1)
        now["t"] = 31.0
        fourth = adapter.complete(REQUEST)   # key 2 cooled down
        self.assertEqual(fourth.extra["key_index"], 2)
        self.assertEqual(used, [1, 2, 3, 1, 2])
        self.assertEqual(fourth.extra["remaining_requests"], 70 + 60 + 80)
        self.assertNotIn("placeholder-", repr(adapter) + repr(fourth))

    def test_every_key_limited_reports_the_shortest_wait(self):
        now = {"t": 0.0}
        script = [http_error(429, headers(retry_after=w)) for w in (50, 20, 40)]
        adapter, used = self.pool(script, now)
        resp = adapter.complete(REQUEST)
        self.assertEqual((resp.status, resp.retry_after_s), ("rate_limited", 20.0))
        self.assertEqual(used, [1, 2, 3])
        again = adapter.complete(REQUEST)    # nothing is sent while all keys cool
        self.assertEqual((again.status, used), ("rate_limited", [1, 2, 3]))

    def test_rejected_key_is_dropped(self):
        now = {"t": 0.0}
        okr = FakeResponse(OK_BODY, headers(x_ratelimit_remaining_requests=50))
        bad = lambda: http_error(401, headers(), {"error": {"type": "invalid_request_error"}})
        adapter, used = self.pool([bad(), okr, okr, okr], now)
        first = adapter.complete(REQUEST)
        self.assertEqual((first.status, first.extra["key_index"]), ("ok", 2))
        adapter.complete(REQUEST)
        adapter.complete(REQUEST)
        self.assertEqual(used, [1, 2, 3, 2])  # key 1 is never tried again
        dead, _ = self.pool([bad(), bad(), bad()], now)
        resp = dead.complete(REQUEST)
        self.assertEqual((resp.status, resp.error), ("provider_error",
                                                     "HTTP 401: invalid_request_error"))

    def test_credential_pool(self):
        from unittest import mock
        import os
        from when_tools_lie.agents.credentials import CredentialError, load_credential_pool
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {"GROQ_API_KEY_10": "k10", "GROQ_API_KEY_2": "k2", "GROQ_API_KEY": "k0",
                   "GROQ_API_KEY_1": "k0", "GROQ_API_KEYS": "ignored"}
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertEqual(load_credential_pool("GROQ_API_KEY", root), ["k0", "k2", "k10"])
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaisesRegex(CredentialError, "Missing credential"):
                    load_credential_pool("GROQ_API_KEY", root)


class RunnerCapacityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "run.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def manifest(self, **changes):
        base = Manifest("cap", "mock", "groq", None, Seeds(21, 22, 23), Limits(5000, 10**7),
                        per_cell=1)
        return replace(base, **changes)

    def test_stops_cleanly_before_the_daily_limit(self):
        state = {"left": 6}

        def responder(request):
            state["left"] -= 1
            body = ok('{"choice": "A", "fault": false, "suspected": null, "abstain": false}'
                      if '"action"' not in request.messages[-1].content else
                      '{"action": "choose", "choice": "A", "abstain": false}', request)
            return replace(body, extra={"remaining_requests": state["left"]})
        summary = run(self.manifest(), MockAdapter(responder), self.log)
        self.assertEqual(summary["stopped"], "provider_daily_limit")
        records = read_log(self.log)
        attempts = [r for r in records if r["type"] == "attempt"]
        self.assertTrue(all(r["status"] != "budget_stop" for r in attempts))
        stop = next(r for r in records if r.get("event") == "stop")
        self.assertIsNotNone(stop["next_attempt"])
        self.assertGreaterEqual(summary["calls"], 4)

    def test_paces_calls(self):
        waits, now = [], {"t": 0.0}

        def sleep(seconds):
            waits.append(round(seconds, 2))
            now["t"] += seconds
        m = self.manifest(min_interval_s=6.5, limits=Limits(3, 10**7))
        run(m, MockAdapter(), self.log, sleep=sleep, clock=lambda: now["t"])
        self.assertTrue(waits)
        self.assertTrue(all(w <= 6.5 for w in waits))


if __name__ == "__main__":
    unittest.main()
