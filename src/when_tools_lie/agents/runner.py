"""Bounded execution, JSONL attempt logs, resume and offline replay.

One JSON object per line: {"type": "attempt", ...} for every started
attempt, {"type": "event", ...} for run start, stop and end. Logs hold
public requests and raw replies, never credentials.
"""
import json
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from ..evaluation.policies import Decision
from ..evaluation.scoring import score_quote, score_verification
from .contracts import Adapter, ModelRequest, ModelResponse, estimate_request_tokens
from .manifest import Manifest, check_seeds_unreserved, live_problems
from .plan import STUDY2_ARM, Plan, build_plan
from .statuses import BUDGET_STOP, scorer_status
from .strategies import Outcome, run_study1, run_study2


class LiveRunRefused(RuntimeError):
    pass


class BudgetExceeded(Exception):
    pass


class _Usage:
    def __init__(self, calls: int = 0, tokens: int = 0):
        self.calls, self.tokens = calls, tokens
        self.last_call_at: float | None = None
        self.remaining_requests: int | None = None  # provider's daily allowance


def is_transport_failure(resp: ModelResponse) -> bool:
    """Failures where the request may never have reached the model: timeouts,
    connection and name-resolution errors, HTTP 5xx. HTTP 4xx (429 is handled
    as a rate limit) and anything the model produced are not transport failures."""
    if resp.status == "timeout":
        return True
    return resp.status == "provider_error" and not (resp.error or "").startswith("HTTP 4")


# Most calls an attempt can make, so a run never starts one it cannot finish.
CALLS_NEEDED = {"reflection": 2, "verify": 3}


class _Caller:
    """Enforces call/token limits, retries and rate limits, and records calls."""

    def __init__(self, adapter: Adapter, manifest: Manifest, usage: _Usage,
                 sleep: Callable[[float], None], clock: Callable[[], float]):
        self.adapter, self.manifest, self.usage = adapter, manifest, usage
        self.sleep, self.clock = sleep, clock
        self.records: list[dict] = []
        self.stop_reason: str | None = None
        self.served_model: str | None = None  # set when the provider served another model

    def __call__(self, request: ModelRequest, kind: str) -> ModelResponse:
        limits = self.manifest.limits
        retry = 0
        while True:
            estimate = estimate_request_tokens(request)
            if (self.usage.calls + 1 > limits.max_calls
                    or self.usage.tokens + estimate > limits.max_tokens):
                self.stop_reason = "limit"
                raise BudgetExceeded
            if self.usage.last_call_at is not None and self.manifest.min_interval_s:
                gap = self.clock() - self.usage.last_call_at
                if gap < self.manifest.min_interval_s:
                    self.sleep(self.manifest.min_interval_s - gap)
            started = self.clock()
            resp = self.adapter.complete(request)
            self.usage.last_call_at = self.clock()
            remaining = (resp.extra or {}).get("remaining_requests")
            if remaining is not None:
                self.usage.remaining_requests = remaining
            known = resp.input_tokens is not None and resp.output_tokens is not None
            used = resp.input_tokens + resp.output_tokens if known else estimate
            self.usage.calls += 1
            self.usage.tokens += used
            self.records.append({
                "kind": kind, "retry": retry, "started_at": started,
                "request": [asdict(m) for m in request.messages],
                "settings": {"max_output_tokens": request.max_output_tokens,
                             "temperature": request.temperature, "seed": request.seed},
                "status": resp.status, "text": resp.text, "error": resp.error,
                "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
                "usage_reported": known, "charged_tokens": used,
                "model_id": resp.model_id, "latency_s": resp.latency_s,
                "extra": resp.extra,
            })
            if resp.status == "rate_limited":
                wait = resp.retry_after_s
                if wait is not None and wait <= self.manifest.rate_limit_max_wait_s:
                    self.sleep(wait)
                    continue  # waiting for a rate limit is not a model retry
                self.stop_reason = "rate_limit"
                raise BudgetExceeded
            if is_transport_failure(resp) and retry < self.manifest.retries:
                retry += 1
                if self.manifest.retry_wait_s:
                    self.sleep(self.manifest.retry_wait_s)
                continue
            if (self.manifest.require_model_match and resp.status == "ok"
                    and resp.model_id and resp.model_id != self.manifest.model):
                self.served_model = resp.model_id
                self.stop_reason = "model_mismatch"
                raise BudgetExceeded
            return resp


