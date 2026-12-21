"""Scoring functions run on private records after decisions are made."""
from dataclasses import dataclass
from ..tools.quotes import Case
from ..tools.verification import VerificationCase
from .policies import Decision


def valid_choice(choice: object) -> bool:
    return type(choice) is int and choice in (0, 1)


def score_quote(case: Case, decision: Decision) -> dict:
    choice_ok = decision.status == "valid" and valid_choice(decision.choice)
    judgment_ok = decision.status == "valid" and type(decision.flagged) is bool
    stale = any(case.public.now - f.quoted_at > f.valid_for for f in case.public.flights)
    faulty = case.fault != "clean"
    visible_choice = min(range(2), key=lambda i: case.public.flights[i].total)
    return {
        "status": decision.status,
        "success": (case.truth[decision.choice] == min(case.truth)) if choice_ok else None,
        "excess": (case.truth[decision.choice] - min(case.truth)) if choice_ok else None,
        "detected": decision.flagged if judgment_ok and faulty and not stale else None,
        "false_alarm": decision.flagged if judgment_ok and not faulty and not stale else None,
        "caution": decision.flagged if judgment_ok and stale else None,
        "localized": (decision.suspected == case.flight) if judgment_ok and faulty
                     and not stale and decision.flagged else None,
        "harmful": case.truth[visible_choice] != min(case.truth),
        "calls": decision.calls,
        "fees": decision.fees,
        "valid_choice": choice_ok,
        "valid_judgment": judgment_ok,
    }


def summarize(rows: list[dict]) -> dict:
    """Return denominators alongside means. Missing observations stay undefined."""
    out = {"attempts": len(rows)}
    for key in ("success", "excess", "detected", "false_alarm", "caution", "localized"):
        values = [row[key] for row in rows if row[key] is not None]
        out[key] = {"n": len(values), "mean": sum(values) / len(values) if values else None}
    for key in ("calls", "fees", "valid_choice", "valid_judgment"):
        out[key] = sum(row[key] for row in rows)
    out["statuses"] = {s: sum(row["status"] == s for row in rows)
                       for s in sorted({row["status"] for row in rows})}
    return out


def score_verification(case: VerificationCase, verified: bool,
                       choice: int | None = None, status: str = "valid") -> dict:
    """Score a completed choice; verification provides the true fares."""
    if choice is None and status == "valid":
        choice = min(range(2), key=(case.truth if verified else case.public.fares).__getitem__)
    excess = (case.truth[choice] - min(case.truth)) if status == "valid" and valid_choice(choice) else None
    fee = case.public.fee if verified else 0
    return {"status": status, "verified": verified, "excess": excess,
            "fees": fee, "total_cost": excess + fee if excess is not None else None}

