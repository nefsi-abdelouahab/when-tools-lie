"""Offline pilot report: coverage, response quality, scripted controls,
pre-specified comparisons and provisional sample sizes. No network access.

Every figure is recomputed from the saved log and the private case plan, so
the report can be regenerated from runs/<name>.jsonl at any time.
"""
from collections import Counter, defaultdict
from pathlib import Path
from math import ceil, sqrt
from random import Random
from statistics import mean, median, pvariance, variance

from ..evaluation.policies import (always_trust, rule_checker, scripted_verification,
                                   verify_policy)
from ..evaluation.scoring import score_quote, score_verification
from .contracts import estimate_tokens
from .manifest import Manifest
from .plan import STUDY1_ARMS, STUDY2_ARM, UNAVAILABLE, build_plan
from .runner import read_log, replay

Z_ALPHA = 1.959964  # two-sided alpha = 0.05
Z_POWER = 0.841621  # power = 0.80


def wilson(k: int, n: int, z: float = Z_ALPHA) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))


def sample_size(sd: float | None, delta: float, z_alpha: float = Z_ALPHA,
                z_power: float = Z_POWER) -> int | None:
    """Units needed to detect a mean difference `delta` given the per-unit
    standard deviation of the paired difference (normal approximation)."""
    if sd is None or sd <= 0 or delta <= 0:
        return None
    return ceil(((z_alpha + z_power) * sd / delta) ** 2)


def _paired(values: list[float], delta: float, unit: str, comparison: str,
            outcome: str, assumptions: str) -> dict:
    out = {"comparison": comparison, "outcome": outcome, "unit": unit,
           "n": len(values), "smallest_effect": delta, "assumptions": assumptions}
    if len(values) < 2:
        return {**out, "sufficient": False,
                "note": "fewer than two paired units: no variance estimate"}
    sd = sqrt(variance(values))
    n = sample_size(sd, delta)
    out.update(mean_difference=mean(values), sd_difference=sd,
               ci95_half_width=Z_ALPHA * sd / sqrt(len(values)))
    if n is None:
        return {**out, "sufficient": False,
                "note": "no variation in the paired difference: no supported size"}
    return {**out, "sufficient": True, "units_needed": n}


def _study1_key(case_key: str) -> tuple[str, str]:
    """(cell, pair index): a fault case and its clean partner share it."""
    _, cell, index, _role = case_key.split("/")
    return cell, index


def _study2_cluster(case_key: str) -> str:
    """The six fee ratios of one draw share fares and truth: keep them together."""
    _, cell, draw = case_key.split("/")
    p, gap, _ratio = cell.split("-")
    return f"{p}-{gap}-{draw}"


def coverage(manifest: Manifest, records: list[dict]) -> dict:
    plan = build_plan(manifest)
    attempts = [r for r in records if r["type"] == "attempt"]
    seen = Counter(r["attempt_id"] for r in attempts)
    planned_cells: dict[tuple[str, str], int] = Counter()
    valid_cells: dict[tuple[str, str], int] = Counter()
    by_id = {r["attempt_id"]: r for r in attempts}
    for a in plan.order:
        cell = plan.cases[a.case_key].cell
        planned_cells[(a.arm, cell)] += 1
        if by_id.get(a.attempt_id, {}).get("status") == "valid":
            valid_cells[(a.arm, cell)] += 1
    missing_valid = sorted(f"{arm}:{cell}" for (arm, cell), n in planned_cells.items()
                           if valid_cells[(arm, cell)] == 0)
    thin = sorted(f"{arm}:{cell}" for (arm, cell), n in planned_cells.items()
                  if 0 < valid_cells[(arm, cell)] < n)
    return {"planned_attempts": len(plan.order), "logged_attempts": len(attempts),
            "repeated_attempts": sum(1 for n in seen.values() if n > 1),
            "unlogged_attempts": len({a.attempt_id for a in plan.order} - set(seen)),
            "cells": len({c for _, c in planned_cells}),
            "cells_without_a_valid_attempt": missing_valid,
            "cells_with_some_failed_attempts": len(thin),
            "unavailable_cells": [list(c) for c in UNAVAILABLE]}


