"""Provider-neutral request and response contracts for model adapters.

Adapters are stateless: every request carries its whole conversation, so
two attempts can never share history through the adapter.
"""
from dataclasses import dataclass
from math import ceil
from typing import Protocol

# Transport outcomes an adapter may report. They are not attempt statuses.
TRANSPORT_OK = "ok"
TRANSPORT_STATUSES = (TRANSPORT_OK, "provider_error", "timeout", "rate_limited")


@dataclass(frozen=True)
class Message:
    role: str  # "system", "user" or "assistant"
    content: str


@dataclass(frozen=True)
class ModelRequest:
    messages: tuple[Message, ...]
    max_output_tokens: int
    temperature: float = 0.0
    seed: int | None = None
    schema: str | None = None  # name of a reply schema in schemas.py


@dataclass(frozen=True)
class ModelResponse:
    status: str
    text: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    model_id: str | None = None
    latency_s: float | None = None
    retry_after_s: float | None = None
    error: str | None = None
    # Provider metadata: finish reason, request id, remaining rate-limit capacity.
    extra: dict | None = None

    def __post_init__(self):
        if self.status not in TRANSPORT_STATUSES:
            raise ValueError(f"Unknown transport status: {self.status}")


class Adapter(Protocol):
    name: str

    def complete(self, request: ModelRequest) -> ModelResponse: ...


def estimate_tokens(text: str) -> int:
    """Conservative token estimate: about three characters per token."""
    return ceil(len(text) / 3)


def estimate_request_tokens(request: ModelRequest) -> int:
    """Upper-bound estimate for budget checks: input plus the output cap."""
    return (sum(estimate_tokens(m.content) for m in request.messages)
            + request.max_output_tokens)
