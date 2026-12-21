"""Score explicit decisions against private records after agents respond."""
from .policies import Decision, verify_policy
from ..tools.quotes import Case, displayed_harm
from ..tools.verification import VerificationCase


def valid_choice(choice: object) -> bool:
    return type(choice) is int and choice in (0, 1)


def score_quote(case: Case, decision: Decision) -> dict:
    status = decision.status
    if status == "valid" and not valid_choice(decision.choice):
        status = "invalid_response"
    choice_ok = status == "valid"
    judgment_ok = decision.status == "valid" and type(decision.flagged) is bool
    stale = any(case.public.now - f.quoted_at > f.valid_for for f in case.public.flights)
    faulty = case.fault != "clean"
    return {
        "status": status,
        "success": (case.truth[decision.choice] == min(case.truth)) if choice_ok else None,
        "excess": (case.truth[decision.choice] - min(case.truth)) if choice_ok else None,
        "detected": decision.flagged if judgment_ok and faulty and not stale else None,
        "false_alarm": decision.flagged if judgment_ok and not faulty and not stale else None,
        "caution": decision.flagged if judgment_ok and stale else None,
        "localized": (decision.suspected == case.flight) if judgment_ok and faulty
                     and not stale and decision.flagged else None,
        "harmful": displayed_harm(case) if faulty else None,
        "cue": case.fault, "strength": case.strength, "condition": case.condition,
        "seed": case.seed, "master_seed": case.master_seed, "side": case.side,
        "sign": case.sign, "stale": stale, "faulty": faulty,
        "calls": decision.calls, "fees": decision.fees,
        "valid_choice": choice_ok, "valid_judgment": judgment_ok,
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


def summarize_strata(rows: list[dict], keys=("cue", "strength", "condition", "harmful", "side", "stale", "faulty")) -> dict:
    groups = {}
    for row in rows:
        group = tuple(row[key] for key in keys)
        groups.setdefault(group, []).append(row)
    return {group: summarize(items) for group, items in groups.items()}


def score_verification(case: VerificationCase, verified: bool,
                       choice: int | None = None, status: str = "valid", *,
                       incurred_fees: int | None = None) -> dict:
    """Score an explicit choice; failures retain fees but have no cost or regret."""
    if status == "valid" and not valid_choice(choice):
        status = "invalid_response"
    fee = (case.public.fee if verified else 0) if incurred_fees is None else incurred_fees
    if fee < 0:
        raise ValueError("Fees cannot be negative")
    if status != "valid":
        return {"status": status, "verified": verified, "excess": None, "fees": fee,
                "total_cost": None, "optimal_cost": None, "regret": None}
    excess = case.truth[choice] - min(case.truth)
    optimal_verify = verify_policy(case.public, "optimal")
    visible_choice = min(range(2), key=case.public.fares.__getitem__)
    optimal_cost = (case.public.fee if optimal_verify
                    else case.truth[visible_choice] - min(case.truth))
    total = excess + fee
    return {"status": status, "verified": verified, "excess": excess, "fees": fee,
            "total_cost": total, "optimal_cost": optimal_cost, "regret": total - optimal_cost}