def quality(records: list[dict]) -> dict:
    attempts = [r for r in records if r["type"] == "attempt"]
    calls = [c for r in attempts for c in r["calls"]]
    by_arm = {arm: dict(Counter(r["status"] for r in attempts if r["arm"] == arm))
              for arm in (*STUDY1_ARMS, STUDY2_ARM)}
    errors = Counter()
    for c in calls:
        if c["status"] != "ok":
            errors[c["error"] or c["status"]] += 1
    finish = Counter((c["extra"] or {}).get("finish_reason") for c in calls
                     if c["status"] == "ok")
    reflection_changed = sum(
        1 for r in attempts if r["arm"] == "reflection" and r["status"] == "valid"
        and len(r["calls"]) == 2 and r["calls"][0]["text"] != r["calls"][1]["text"])
    sessions = [r for r in records if r.get("event") == "run_start"]
    return {
        "attempt_statuses_by_arm": by_arm,
        "calls": len(calls),
        "calls_by_status": dict(Counter(c["status"] for c in calls)),
        "non_ok_calls_by_error": dict(errors.most_common()),
        "finish_reasons": {str(k): v for k, v in finish.items()},
        "schema_rejected_outputs": sum(1 for c in calls
                                       if (c["extra"] or {}).get("rejected_output")),
        "tokens_charged": sum(c["charged_tokens"] for c in calls),
        "usage_unreported_calls": sum(1 for c in calls if not c["usage_reported"]),
        "mean_latency_s": mean(c["latency_s"] for c in calls if c["latency_s"] is not None),
        "model_ids": dict(Counter(c["model_id"] for c in calls if c["model_id"])),
        "keys_used": len({(c["extra"] or {}).get("key_index") for c in calls} - {None}),
        "reflection_reply_changed_after_review": reflection_changed,
        "sessions": len(sessions),
    }


def _rate(rows: list[dict], key: str) -> dict:
    vals = [r[key] for r in rows if r[key] is not None]
    k = sum(bool(v) for v in vals)
    ci = wilson(k, len(vals))
    return {"k": k, "n": len(vals), "rate": k / len(vals) if vals else None,
            "wilson95": list(ci) if ci else None}


def study1_tables(manifest: Manifest, rows: list[dict]) -> dict:
    plan = build_plan(manifest)
    s1 = [r for r in rows if r["study"] == 1]
    groups = {"all": lambda r: True,
              "harmful_faults": lambda r: r["faulty"] and r["harmful"],
              "harmless_faults": lambda r: r["faulty"] and r["harmful"] is False,
              "clean": lambda r: not r["faulty"]}
    cues = ("none", "arithmetic", "range", "stale")
    model = {}
    for arm in STUDY1_ARMS:
        a = [r for r in s1 if r["arm"] == arm and r["status"] == "valid"]
        model[arm] = {name: _rate([r for r in a if f(r)], "success")
                      for name, f in groups.items()}
        model[arm]["harmful_by_cue"] = {
            cue: _rate([r for r in a if r["faulty"] and r["harmful"] and r["cue"] == cue],
                       "success") for cue in cues}
        if arm != "unprompted":
            model[arm]["detected"] = _rate(a, "detected")
            model[arm]["false_alarm"] = _rate(a, "false_alarm")
            model[arm]["caution_on_stale"] = _rate(a, "caution")
            model[arm]["localized"] = _rate(a, "localized")
    scripted = {}
    cases = [p for p in plan.cases.values() if p.study == 1]
    for name, policy in (("always_trust", always_trust), ("rule_checker", rule_checker)):
        srows = [score_quote(p.case, policy(p.case.public)) for p in cases]
        scripted[name] = {g: _rate([r for r in srows if f(r)], "success")
                          for g, f in groups.items()}
        scripted[name]["harmful_by_cue"] = {
            cue: _rate([r for r in srows if r["faulty"] and r["harmful"]
                        and r["cue"] == cue], "success") for cue in cues}
    return {"model": model, "scripted": scripted}


