"""Evaluator-only case plan, shuffled attempt order and the coverage preview.

Cases are generated once from the manifest's master seeds. Case keys,
cells and seeds stay here and in logs; they never enter a prompt.
"""
from collections import Counter
from dataclasses import dataclass
from random import Random

from ..tools.quotes import Case, STRENGTHS, study1_batch, study1_case
from ..tools.verification import RATIOS, VerificationCase, study2_batch
from .contracts import Message, ModelRequest, estimate_request_tokens, estimate_tokens
from .manifest import Manifest
from . import prompts
from .render import render_quote, render_verification_input
from .schemas import study1_schema

STUDY1_ARMS = ("direct", "reflection", "unprompted")
STUDY2_ARM = "verify"
UNAVAILABLE = (("range", "below", 3),)


def study1_fault_cells() -> list[tuple[str, int, str, bool]]:
    """(cue, strength, side, harmful) for every feasible fault cell."""
    cells = [("none", 1, "above", h) for h in (True, False)]
    cells += [("arithmetic", s, "above", h) for s in STRENGTHS for h in (True, False)]
    cells += [("range", s, "above", h) for s in STRENGTHS for h in (True, False)]
    cells += [("range", s, "below", h) for s in (1, 2) for h in (True, False)]
    cells += [("stale", s, "above", h) for s in STRENGTHS for h in (True, False)]
    return cells


def study2_cells() -> list[tuple[float, str]]:
    return [(p, gap) for p in (0, .1, .25, .5) for gap in ("small", "large")]


@dataclass(frozen=True)
class PlannedCase:
    key: str
    study: int
    cell: str
    case: Case | VerificationCase


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    study: int
    arm: str
    case_key: str


@dataclass(frozen=True)
class Plan:
    cases: dict[str, PlannedCase]
    order: tuple[Attempt, ...]


def _cell_name(cue, strength, side, harmful) -> str:
    return f"{cue}-{side}-s{strength}-{'harmful' if harmful else 'harmless'}"


def study1_arms(manifest: Manifest) -> tuple[str, ...]:
    """The Study 1 arms in the manifest's scope (version 3), else all three."""
    arms = manifest.scope.get("study1_arms")
    return tuple(a for a in STUDY1_ARMS if a in arms) if arms else STUDY1_ARMS


def build_cases(manifest: Manifest) -> dict[str, PlannedCase]:
    """Every case of the plan. A version 3 scope keeps only some cells; a seed
    is still drawn for every cell, so an in-scope cell's cases do not move."""
    scope = manifest.scope
    n1 = scope.get("study1_per_cell", manifest.per_cell)
    n2 = scope.get("study2_per_cell", manifest.per_cell)
    cues = scope.get("study1_cues")
    cases: dict[str, PlannedCase] = {}
    rng = Random(manifest.seeds.study1)
    for cue, strength, side, harmful in study1_fault_cells():
        cell = _cell_name(cue, strength, side, harmful)
        cell_seed = rng.getrandbits(64)
        if cues is not None and cue not in cues:
            continue
        batch = study1_batch(cell_seed, n1, cue=cue, strength=strength,
                             harm=harmful, side=side)
        for i, (clean, fault) in enumerate(batch.pairs):
            for role, case in (("fault", fault), ("clean", clean)):
                key = f"s1/{cell}/{i}/{role}"
                cases[key] = PlannedCase(key, 1, cell if role == "fault" else
                                         f"control-{case.condition}", case)
    for condition in ("edge", "near_expiry") if scope.get("decoys", True) else ():
        for i in range(n1):
            case = study1_case(rng.getrandbits(64), "clean", clean_condition=condition)
            key = f"s1/decoy-{condition}/{i}/clean"
            cases[key] = PlannedCase(key, 1, f"decoy-{condition}", case)
    rng2 = Random(manifest.seeds.study2)
    for p, gap in study2_cells():
        batch = study2_batch(rng2.getrandbits(64), n2, p, gap)
        per_draw = len(RATIOS) if p else 1
        for j, case in enumerate(batch.cases):
            ratio = case.target_ratio if case.target_ratio is not None else "none"
            cell = f"p{p:g}-{gap}-r{ratio}"
            key = f"s2/{cell}/{j // per_draw}"
            cases[key] = PlannedCase(key, 2, cell, case)
    return cases


def build_plan(manifest: Manifest) -> Plan:
    cases = build_cases(manifest)
    attempts = []
    for key, planned in sorted(cases.items()):
        arms = study1_arms(manifest) if planned.study == 1 else (STUDY2_ARM,)
        attempts += [Attempt(f"{key}|{arm}", planned.study, arm, key) for arm in arms]
    Random(manifest.seeds.order).shuffle(attempts)
    return Plan(cases, tuple(attempts))


def first_request(planned: PlannedCase, arm: str, max_output_tokens: int) -> ModelRequest:
    """The opening request of an attempt, built from public fields only."""
    if planned.study == 1:
        msgs = (Message("system", prompts.STUDY1_SYSTEM),
                Message("user", prompts.study1_user(render_quote(planned.case.public), arm)))
        return ModelRequest(msgs, max_output_tokens, schema=study1_schema(arm))
    else:
        msgs = (Message("system", prompts.STUDY2_SYSTEM),
                Message("user", prompts.study2_user(
                    render_verification_input(planned.case.public))))
        return ModelRequest(msgs, max_output_tokens, schema="study2")


def preview(manifest: Manifest) -> dict:
    """Counts, planned calls and a conservative token envelope, without any call."""
    plan = build_plan(manifest)
    out_cap = manifest.settings.max_output_tokens
    calls_min = calls_max = tokens_max = 0
    arms = Counter()
    for attempt in plan.order:
        arms[attempt.arm] += 1
        req = first_request(plan.cases[attempt.case_key], attempt.arm, out_cap)
        first = estimate_request_tokens(req)
        if attempt.arm == "reflection":
            second = first + out_cap + estimate_tokens(prompts.review_user()) + out_cap
            calls_min, calls_max, tokens_max = calls_min + 2, calls_max + 2, tokens_max + first + second
        elif attempt.arm == STUDY2_ARM:
            follow = estimate_tokens(prompts.lookup_reply("x" * 60)) + out_cap
            second = first + out_cap + follow
            third = second + out_cap + estimate_tokens(prompts.refusal_reply()) + out_cap
            calls_min, calls_max = calls_min + 1, calls_max + 3
            tokens_max += first + second + third
        else:
            calls_min, calls_max, tokens_max = calls_min + 1, calls_max + 1, tokens_max + first
    study1_cells = Counter(p.cell for p in plan.cases.values() if p.study == 1)
    return {
        "manifest": manifest.name,
        "per_cell": manifest.per_cell,
        "study1_fault_cells": len(study1_fault_cells()),
        "study1_cases": sum(1 for p in plan.cases.values() if p.study == 1),
        "study1_cells": dict(sorted(study1_cells.items())),
        "study2_cells": sum(len(RATIOS) if p else 1 for p, _ in study2_cells()),
        "study2_tasks": sum(1 for p in plan.cases.values() if p.study == 2),
        "attempts_by_arm": dict(sorted(arms.items())),
        "calls_min": calls_min,
        "calls_max": calls_max,
        "tokens_max_estimate": tokens_max,
        "limits": {"max_calls": manifest.limits.max_calls,
                   "max_tokens": manifest.limits.max_tokens},
        "fits_limits": (calls_max <= manifest.limits.max_calls
                        and tokens_max <= manifest.limits.max_tokens),
        "unavailable_cells": [list(c) for c in UNAVAILABLE],
    }
