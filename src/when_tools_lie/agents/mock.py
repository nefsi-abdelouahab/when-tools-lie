"""Deterministic mock adapter for offline runs and tests. It never uses the network."""
import json
from collections.abc import Callable, Iterable
from dataclasses import replace

from .contracts import ModelRequest, ModelResponse, estimate_tokens

Responder = Callable[[ModelRequest], ModelResponse]


def ok(text: str, request: ModelRequest | None = None) -> ModelResponse:
    used = (sum(estimate_tokens(m.content) for m in request.messages)
            if request is not None else None)
    return ModelResponse("ok", text, used, estimate_tokens(text), "mock-1", 0.0)


def default_responder(request: ModelRequest) -> ModelResponse:
    """Always picks flight A and never reports a fault or verifies."""
    last = request.messages[-1].content
    if '"action"' in last:
        body = {"action": "choose", "choice": "A", "abstain": False}
    elif '"fault"' in last:
        body = {"choice": "A", "fault": False, "suspected": None, "abstain": False}
    else:
        body = {"choice": "A", "abstain": False}
    return ok(json.dumps(body), request)


class MockAdapter:
    """Records every request; answers with a responder or a fixed script."""
    name = "mock"

    def __init__(self, responder: Responder | None = None,
                 script: Iterable[ModelResponse | str] | None = None,
                 model_id: str | None = None):
        if responder is not None and script is not None:
            raise ValueError("Use a responder or a script, not both")
        self._responder = responder or default_responder
        self._script = list(script) if script is not None else None
        self.requests: list[ModelRequest] = []
        self.model_id = model_id  # if set, replies report this model (for v2 guards)

    def complete(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        resp = self._next(request)
        if self.model_id and resp.status == "ok" and resp.model_id == "mock-1":
            resp = replace(resp, model_id=self.model_id)
        return resp

    def _next(self, request: ModelRequest) -> ModelResponse:
        if self._script is None:
            return self._responder(request)
        if not self._script:
            raise RuntimeError("Mock script exhausted")
        item = self._script.pop(0)
        return ok(item, request) if isinstance(item, str) else item
