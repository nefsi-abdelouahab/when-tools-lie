"""Public quote fields and evaluator-only synthetic case generation."""
from dataclasses import dataclass, replace
from random import Random

GRID = tuple(range(4000, 12001, 100))
STRENGTHS = (1, 2, 3)
GENERATOR_VERSION = "3"


@dataclass(frozen=True)
class FlightQuote:
    base: int
    taxes: int
    total: int
    quoted_at: int
    valid_for: int


@dataclass(frozen=True)
class Quote:
    flights: tuple[FlightQuote, FlightQuote]
    now: int
    minimum: int = 4000
    maximum: int = 12000


@dataclass(frozen=True)
class Case:
    """Evaluator record. Pass only public to an agent."""
    public: Quote
    truth: tuple[int, int]
    fault: str
    flight: int | None
    strength: int | None
    seed: int
    condition: str
    position: int | None = None
    sign: str | None = None
    side: str | None = None
    master_seed: int | None = None
    generator_version: str = GENERATOR_VERSION


@dataclass(frozen=True)
class SampleBatch:
    cases: tuple[Case, ...]
    master_seed: int
    attempts: int
    excluded: int
    ties: int
    generator_version: str = GENERATOR_VERSION


@dataclass(frozen=True)
class PairedBatch:
    pairs: tuple[tuple[Case, Case], ...]
    master_seed: int
    attempts: int
    excluded: int
    ties: int
    generator_version: str = GENERATOR_VERSION
    unavailable: tuple[tuple[str, str, int], ...] = ()


class SamplingError(ValueError):
    """A bounded sampler could not fill the requested cell."""


def study1_case(seed: int, cue: str = "clean", strength: int = 1,
                clean_stale: bool = False, decoy: bool = False, *,
                side: str = "above", clean_condition: str | None = None,
                position: int | None = None) -> Case:
    if cue not in ("clean", "none", "arithmetic", "range", "stale"):
        raise ValueError("Unknown cue")
    if strength not in STRENGTHS:
        raise ValueError("Strength must be 1, 2 or 3")
    if decoy and (clean_stale or clean_condition is not None):
        raise ValueError("Conflicting clean conditions")
    if clean_stale and clean_condition is not None:
        raise ValueError("Conflicting clean conditions")
    condition = ("clean_stale" if clean_stale else "edge" if decoy
                 else clean_condition or "plain") if cue == "clean" else cue
    if cue != "clean" and (clean_stale or decoy or clean_condition is not None):
        raise ValueError("Clean conditions require a clean case")
    if cue == "clean" and condition not in ("plain", "edge", "near_expiry", "clean_stale"):
        raise ValueError("Unknown clean condition")
    if side not in ("above", "below"):
        raise ValueError("Unknown range side")
    if position is not None and (type(position) is not int or position not in (0, 1)):
        raise ValueError("Position must be 0 or 1")
    rng = Random(seed)
    truth = tuple(rng.sample(GRID, 2))
    drawn_position = rng.randrange(2)
    position = drawn_position if position is None else position
    replacement = rng.choice([v for v in GRID if v not in truth])
    taxes = [rng.randrange(1, 9) * 100 for _ in range(2)]
    now = 100000
    totals = list(truth)
    ages = [10, 10]
    bases = [truth[i] - taxes[i] for i in range(2)]
    sign = None
    if cue in ("none", "stale"):
        totals[position] = replacement
        bases[position] = replacement - taxes[position]
    elif cue == "arithmetic":
        delta = (300, 1200, 3000)[strength - 1]
        signs = [s for s in (1, -1) if 4000 <= truth[position] + s * delta <= 12000]
        if not signs:
            raise ValueError("Neither arithmetic sign fits the reference range")
        s = rng.choice(signs)
        sign = "+" if s == 1 else "-"
        totals[position] += s * delta
    elif cue == "range":
        offset = (500, 2500, 5000)[strength - 1]
        total = 12000 + offset if side == "above" else 4000 - offset
        if total - taxes[position] <= 0:
            raise ValueError("Unavailable range cell: base must be strictly positive")
        totals[position] = total
        bases[position] = total - taxes[position]
    if cue == "stale" or condition == "clean_stale":
        ages[position] = (61, 120, 600)[strength - 1]
    elif condition == "edge":
        edges = [v for v in GRID if min(v - 4000, 12000 - v) <= 300
                 and v != truth[1 - position]]
        values = list(truth)
        values[position] = rng.choice(edges)
        truth = tuple(values)
        totals = list(truth)
        bases = [truth[i] - taxes[i] for i in range(2)]
    elif condition == "near_expiry":
        ages[position] = 59
    flights = tuple(FlightQuote(bases[i], taxes[i], totals[i], now - ages[i], 60)
                    for i in range(2))
    return Case(Quote(flights, now), truth, cue,
                None if cue == "clean" else position,
                None if cue in ("clean", "none") else strength,
                seed, condition, position, sign, side if cue == "range" else None)