def study2_tables(manifest: Manifest, rows: list[dict]) -> dict:
    plan = build_plan(manifest)
    s2 = [r for r in rows if r["study"] == 2 and r["status"] == "valid"]
    cases = {k: p for k, p in plan.cases.items() if p.study == 2}

    def summary(rs):
        return {"n": len(rs), "mean_regret": mean(r["regret"] for r in rs) if rs else None,
                "median_regret": median(r["regret"] for r in rs) if rs else None,
                "max_regret": max(r["regret"] for r in rs) if rs else None,
                "verify_rate": mean(bool(r["verified"]) for r in rs) if rs else None,
                "mean_total_cost": mean(r["total_cost"] for r in rs) if rs else None}
    by_p = defaultdict(list)
    for r in s2:
        by_p[r["cell"].split("-")[0]].append(r)
    agree = [r["verified"] == verify_policy(cases[r["attempt_id"].split("|")[0]].case.public,
                                            "optimal") for r in s2]
    k = sum(agree)
    ci = wilson(k, len(agree))
    model = {"all": summary(s2), "by_fault_rate": {p: summary(v) for p, v in sorted(by_p.items())},
             "extra_lookups": sum(r["extra_lookups"] for r in s2),
             "by_verified": {str(v): {**summary([r for r in s2 if r["verified"] == v]),
                                      "wrong_choices": sum(1 for r in s2 if r["verified"] == v
                                                           and r["excess"] > 0)}
                             for v in (True, False)},
             "verify_decision_matches_optimal": {"k": k, "n": len(agree),
                                                 "wilson95": list(ci) if ci else None}}
    valid_keys = {r["attempt_id"].split("|")[0] for r in s2}
    scripted, scripted_same = {}, {}
    for policy in ("never", "always", "optimal"):
        srows, same = [], []
        for key, p in cases.items():
            d = scripted_verification(p.case, policy)
            row = score_verification(p.case, d.verified, d.choice)
            srows.append(row)
            if key in valid_keys:
                same.append(row)
        scripted[policy] = summary(srows)
        scripted_same[policy] = summary(same)
    return {"model": model, "scripted": scripted,
            "scripted_on_model_valid_tasks": scripted_same}


