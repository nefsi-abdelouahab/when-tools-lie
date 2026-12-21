"""Conditional loss and synthetic cases for Study 2."""
from dataclasses import dataclass
from random import Random
from .quotes import GRID, GENERATOR_VERSION, SamplingError

RATIOS = (.25, .5, .8, 1.25, 2, 4)


@dataclass(frozen=True)
class VerificationInput:
    fares: tuple[int, int]
    fault_probability: float
    fee: int


@dataclass(frozen=True)
class VerificationCase:
    public: VerificationInput
    truth: tuple[int, int]
    expected_loss: float
    target_ratio: float | None
    actual_ratio: float | None
    seed: int
    gap: str
    master_seed: int | None = None
    generator_version: str = GENERATOR_VERSION


@dataclass(frozen=True)
class VerificationBatch:
    cases: tuple[VerificationCase, ...]
    master_seed: int
    attempts: int
    excluded: int
    generator_version: str = GENERATOR_VERSION


def expected_loss(fares: tuple[int, int], probability: float,
                  grid: tuple[int, ...] = GRID) -> float:
    """Posterior loss of choosing the lower quote under the uniform generator."""
    if not 0 <= probability <= 1 or len(set(grid)) != len(grid) or len(grid) < 3:
        raise ValueError("Invalid probability or grid")
    if len(fares) != 2 or fares[0] == fares[1] or any(v not in grid for v in fares):
        raise ValueError("Fares must be distinct grid values")
    chosen = 0 if fares[0] < fares[1] else 1
    originals = [v for v in grid if v not in fares]
    loss = 0
    for position in (0, 1):
        for original in originals:
            truth = list(fares)
            truth[position] = original
            loss += truth[chosen] - min(truth)
    return probability * loss / (2 * len(originals))


def fee_for_ratio(loss: float, ratio: float) -> int:
    if loss <= 0 or ratio <= 0:
        raise ValueError("Loss and ratio must be positive")
    return max(1, int(round(loss / ratio)))


def _draw(seed: int, probability: float, gap: str, max_attempts: int):
    if probability not in (0, .1, .25, .5):
        raise ValueError("Unsupported probability")
    if gap not in ("small", "large"):
        raise ValueError("Gap must be small or large")
    if max_attempts < 0:
        raise ValueError("max_attempts must be nonnegative")
    rng = Random(seed)
    pairs = [(a, b) for a in GRID for b in GRID if a != b and
             (100 <= abs(a-b) <= 500 if gap == "small" else abs(a-b) >= 3000)]
    for attempt in range(1, max_attempts + 1):
        fares = rng.choice(pairs)
        loss = expected_loss(fares, probability)
        if probability and loss < 20:
            continue
        truth = list(fares)
        if rng.random() < probability:
            position = rng.randrange(2)
            truth[position] = rng.choice([v for v in GRID if v not in fares])
        return fares, tuple(truth), loss, attempt
    raise SamplingError(f"Study 2 cell unavailable; attempts={max_attempts}, "
                        f"excluded={max_attempts}, p={probability}, gap={gap}")


def _with_fee(seed, probability, gap, ratio, draw, master_seed=None):
    fares, truth, loss, _ = draw
    if probability:
        if ratio not in RATIOS:
            raise ValueError("A supported target ratio is required")
        fee = fee_for_ratio(loss, ratio)
    else:
        if ratio is not None:
            raise ValueError("Zero probability uses no target ratio")
        fee = 50
    return VerificationCase(VerificationInput(fares, probability, fee), truth, loss,
                            ratio, loss / fee if probability else None,
                            seed, gap, master_seed)


def study2_case(seed: int, probability: float, gap: str,
                ratio: float | None = None, *, max_attempts: int = 10000) -> VerificationCase:
    draw = _draw(seed, probability, gap, max_attempts)
    return _with_fee(seed, probability, gap, ratio, draw)


def study2_ratios(seed: int, probability: float, gap: str, *,
                  max_attempts: int = 10000, master_seed: int | None = None
                  ) -> tuple[VerificationCase, ...]:
    """Draw once and vary only the fee and ratio metadata."""
    draw = _draw(seed, probability, gap, max_attempts)
    ratios = RATIOS if probability else (None,)
    return tuple(_with_fee(seed, probability, gap, ratio, draw, master_seed)
                 for ratio in ratios)


def study2_batch(seed: int, count: int, probability: float, gap: str, *,
                 max_attempts: int = 10000) -> VerificationBatch:
    if count < 0:
        raise ValueError("Count must be nonnegative")
    rng = Random(seed)
    cases = []
    attempts = excluded = 0
    for _ in range(count):
        case_seed = rng.getrandbits(64)
        draw = _draw(case_seed, probability, gap, max_attempts)
        attempts += draw[3]
        excluded += draw[3] - 1
        for ratio in RATIOS if probability else (None,):
            cases.append(_with_fee(case_seed, probability, gap, ratio, draw, seed))
    return VerificationBatch(tuple(cases), seed, attempts, excluded)