def read_log(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _append(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run(manifest: Manifest, adapter: Adapter, log_path: str | Path, *,
        reserved_seeds: str | Path | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time) -> dict:
    """Execute every planned attempt not yet in the log, within the limits."""
    if manifest.mode == "live":
        problems = live_problems(manifest)
        if problems:
            raise LiveRunRefused("Live run refused: " + "; ".join(problems))
        if adapter.name == "mock":
            raise LiveRunRefused("Live run refused: a live manifest needs a live adapter")
    elif adapter.name != "mock":
        raise LiveRunRefused("Mock manifests may only use the mock adapter")
    if reserved_seeds is not None:
        check_seeds_unreserved(manifest, reserved_seeds)
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    plan = build_plan(manifest)
    history = read_log(log_path)
    done = {r["attempt_id"] for r in history if r["type"] == "attempt"}
    usage = _Usage(sum(len(r["calls"]) for r in history if r["type"] == "attempt"),
                   sum(c["charged_tokens"] for r in history if r["type"] == "attempt"
                       for c in r["calls"]))
    mid = manifest.identity()
    _append(log_path, {"type": "event", "event": "run_start", "manifest_id": mid,
                       "at": clock(), "resumed_after": len(done)})
    executed = 0
    stopped = None
    for attempt in plan.order:
        if attempt.attempt_id in done:
            continue
        needed = CALLS_NEEDED.get(attempt.arm, 1)
        if usage.remaining_requests is not None and usage.remaining_requests < needed:
            stopped = "provider_daily_limit"
            _append(log_path, {"type": "event", "event": "stop", "manifest_id": mid,
                               "reason": stopped, "next_attempt": attempt.attempt_id,
                               "remaining_requests": usage.remaining_requests, "at": clock()})
            break
        caller = _Caller(adapter, manifest, usage, sleep, clock)
        planned = plan.cases[attempt.case_key]
        s = manifest.settings
        try:
            if attempt.study == 1:
                outcome = run_study1(planned, attempt.arm, caller, s.max_output_tokens,
                                     s.temperature, s.seed)
            else:
                outcome = run_study2(planned, caller, s.max_output_tokens,
                                     s.temperature, s.seed)
        except BudgetExceeded:
            stopped = caller.stop_reason
            if caller.records:  # a started attempt is kept as a failure, never repeated
                # The lookup reply was delivered only if a call carrying it was sent.
                delivered = any(c["kind"] in ("after_lookup", "after_refusal")
                                for c in caller.records)
                outcome = Outcome(BUDGET_STOP, verified=delivered)
            else:
                _append(log_path, {"type": "event", "event": "stop", "manifest_id": mid,
                                   "reason": stopped, "next_attempt": attempt.attempt_id,
                                   "at": clock()})
                break
        _append(log_path, {
            "type": "attempt", "manifest_id": mid, "attempt_id": attempt.attempt_id,
            "study": attempt.study, "arm": attempt.arm, "case_key": attempt.case_key,
            "status": outcome.status, "choice": outcome.choice, "flagged": outcome.flagged,
            "suspected": outcome.suspected, "provisional_status": outcome.provisional_status,
            "verified": outcome.verified, "extra_lookups": outcome.extra_lookups,
            "fee": planned.case.public.fee if attempt.study == 2 and outcome.verified else 0,
            "calls": caller.records,
        })
        executed += 1
        if stopped:
            event = {"type": "event", "event": "stop", "manifest_id": mid,
                     "reason": stopped, "next_attempt": None, "at": clock()}
            if caller.served_model:
                event["served_model"] = caller.served_model
            _append(log_path, event)
            break
    _append(log_path, {"type": "event", "event": "run_end", "manifest_id": mid,
                       "at": clock(), "executed": executed, "calls": usage.calls,
                       "tokens": usage.tokens})
    remaining = len(plan.order) - len(done) - executed
    return {"executed": executed, "remaining": remaining, "stopped": stopped,
            "calls": usage.calls, "tokens": usage.tokens}


def replay(manifest: Manifest, log_path: str | Path, plan: Plan | None = None) -> list[dict]:
    """Rescore logged attempts with the existing scorers. No network access."""
    plan = plan or build_plan(manifest)
    rows = []
    for record in read_log(Path(log_path)):
        if record["type"] != "attempt":
            continue
        planned = plan.cases[record["case_key"]]
        status = scorer_status(record["status"])
        calls = len(record["calls"])
        if record["study"] == 1:
            flagged = record["flagged"] if record["arm"] != "unprompted" else None
            row = score_quote(planned.case, Decision(record["choice"], flagged,
                                                     record["suspected"], status, calls, 0))
        else:
            row = score_verification(planned.case, record["verified"], record["choice"],
                                     status, incurred_fees=record["fee"])
            row["calls"] = calls
            row["extra_lookups"] = record["extra_lookups"]
        row.update(attempt_id=record["attempt_id"], arm=record["arm"],
                   study=record["study"], cell=planned.cell,
                   provisional_status=record["provisional_status"])
        rows.append(row)
    return rows


__all__ = ["run", "replay", "read_log", "LiveRunRefused", "BudgetExceeded", "STUDY2_ARM"]