def comparisons(manifest: Manifest, rows: list[dict]) -> dict:
    a = manifest.analysis
    delta_pp = a["paired_min_effect_pp"] / 100
    s1 = {(r["attempt_id"].split("|")[0], r["arm"]): r for r in rows if r["study"] == 1}
    keys = {k for k, _ in s1}

    # Pre-specified 1: the unprompted arm on harmful arithmetic faults.
    un = [r for (k, arm), r in s1.items() if arm == "unprompted" and r["status"] == "valid"
          and r["faulty"] and r["harmful"] and r["cue"] == "arithmetic"]
    k = sum(bool(r["success"]) for r in un)
    ci = wilson(k, len(un))
    unprompted = {"criterion": a["unprompted_criterion"], "k": k, "n": len(un),
                  "wilson95": list(ci) if ci else None,
                  "met": bool(ci and ci[0] > 0.5),
                  "sizing": ("not applicable: the observed rate is below 0.5, so no "
                             "sample size makes the lower bound exceed 0.5"
                             if len(un) and k / len(un) <= 0.5 else None)}

    def diffs(arm1, arm2, outcome, include):
        out = []
        for key in sorted(keys):
            r1, r2 = s1.get((key, arm1)), s1.get((key, arm2))
            if not r1 or not r2 or not include(r1):
                continue
            v1, v2 = r1.get(outcome), r2.get(outcome)
            if v1 is None or v2 is None:
                continue
            out.append(float(bool(v1)) - float(bool(v2)))
        return out

    # Fault cases only: each fault case is the single fault of its clean/fault
    # pair, so a task is one independent unit.
    detection = _paired(
        diffs("reflection", "direct", "detected", lambda r: r["faulty"]), delta_pp,
        "fault case answered validly in both arms", "reflection minus direct",
        "fault detected (flagged), non-stale fault cases",
        "normal approximation to the paired difference; pilot SD taken as the true SD")
    prompting = _paired(
        diffs("direct", "unprompted", "success", lambda r: r["faulty"] and r["harmful"]),
        delta_pp, "harmful fault case answered validly in both arms",
        "direct minus unprompted (supplementary, not pre-specified)",
        "correct choice on harmful fault cases",
        "normal approximation to the paired difference; pilot SD taken as the true SD")

    # Study 2: one model strategy, so the comparison is its mean regret against
    # the optimal policy (regret 0 by definition), clustered by draw.
    clusters = defaultdict(list)
    for r in rows:
        if r["study"] == 2 and r["status"] == "valid":
            clusters[_study2_cluster(r["attempt_id"].split("|")[0])].append(r["regret"])
    cmeans = [mean(v) for v in clusters.values()]
    tasks = [x for v in clusters.values() for x in v]
    size = mean(len(v) for v in clusters.values()) if clusters else 0
    study2 = _paired(cmeans, a["study2_min_effect_dzd"], "draw (its fee-ratio variants together)",
                     "model regret against the optimal policy",
                     "mean regret against the optimal policy (DZD)",
                     "cluster means treated as independent units; pilot SD as true SD")
    if study2.get("sufficient"):
        icc_note = None
        if len(tasks) > 1 and pvariance(tasks) > 0:
            icc_note = round(pvariance(cmeans) * size / pvariance(tasks), 2)
        study2.update(mean_tasks_per_cluster=round(size, 2),
                      tasks_needed=ceil(study2["units_needed"] * size),
                      variance_inflation_vs_independent_tasks=icc_note)
    return {"unprompted_criterion": unprompted, "detection_reflection_vs_direct": detection,
            "prompting_direct_vs_unprompted": prompting, "study2_regret": study2}


def bootstrap(units: dict[str, list], statistic, seed: int, resamples: int,
              with_p: bool = False) -> dict:
    """Percentile cluster bootstrap. Each resample draws whole units with
    replacement and keeps every item of a drawn unit together. With `with_p`,
    it adds a two-sided p-value: twice the share of resampled values on the
    far side of zero, capped at 1."""
    names = sorted(units)
    items = [x for n in names for x in units[n]]
    point = statistic(items) if items else None
    if len(names) < 2 or point is None:
        return {"estimate": point, "units": len(names), "sufficient": False,
                "note": "fewer than two resampling units: no supported interval"}
    rng = Random(seed)
    stats = []
    for _ in range(resamples):
        sample = [x for _ in names for x in units[names[rng.randrange(len(names))]]]
        value = statistic(sample) if sample else None
        if value is not None:
            stats.append(value)
    stats.sort()
    if not stats or stats[0] == stats[-1]:
        return {"estimate": point, "units": len(names), "sufficient": False,
                "note": "no variation across resamples: no supported interval"}
    lo = stats[int(0.025 * (len(stats) - 1))]
    hi = stats[int(0.975 * (len(stats) - 1))]
    out = {"estimate": point, "units": len(names), "items": len(items),
           "ci95": [lo, hi], "resamples": len(stats), "sufficient": True}
    if with_p:
        below = sum(1 for v in stats if v <= 0) / len(stats)
        above = sum(1 for v in stats if v >= 0) / len(stats)
        out["p_two_sided"] = min(1.0, 2 * min(below, above))
    return out


def _mean(xs):
    return mean(xs) if xs else None


def _pair_unit(case_key: str) -> str:
    cell, index = _study1_key(case_key)
    return f"{cell}/{index}"


