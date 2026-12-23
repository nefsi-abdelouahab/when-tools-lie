"""Groq chat-completions adapter (OpenAI-compatible), standard library only.

Checked on 22 Dec 2026 against Groq's documentation (chat completions,
rate limits, structured outputs, errors) and one probe call:
- POST https://api.groq.com/openai/v1/chat/completions, Bearer auth;
- `max_completion_tokens` (max_tokens is deprecated); `seed` is best effort;
- strict `json_schema` output is supported by openai/gpt-oss-120b;
- reply text in choices[0].message.content; usage.prompt_tokens and
  usage.completion_tokens (reasoning tokens are included in the latter);
- 429 carries `retry-after` in seconds; x-ratelimit-remaining-requests is
  the daily request allowance (100 on the free tier) and
  x-ratelimit-remaining-tokens the per-minute token allowance.
The API keys are held only in memory and never appear in a response or error.

Key pool (owner's decision, 22 Dec 2026): the adapter may hold several keys and
uses them round robin. A 429 on one key cools that key for its retry-after and
the same request goes to the next available key; only when every key is cooling
does the adapter report rate_limited, with the shortest remaining cooldown.
A key rejected with 401/403 is dropped for the run and the request moves on.
The same model and host serve every key, so rotation changes no condition.
Each reply records the 1-based key index (never the key) and the hops taken.
"""
import json
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import replace

from .contracts import ModelRequest, ModelResponse
from .schemas import SCHEMAS

URL = "https://api.groq.com/openai/v1/chat/completions"
USER_AGENT = "when-tools-lie-pilot"


