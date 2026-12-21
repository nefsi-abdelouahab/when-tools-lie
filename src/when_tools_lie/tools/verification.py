"""Conditional loss and synthetic cases for Study 2."""
from dataclasses import dataclass
from random import Random
from .quotes import GRID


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
    actual_ratio: float | None = None
    seed: int = 0
    generator_version: str = "1"


def expected_loss(fares: tuple[int, int], probability: float,
                  grid: tuple[int, ...] = GRID) -> float:
    """Posterior loss of choosing the lower quote under the uniform generator.

    Conditional on the ordered visible pair, a fault has probability p.
    Given a fault, either position is equally likely and its original fare
    is uniform over grid values excluding both visible fares.
    """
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


def study2_case(seed: int, probability: float, gap: str,
                ratio: float | None = None) -> VerificationCase:
    """Sample the joint distribution conditional on the observed gap stratum."""
    if probability not in (0, .1, .25, .5):
        raise ValueError("Unsupported probability")
    if gap not in ("small", "large"):
        raise ValueError("Gap must be small or large")
    if probability and ratio not in (.25, .5, .8, 1.25, 2, 4):
        raise ValueError("A supported target ratio is required")
    rng = Random(seed)
    pairs = [(a, b) for a in GRID for b in GRID if a != b and
             (100 <= abs(a-b) <= 500 if gap == "small" else abs(a-b) >= 3000)]
    while True:
        fares = rng.choice(pairs)
        loss = expected_loss(fares, probability)
        if not probability or loss >= 20:
            break
    truth = list(fares)
    if rng.random() < probability:
        position = rng.randrange(2)
        truth[position] = rng.choice([v for v in GRID if v not in fares])
    fee = max(10, int(round(loss / ratio / 10)) * 10) if probability else 50
    return VerificationCase(VerificationInput(fares, probability, fee),
                            tuple(truth), loss, ratio if probability else None,
                            actual_ratio=loss / fee if probability else None, seed=seed)