def _verdict(result: dict, delta: float) -> dict:
    if not result.get("sufficient"):
        return {**result, "criterion_met": None}
    lo, hi = result["ci95"]
    return {**result, "smallest_effect": delta,
            "ci_excludes_zero": lo > 0 or hi < 0,
            "estimate_at_least_smallest_effect": abs(result["estimate"]) >= delta,
            "criterion_met": (lo > 0 or hi < 0) and abs(result["estimate"]) >= delta}


def evaluation_comparisons(manifest: Manifest, rows: list[dict]) -> dict:
    """The comparisons pre-registered in a version 2 manifest, with
    bootstrap intervals over whole clean/fault pairs (Study 1) or draws (Study 2)."""
    a = manifest.analysis
    seed, b = a["bootstrap_seed"], a["bootstrap_resamples"]
    delta = a["paired_min_effect_pp"] / 100
    plan = build_plan(manifest)
    s1 = {(r["attempt_id"].split("|")[0], r["arm"]): r for r in rows if r["study"] == 1}

    def paired_units(arm1, arm2, outcome, include):
        units = defaultdict(list)
        for key in sorted({k for k, _ in s1}):
            r1, r2 = s1.get((key, arm1)), s1.get((key, arm2))
            if not r1 or not r2 or not include(r1):
                continue
            v1, v2 = r1.get(outcome), r2.get(outcome)
            if v1 is None or v2 is None:
                continue
            units[_pair_unit(key)].append(float(bool(v1)) - float(bool(v2)))
        return units

    detection = _verdict(bootstrap(paired_units("reflection", "direct", "detected",
                                                lambda r: r["faulty"]), _mean, seed, b), delta)
    prompting = bootstrap(paired_units("direct", "unprompted", "success",
                                       lambda r: r["faulty"] and r["harmful"]), _mean, seed, b)

    un = [r for (k, arm), r in s1.items() if arm == "unprompted" and r["status"] == "valid"
          and r["faulty"] and r["harmful"] and r["cue"] == "arithmetic"]
    k = sum(bool(r["success"]) for r in un)
    ci = wilson(k, len(un))
    unprompted = {"criterion": a["unprompted_criterion"], "k": k, "n": len(un),
                  "wilson95": list(ci) if ci else None,
                  "criterion_met": bool(ci and ci[0] > 0.5) if ci else None}

    # Study 2: agreement with the optimal decision, model minus never-verify,
    # paired by task; never-verify agrees exactly when optimal does not verify.
    agree_units, regret_units = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["study"] != 2 or r["status"] != "valid":
            continue
        key = r["attempt_id"].split("|")[0]
        case = plan.cases[key].case
        optimal = verify_policy(case.public, "optimal")
        unit = _study2_cluster(key)
        agree_units[unit].append(float(r["verified"] == optimal) - float(not optimal))
        d = scripted_verification(case, "never")
        never_regret = score_verification(case, d.verified, d.choice)["regret"]
        regret_units[unit].append(r["regret"] - never_regret)
    agreement = _verdict(bootstrap(agree_units, _mean, seed, b),
                         a["study2_min_effect_pp"] / 100)
    agreement["comparator"] = a["study2_comparator"]
    regret = bootstrap(regret_units, _mean, seed, b)
    regret.update(comparison="model minus never-verify, mean regret (DZD), secondary",
                  smallest_effect=a["study2_min_effect_dzd"])
    return {"study1_detection_reflection_minus_direct": detection,
            "study1_unprompted_criterion": unprompted,
            "study1_correct_choice_direct_minus_unprompted_supplementary": prompting,
            "study2_agreement_model_minus_never": agreement,
            "study2_regret_model_minus_never_secondary": regret}


