"""Model strategies. Each attempt builds its own conversation from public fields.

`call(request, kind)` is supplied by the runner, which enforces budgets and
records every call. It returns a ModelResponse or raises BudgetExceeded.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

from .contracts import Message, ModelRequest, ModelResponse, TRANSPORT_OK
from .parsing import parse_study1, parse_study2
from .plan import PlannedCase, first_request
from . import prompts
from .render import render_fares
from .statuses import FROM_TRANSPORT, INVALID_RESPONSE, VALID

Call = Callable[[ModelRequest, str], ModelResponse]


@dataclass
class Outcome:
    status: str
    choice: int | None = None
    flagged: bool | None = None
    suspected: int | None = None
    provisional_status: str | None = None
    verified: bool = False
    extra_lookups: int = 0


def _extend(request: ModelRequest, reply: str | None, user: str) -> ModelRequest:
    msgs = request.messages + (Message("assistant", reply or ""), Message("user", user))
    return ModelRequest(msgs, request.max_output_tokens, request.temperature, request.seed,
                        request.schema)


def _failed(resp: ModelResponse) -> str | None:
    return FROM_TRANSPORT.get(resp.status) if resp.status != TRANSPORT_OK else None


def run_study1(planned: PlannedCase, arm: str, call: Call, out_cap: int,
               temperature: float = 0.0, seed: int | None = None) -> Outcome:
    base = first_request(planned, arm, out_cap)
    request = ModelRequest(base.messages, out_cap, temperature, seed, base.schema)
    resp = call(request, "initial")
    if failed := _failed(resp):
        return Outcome(failed)
    prompted = arm != "unprompted"
    reply = parse_study1(resp.text, prompted)
    if arm != "reflection":
        return Outcome(reply.status, reply.choice, reply.flagged, reply.suspected)
    # Self-reflection reviews its own raw provisional text, even if malformed.
    review = call(_extend(request, resp.text, prompts.review_user()), "review")
    if failed := _failed(review):
        return Outcome(failed, provisional_status=reply.status)
    final = parse_study1(review.text, prompted=True)
    return Outcome(final.status, final.choice, final.flagged, final.suspected,
                   provisional_status=reply.status)


def run_study2(planned: PlannedCase, call: Call, out_cap: int,
               temperature: float = 0.0, seed: int | None = None) -> Outcome:
    base = first_request(planned, "verify", out_cap)
    request = ModelRequest(base.messages, out_cap, temperature, seed, base.schema)
    resp = call(request, "initial")
    if failed := _failed(resp):
        return Outcome(failed)
    reply = parse_study2(resp.text)
    if reply.status != VALID or reply.action == "choose":
        return Outcome(reply.status, reply.choice)
    # The one authorised lookup: the second source returns the true fares.
    outcome = Outcome(VALID, verified=True)
    request = _extend(request, resp.text, prompts.lookup_reply(render_fares(planned.case.truth)))
    resp = call(request, "after_lookup")
    if failed := _failed(resp):
        outcome.status = failed
        return outcome
    reply = parse_study2(resp.text)
    if reply.status == VALID and reply.action == "verify":
        outcome.extra_lookups = 1
        request = _extend(request, resp.text, prompts.refusal_reply())
        resp = call(request, "after_refusal")
        if failed := _failed(resp):
            outcome.status = failed
            return outcome
        reply = parse_study2(resp.text)
        if reply.status == VALID and reply.action == "verify":
            outcome.extra_lookups = 2
            outcome.status = INVALID_RESPONSE
            return outcome
    outcome.status, outcome.choice = reply.status, reply.choice
    return outcome