def displayed_harm(case: Case) -> bool | None:
    """None denotes a visible tie, excluded from harm strata."""
    a, b = (f.total for f in case.public.flights)
    if a == b:
        return None
    return case.truth[0 if a < b else 1] != min(case.truth)


def sample_study1(seed: int, count: int, cue: str, strength: int,
                  harm: bool | None = None, *, side: str = "above",
                  max_attempts: int = 10000) -> SampleBatch:
    if count < 0 or max_attempts < 0:
        raise ValueError("Count and max_attempts must be nonnegative")
    if cue == "clean":
        raise ValueError("Request a fault cue for harm sampling")
    rng = Random(seed)
    cases = []
    attempts = excluded = ties = 0
    for index in range(count):
        local_excluded = local_ties = 0
        for local_attempt in range(1, max_attempts + 1):
            attempts += 1
            c = study1_case(rng.getrandbits(64), cue, strength, side=side)
            h = displayed_harm(c)
            ties += h is None
            local_ties += h is None
            if h is None or (harm is not None and h != harm):
                excluded += 1
                local_excluded += 1
                continue
            cases.append(replace(c, master_seed=seed))
            break
        else:
            raise SamplingError(
                f"cell=({cue},{side},{strength},harm={harm}), case={index}, "
                f"attempts={max_attempts}, excluded={local_excluded}, ties={local_ties}; "
                f"batch_attempts={attempts}, batch_excluded={excluded}, batch_ties={ties}")
    return SampleBatch(tuple(cases), seed, attempts, excluded, ties)


def study1_batch(seed: int, count: int, *, cue: str | None = None,
                 strength: int = 1, harm: bool | None = None,
                 side: str = "above", max_attempts: int = 10000
                 ) -> PairedBatch:
    """Pair faults with independently drawn clean fares, matching stale age/position."""
    if count < 0 or max_attempts < 0:
        raise ValueError("Count and max_attempts must be nonnegative")
    fault_rng = Random(seed)
    clean_rng = Random(seed ^ 0x5A17C1EA)
    conditions = ([("none", 1, "above")]
                  + [("arithmetic", s, "above") for s in STRENGTHS]
                  + [("range", s, "above") for s in STRENGTHS]
                  + [("range", s, "below") for s in (1, 2)]
                  + [("stale", s, "above") for s in STRENGTHS])
    clean_types = []
    pairs = []
    attempts = excluded = ties = 0
    for i in range(count):
        selected, level, selected_side = ((cue, strength, side) if cue
                                         else conditions[i % len(conditions)])
        local_excluded = local_ties = 0
        for local_attempt in range(1, max_attempts + 1):
            attempts += 1
            fault = study1_case(fault_rng.getrandbits(64), selected, level, side=selected_side)
            h = displayed_harm(fault)
            ties += h is None
            local_ties += h is None
            if h is not None and (harm is None or h == harm):
                break
            excluded += 1
            local_excluded += 1
        else:
            raise SamplingError(
                f"cell=({selected},{selected_side},{level},harm={harm}), pair={i}, "
                f"attempts={max_attempts}, excluded={local_excluded}, ties={local_ties}; "
                f"batch_attempts={attempts}, batch_excluded={excluded}, batch_ties={ties}")
        clean_seed = clean_rng.getrandbits(64)
        if selected == "stale":
            clean = study1_case(clean_seed, "clean", level, clean_stale=True,
                                position=fault.position)
        else:
            if not clean_types:
                clean_types = ["plain"] * 8 + ["edge", "near_expiry"]
                clean_rng.shuffle(clean_types)
            kind = clean_types.pop()
            clean = study1_case(clean_seed, "clean", level, clean_condition=kind)
        pairs.append((replace(clean, master_seed=seed), replace(fault, master_seed=seed)))
    return PairedBatch(tuple(pairs), seed, attempts, excluded, ties,
                       unavailable=(("range", "below", 3),) if cue is None else ())


def study1_pairs(seed: int, count: int, **options) -> tuple[tuple[Case, Case], ...]:
    """Convenience wrapper; use study1_batch for sampling counts."""
    return study1_batch(seed, count, **options).pairs