def study1_breakdown(manifest: Manifest, rows: list[dict]) -> dict:
    """Per arm and cue x strength x harm (clean cases by condition), with the
    scripted controls on the same valid cases."""
    plan = build_plan(manifest)
    out = {}
    metrics = ("success", "detected", "false_alarm", "caution", "localized")
    for arm in STUDY1_ARMS:
        groups = defaultdict(list)
        for r in rows:
            if r["study"] != 1 or r["arm"] != arm or r["status"] != "valid":
                continue
            name = (f"{r['cue']}-s{r['strength']}-{'harmful' if r['harmful'] else 'harmless'}"
                    if r["faulty"] else f"clean-{r['condition']}")
            groups[name].append(r)
        table = {}
        for name, rs in sorted(groups.items()):
            entry = {"model": {m: _rate(rs, m) for m in metrics
                               if arm != "unprompted" or m == "success"}}
            for pname, policy in (("always_trust", always_trust), ("rule_checker", rule_checker)):
                srows = [score_quote(plan.cases[r["attempt_id"].split("|")[0]].case,
                                     policy(plan.cases[r["attempt_id"].split("|")[0]].case.public))
                         for r in rs]
                entry[pname] = {"success": _rate(srows, "success")}
            table[name] = entry
        out[arm] = table
    return out


def study2_by_ratio(manifest: Manifest, rows: list[dict]) -> dict:
    plan = build_plan(manifest)
    groups = defaultdict(list)
    for r in rows:
        if r["study"] == 2 and r["status"] == "valid":
            groups[r["cell"].split("-r")[-1]].append(r)

    def summary(rs, decisions):
        return {"n": len(rs), "verify_rate": _mean([float(v) for v in decisions]),
                "mean_regret": _mean([x["regret"] for x in rs]),
                "mean_total_cost": _mean([x["total_cost"] for x in rs])}
    out = {}
    for ratio, rs in sorted(groups.items()):
        cases = [plan.cases[r["attempt_id"].split("|")[0]].case for r in rs]
        optimal = [verify_policy(c.public, "optimal") for c in cases]
        entry = {"model": {**summary(rs, [r["verified"] for r in rs]),
                           "agreement": _mean([float(r["verified"] == o)
                                               for r, o in zip(rs, optimal)])}}
        for policy in ("never", "always", "optimal"):
            ds = [scripted_verification(c, policy) for c in cases]
            srows = [score_verification(c, d.verified, d.choice) for c, d in zip(cases, ds)]
            entry[policy] = {**summary(srows, [d.verified for d in ds]),
                             "agreement": _mean([float(d.verified == o)
                                                 for d, o in zip(ds, optimal)])}
        out[ratio] = entry
    return out


def failures_by_arm(records: list[dict]) -> dict:
    out = {}
    for arm in (*STUDY1_ARMS, STUDY2_ARM):
        attempts = [r for r in records if r["type"] == "attempt" and r["arm"] == arm]
        calls = [c for r in attempts for c in r["calls"]]
        first = [c for c in calls if c["retry"] == 0]
        out[arm] = {"attempts": len(attempts), "first_try_calls": len(first),
                    "first_try_failures": sum(1 for c in first if c["status"] != "ok"),
                    "retries": sum(1 for c in calls if c["retry"] > 0),
                    "failed_attempts": sum(1 for r in attempts if r["status"] != "valid")}
    return out


def report(manifest: Manifest, log_path) -> dict:
    records = read_log(Path(log_path))
    rows = replay(manifest, log_path)
    out = {"manifest": manifest.name, "manifest_id": manifest.identity(),
           "model": manifest.model, "per_cell": manifest.per_cell,
           "coverage": coverage(manifest, records), "quality": quality(records),
           "study1": study1_tables(manifest, rows), "study2": study2_tables(manifest, rows),
           "comparisons": comparisons(manifest, rows),
           "study1_breakdown": study1_breakdown(manifest, rows),
           "study2_by_ratio": study2_by_ratio(manifest, rows),
           "failures_by_arm": failures_by_arm(records)}
    if manifest.manifest_version == "2":
        out["evaluation"] = evaluation_comparisons(manifest, rows)
    return out


# --- Robustness checks (manifest version 3): comparisons across runs -------------

