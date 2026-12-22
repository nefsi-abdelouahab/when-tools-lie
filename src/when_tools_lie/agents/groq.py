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
The API key is held only in memory and never appears in a response or error.
"""
import json
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable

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

    def __init__(self, api_key: str, model: str, *, timeout_s: float = 60.0,
                 options: dict | None = None, opener: Callable = urllib.request.urlopen,
                 clock: Callable[[], float] = time.monotonic):
        if not api_key or not model:
            raise ValueError("An API key and a model are required")
        self._key, self.model, self.timeout_s = api_key, model, timeout_s
        self.options = dict(options or {})
        self._open, self._clock = opener, clock

    def __repr__(self) -> str:  # never show the key
        return f"GroqAdapter(model={self.model!r})"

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

    def complete(self, request: ModelRequest) -> ModelResponse:
        req = urllib.request.Request(
            URL, data=json.dumps(self.body(request)).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json",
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
            return ModelResponse("provider_error", latency_s=latency,
                                 error=f"HTTP {err.code}: {_error_type(err)}", extra=limits)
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


def _error_type(err: urllib.error.HTTPError) -> str:
    """The error classification only; the message body is not copied into logs."""
    try:
        return str(json.loads(err.read().decode("utf-8"))["error"].get("type", "error"))
    except Exception:
        return "error"