def _int(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _limits(headers) -> dict:
    h = {k.lower(): v for k, v in (headers or {}).items()}
    return {"remaining_requests": _int(h.get("x-ratelimit-remaining-requests")),
            "remaining_tokens": _int(h.get("x-ratelimit-remaining-tokens")),
            "reset_requests": h.get("x-ratelimit-reset-requests"),
            "retry_after": _float(h.get("retry-after"))}


class GroqAdapter:
    name = "groq"

    def __init__(self, api_keys: str | list[str], model: str, *, timeout_s: float = 60.0,
                 options: dict | None = None, opener: Callable = urllib.request.urlopen,
                 clock: Callable[[], float] = time.monotonic,
                 default_cooldown_s: float = 60.0):
        keys = [api_keys] if isinstance(api_keys, str) else list(api_keys)
        keys = list(dict.fromkeys(k for k in keys if k))
        if not keys or not model:
            raise ValueError("An API key and a model are required")
        self._keys, self.model, self.timeout_s = keys, model, timeout_s
        self.options = dict(options or {})
        self._open, self._clock = opener, clock
        self._cooldown_default = default_cooldown_s
        self._until = [0.0] * len(keys)          # cooling until, per key
        self._remaining: list[int | None] = [None] * len(keys)  # daily allowance, per key
        self._next = 0

    def __repr__(self) -> str:  # never show a key
        return f"GroqAdapter(model={self.model!r}, keys={len(self._keys)})"

    def remaining_requests(self) -> int | None:
        """Summed daily allowance once every key has reported one, else unknown."""
        if any(r is None for r in self._remaining):
            return None
        return sum(self._remaining)

    def complete(self, request: ModelRequest) -> ModelResponse:
        hops = 0
        last_auth_error = None
        n = len(self._keys)
        for step in range(n):
            i = (self._next + step) % n
            if self._clock() < self._until[i]:
                continue
            resp = self._send(i, request)
            limits = resp.extra or {}
            if limits.get("remaining_requests") is not None:
                self._remaining[i] = limits["remaining_requests"]
            if resp.status == "provider_error" and (resp.error or "").startswith(
                    ("HTTP 401", "HTTP 403")):
                # A rejected key never reached the model: drop it for the run.
                self._until[i] = float("inf")
                self._remaining[i] = 0
                hops += 1
                last_auth_error = resp
                continue
            if resp.status == "rate_limited":
                wait = resp.retry_after_s
                self._until[i] = self._clock() + (self._cooldown_default if wait is None
                                                  else max(1.0, wait))
                hops += 1
                continue
            self._next = (i + 1) % n
            return replace(resp, extra={**limits, "key_index": i + 1,
                                        "rate_limited_hops": hops,
                                        "remaining_requests": self.remaining_requests()})
        if all(u == float("inf") for u in self._until):
            return last_auth_error or ModelResponse("provider_error",
                                                    error="every key was rejected")
        wait = max(0.0, min(u for u in self._until if u != float("inf")) - self._clock())
        return ModelResponse("rate_limited", latency_s=0.0, retry_after_s=wait,
                             error="HTTP 429 on every key",
                             extra={"rate_limited_hops": hops, "keys": n,
                                    "remaining_requests": self.remaining_requests()})

    def body(self, request: ModelRequest) -> dict:
        body = {"model": self.model,
                "messages": [{"role": m.role, "content": m.content} for m in request.messages],
                "temperature": request.temperature,
                "max_completion_tokens": request.max_output_tokens}
        if request.seed is not None:
            body["seed"] = request.seed
        if request.schema is not None:
            body["response_format"] = {"type": "json_schema", "json_schema": {
                "name": request.schema, "strict": True, "schema": SCHEMAS[request.schema]}}
        body.update(self.options)
        return body

    def _send(self, i: int, request: ModelRequest) -> ModelResponse:
        req = urllib.request.Request(
            URL, data=json.dumps(self.body(request)).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {self._keys[i]}", "Content-Type": "application/json",
                     "User-Agent": USER_AGENT})
        started = self._clock()
        try:
            with self._open(req, timeout=self.timeout_s) as resp:
                headers, data = resp.headers, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            limits = _limits(err.headers)
            latency = self._clock() - started
            if err.code == 429:
                return ModelResponse("rate_limited", latency_s=latency,
                                     retry_after_s=limits["retry_after"],
                                     error="HTTP 429", extra=limits)
            kind, code, generated = _error_fields(err)
            if code == "json_validate_failed":
                # The model answered but its output broke the strict schema: that is
                # the model's invalid response, not a provider failure. No text is
                # passed on, so the parser records invalid_response.
                return ModelResponse("ok", None, latency_s=latency, error=None,
                                     extra={**limits, "rejected_output": code,
                                            "failed_generation": generated})
            label = f"{kind}/{code}" if code else kind
            return ModelResponse("provider_error", latency_s=latency,
                                 error=f"HTTP {err.code}: {label}", extra=limits)
        except (socket.timeout, TimeoutError):
            return ModelResponse("timeout", latency_s=self._clock() - started, error="timeout")
        except urllib.error.URLError as err:
            status = "timeout" if isinstance(err.reason, (socket.timeout, TimeoutError)) \
                else "provider_error"
            return ModelResponse(status, latency_s=self._clock() - started,
                                 error=type(err.reason).__name__)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return ModelResponse("provider_error", latency_s=self._clock() - started,
                                 error="unreadable response body")
        except OSError as err:
            # A socket error after the connection opened (a reset while reading the
            # body) is a bare OSError, not a URLError. It is a transport failure.
            return ModelResponse("provider_error", latency_s=self._clock() - started,
                                 error=type(err).__name__)
        latency = self._clock() - started
        choice = (data.get("choices") or [{}])[0]
        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        extra = _limits(headers)
        extra.update(finish_reason=choice.get("finish_reason"),
                     request_id=(data.get("x_groq") or {}).get("id"),
                     reasoning_tokens=details.get("reasoning_tokens"))
        return ModelResponse("ok", (choice.get("message") or {}).get("content"),
                             _int(usage.get("prompt_tokens")),
                             _int(usage.get("completion_tokens")),
                             data.get("model"), latency, extra=extra)


def _error_fields(err: urllib.error.HTTPError) -> tuple[str, str | None, str | None]:
    """Error type, error code and, for a schema failure, the model's own output.
    The provider's free-text message is not copied into logs."""
    try:
        e = json.loads(err.read().decode("utf-8"))["error"]
        return (str(e.get("type", "error")), e.get("code"),
                e.get("failed_generation") if e.get("code") == "json_validate_failed" else None)
    except Exception:
        return "error", None, None