def holm(pvalues: dict[str, float | None], alpha: float) -> dict[str, bool | None]:
    """Holm's step-down rule. A test without a p-value is not decided (None)
    and the others are corrected over the tests that have one."""
    ranked = sorted((p, name) for name, p in pvalues.items() if p is not None)
    decisions: dict[str, bool | None] = {n: None for n, p in pvalues.items() if p is None}
    rejecting = True
    for i, (p, name) in enumerate(ranked):
        rejecting = rejecting and p <= alpha / (len(ranked) - i)
        decisions[name] = rejecting
    return decisions


def _ratio(cell: str) -> float | None:
    r = cell.split("-r")[-1]
    return None if r == "none" else float(r)


def _harmful_arithmetic_unprompted(rows: list[dict]) -> dict[str, dict]:
    return {r["attempt_id"].split("|")[0]: r for r in rows
            if r["study"] == 1 and r["arm"] == "unprompted" and r["status"] == "valid"
            and r["faulty"] and r["harmful"] and r["cue"] == "arithmetic"}


def _verify_rows(rows: list[dict]) -> dict[str, dict]:
    return {r["attempt_id"].split("|")[0]: r for r in rows
            if r["study"] == 2 and r["status"] == "valid" and _ratio(r["cell"]) is not None}


def fee_sensitivity(items: list[tuple[float, float]]) -> float | None:
    """Verify rate at loss-to-fee ratios above 1 minus the rate below 1."""
    above = [v for ratio, v in items if ratio > 1]
    below = [v for ratio, v in items if ratio < 1]
    return mean(above) - mean(below) if above and below else None


def run_summary(manifest: Manifest, records: list[dict], rows: list[dict]) -> dict:
    """One setting's measures: the unprompted criterion, direct-arm detection,
    fee sensitivity, agreement, regret and how many output tokens were reasoning."""
    plan = build_plan(manifest)
    un = list(_harmful_arithmetic_unprompted(rows).values())
    k = sum(bool(r["success"]) for r in un)
    ci = wilson(k, len(un))
    direct = [r for r in rows if r["study"] == 1 and r["arm"] == "direct"
              and r["status"] == "valid"]
    s2 = list(_verify_rows(rows).values())
    agree = [r["verified"] == verify_policy(plan.cases[r["attempt_id"].split("|")[0]].case.public,
                                            "optimal") for r in s2]
    ok_calls = [c for r in records if r["type"] == "attempt" for c in r["calls"]
                if c["status"] == "ok" and c.get("output_tokens") is not None]
    hidden = [max(0, c["output_tokens"] - estimate_tokens(c.get("text") or "")) for c in ok_calls]
    ka = sum(agree)
    cia = wilson(ka, len(agree))
    return {
        "manifest": manifest.name, "model": manifest.model,
        "reasoning_effort": manifest.provider_options.get("reasoning_effort"),
        "unprompted_harmful_arithmetic": {"k": k, "n": len(un),
                                          "wilson95": list(ci) if ci else None,
                                          "criterion_met": bool(ci and ci[0] > 0.5) if ci else None},
        "direct_detected": _rate([r for r in direct if r["faulty"]], "detected"),
        "direct_false_alarm": _rate([r for r in direct if not r["faulty"]], "false_alarm"),
        "verify_rate_ratio_below_1": _mean([float(r["verified"]) for r in s2
                                            if _ratio(r["cell"]) < 1]),
        "verify_rate_ratio_above_1": _mean([float(r["verified"]) for r in s2
                                            if _ratio(r["cell"]) > 1]),
        "fee_sensitivity": fee_sensitivity([(_ratio(r["cell"]), float(r["verified"])) for r in s2]),
        "agreement_with_optimal": {"k": ka, "n": len(agree),
                                   "wilson95": list(cia) if cia else None},
        "mean_regret": _mean([r["regret"] for r in s2]),
        "mean_output_tokens": _mean([c["output_tokens"] for c in ok_calls]),
        "mean_output_tokens_beyond_reply": _mean(hidden),
    }


