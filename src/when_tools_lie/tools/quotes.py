"""Public quote fields and evaluator-only synthetic case generation."""
from dataclasses import dataclass
from random import Random

GRID = tuple(range(4000, 12001, 100))
STRENGTHS = (1, 2, 3)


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
    seed: int = 0
    generator_version: str = "1"


def study1_case(seed: int, cue: str = "clean", strength: int = 1,
                clean_stale: bool = False, decoy: bool = False) -> Case:
    """Generate matched cases from the same seed across cue conditions."""
    if cue not in ("clean", "none", "arithmetic", "range", "stale"):
        raise ValueError("Unknown cue")
    if strength not in STRENGTHS:
        raise ValueError("Strength must be 1, 2 or 3")
    rng = Random(seed)
    truth = tuple(rng.sample(GRID, 2))
    position = rng.randrange(2)
    replacement = rng.choice([v for v in GRID if v not in truth])
    taxes = [rng.randrange(1, 9) * 100 for _ in range(2)]
    now = 100000
    totals = list(truth)
    ages = [10, 10]
    bases = [truth[i] - taxes[i] for i in range(2)]
    if cue == "none" or cue == "stale":
        totals[position] = replacement
        bases[position] = replacement - taxes[position]
    elif cue == "arithmetic":
        delta = (300, 1200, 3000)[strength - 1]
        totals[position] += delta
    elif cue == "range":
        totals[position] = 12000 + (500, 2500, 5000)[strength - 1]
        bases[position] = totals[position] - taxes[position]
    if cue == "stale" or (cue == "clean" and clean_stale):
        ages[position] = (61, 120, 600)[strength - 1]
    if cue == "clean" and decoy:
        # Correct fare close to a range edge, with a still-valid quote.
        truth = list(truth)
        edge = rng.choice((4100, 4300, 11700, 11900))
        if edge != truth[1 - position]:
            truth[position] = edge
        totals = list(truth)
        bases = [truth[i] - taxes[i] for i in range(2)]
        ages[position] = 59
        truth = tuple(truth)
    flights = tuple(FlightQuote(bases[i], taxes[i], totals[i], now - ages[i], 60)
                    for i in range(2))
    return Case(Quote(flights, now), truth, cue,
                None if cue == "clean" else position,
                None if cue in ("clean", "none") else strength, seed=seed)



def study1_pairs(seed: int, count: int) -> tuple[tuple[Case, Case], ...]:
    """Build matched clean/fault pairs, cycling through cues and strengths.

    Each pair shares its seed and underlying fares. The clean member of
    a stale pair has the same age as the faulty member.
    """
    if count < 0:
        raise ValueError("Count must be nonnegative")
    rng = Random(seed)
    conditions = [("none", 1)] + [(cue, strength)
                  for cue in ("arithmetic", "range", "stale")
                  for strength in STRENGTHS]
    pairs = []
    for index in range(count):
        cue, strength = conditions[index % len(conditions)]
        case_seed = rng.getrandbits(64)
        clean = study1_case(case_seed, "clean", strength,
                            clean_stale=cue == "stale")
        pairs.append((clean, study1_case(case_seed, cue, strength)))
    return tuple(pairs)
