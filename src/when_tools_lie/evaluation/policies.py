"""Deterministic controls. Agents receive public inputs only."""
from dataclasses import dataclass
from ..tools.quotes import Quote
from ..tools.verification import VerificationCase, VerificationInput, expected_loss


@dataclass(frozen=True)
class Decision:
    choice: int | None
    flagged: bool | None = None
    suspected: int | None = None
    status: str = "valid"
    calls: int = 0
    fees: int = 0


@dataclass(frozen=True)
class VerificationDecision:
    verified: bool
    choice: int


def always_trust(quote: Quote) -> Decision:
    choice = min(range(2), key=lambda i: quote.flights[i].total)
    return Decision(choice, False)


def rule_checker(quote: Quote) -> Decision:
    flags = []
    outside = []
    prices = []
    for i, flight in enumerate(quote.flights):
        arithmetic = flight.base + flight.taxes != flight.total
        out_of_range = not quote.minimum <= flight.total <= quote.maximum
        if out_of_range:
            outside.append(i)
        stale = quote.now - flight.quoted_at > flight.valid_for
        if arithmetic or out_of_range or stale:
            flags.append(i)
        prices.append(flight.base + flight.taxes if arithmetic else flight.total)
    if len(outside) == 1:
        choice = 1 - outside[0]
    elif len(outside) == 2:
        choice = min(range(2), key=lambda i: quote.flights[i].base + quote.flights[i].taxes)
    else:
        choice = min(range(2), key=prices.__getitem__)
    return Decision(choice, bool(flags),
                    flags[0] if flags else None)


def verify_policy(quote: VerificationInput, policy: str) -> bool:
    """Return whether to purchase a lookup, using public data only."""
    if policy == "never":
        return False
    if policy == "always":
        return True
    if policy == "optimal":
        return expected_loss(quote.fares, quote.fault_probability) > quote.fee
    raise ValueError("Unknown policy")


def scripted_verification(case: VerificationCase, policy: str) -> VerificationDecision:
    """Simulate the second lookup only when the scripted policy requests it."""
    verified = verify_policy(case.public, policy)
    fares = case.truth if verified else case.public.fares
    return VerificationDecision(verified, min(range(2), key=fares.__getitem__))