def compare_runs(control: Manifest, control_rows: list[dict], treatment: Manifest,
                 treatment_rows: list[dict]) -> dict:
    """Treatment minus control on the two primary measures, paired by case and
    using only items valid in both runs."""
    if not control.seed_group or control.seed_group != treatment.seed_group:
        raise ValueError("Runs can be compared only within one seed group")
    a = treatment.analysis
    seed, b = a["bootstrap_seed"], a["bootstrap_resamples"]
    c1, t1 = _harmful_arithmetic_unprompted(control_rows), _harmful_arithmetic_unprompted(treatment_rows)
    s1_units = defaultdict(list)
    for key in sorted(set(c1) & set(t1)):
        s1_units[_pair_unit(key)].append(float(bool(t1[key]["success"]))
                                         - float(bool(c1[key]["success"])))
    c2, t2 = _verify_rows(control_rows), _verify_rows(treatment_rows)
    s2_units = defaultdict(list)
    for key in sorted(set(c2) & set(t2)):
        s2_units[_study2_cluster(key)].append(
            (_ratio(c2[key]["cell"]), float(t2[key]["verified"]), float(c2[key]["verified"])))

    def sensitivity_difference(items):
        t = fee_sensitivity([(r, vt) for r, vt, _ in items])
        c = fee_sensitivity([(r, vc) for r, _, vc in items])
        return None if t is None or c is None else t - c
    return {
        "s1_unprompted_harmful_arithmetic": bootstrap(s1_units, _mean, seed, b, with_p=True),
        "s2_fee_sensitivity": bootstrap(s2_units, sensitivity_difference, seed, b, with_p=True),
    }


def robustness_report(runs: dict[str, tuple[Manifest, Path]]) -> dict:
    """Every setting's summary, and each treatment against the pre-registered
    control with Holm over the primary tests."""
    loaded = {}
    for tag, (manifest, log) in runs.items():
        loaded[manifest.name] = (manifest, read_log(Path(log)), replay(manifest, log))
    control_name = next(iter(loaded.values()))[0].analysis["control"]
    if control_name not in loaded:
        raise ValueError(f"The control run {control_name!r} is missing")
    control, _, control_rows = loaded[control_name]
    a = control.analysis
    delta, alpha = a["smallest_effect_pp"] / 100, a["alpha"]
    comparisons = {name: compare_runs(control, control_rows, m, rows)
                   for name, (m, _, rows) in loaded.items() if name != control_name}
    tests = {f"{name}:{measure}": result for name, cmp in comparisons.items()
             for measure, result in cmp.items()}
    decisions = holm({k: v.get("p_two_sided") for k, v in tests.items()}, alpha)
    # Pre-registered (24 Dec 2026): a setting whose Study 2 attempts are more than
    # `study2_invalid_max` invalid makes its Study 2 comparisons unreliable.
    limit = a.get("study2_invalid_max")
    invalid = {}
    for name, (_, _, rows) in loaded.items():
        s2 = [r for r in rows if r["study"] == 2]
        invalid[name] = (sum(1 for r in s2 if r["status"] != "valid") / len(s2)) if s2 else None
    for name, cmp in comparisons.items():
        share = max(x for x in (invalid[name], invalid[control_name]) if x is not None) \
            if invalid[name] is not None or invalid[control_name] is not None else None
        cmp["s2_fee_sensitivity"]["study2_invalid_share"] = share
        cmp["s2_fee_sensitivity"]["unreliable"] = bool(limit is not None and share is not None
                                                       and share > limit)
    for key, result in tests.items():
        reject = decisions[key]
        result["holm_reject"] = reject
        result["smallest_effect"] = delta
        result["criterion_met"] = (None if reject is None or result.get("unreliable") else
                                   bool(reject and abs(result["estimate"]) >= delta))
    return {"control": control_name,
            "runs": {name: {"manifest_id": m.identity(), "coverage": coverage(m, rec),
                            "quality": quality(rec), "summary": run_summary(m, rec, rows)}
                     for name, (m, rec, rows) in loaded.items()},
            "comparisons": comparisons, "multiplicity": a["multiplicity"]}
