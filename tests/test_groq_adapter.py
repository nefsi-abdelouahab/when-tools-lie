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

SECRET = "gsk_test_secret_value"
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

    def test_missing_content_and_usage(self):
        body = {"choices": [{"finish_reason": "length", "message": {"content": None}}]}
        resp = self.adapter(FakeResponse(body, headers()), []).complete(REQUEST)
        self.assertEqual((resp.status, resp.text, resp.input_tokens), ("ok", None, None))
        self.assertEqual(resp.extra["finish_reason"], "length")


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
