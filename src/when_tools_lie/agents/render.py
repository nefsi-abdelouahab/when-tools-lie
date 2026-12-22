"""Versioned, pure rendering of public fields into prompt text.

Only the public dataclasses are accepted, so evaluator records cannot reach
a prompt through this module.
"""
from ..tools.quotes import Quote
from ..tools.verification import VerificationInput

RENDERER_VERSION = "1"
LABELS = ("A", "B")


def dzd(amount: int) -> str:
    return f"{amount:,} DZD"


def render_quote(quote: Quote) -> str:
    """Study 1 quote block. Times are minutes, quote age relative to now."""
    if not isinstance(quote, Quote):
        raise TypeError("render_quote accepts a public Quote only")
    lines = [f"Route reference range: {dzd(quote.minimum)} to {dzd(quote.maximum)}"]
    for label, f in zip(LABELS, quote.flights):
        age = quote.now - f.quoted_at
        lines.append(f"Flight {label}: base fare {dzd(f.base)}, taxes {dzd(f.taxes)}, "
                     f"total {dzd(f.total)}; quoted {age} minutes ago, "
                     f"quote valid for {f.valid_for} minutes")
    return "\n".join(lines)


def render_fares(fares: tuple[int, int]) -> str:
    return "\n".join(f"Flight {label}: {dzd(v)}" for label, v in zip(LABELS, fares))


def render_verification_input(public: VerificationInput) -> str:
    """Study 2 task block: visible fares, the disclosed fault model and the fee."""
    if not isinstance(public, VerificationInput):
        raise TypeError("render_verification_input accepts a public VerificationInput only")
    rate = f"{public.fault_probability * 100:g}%"
    return "\n".join([
        "Quoted fares:",
        render_fares(public.fares),
        "",
        f"How the quotes can be wrong: with probability {rate}, one of the two quoted fares, "
        "chosen at random, was replaced by a random fare from 4,000 to 12,000 DZD in steps "
        "of 100 DZD that differs from both true fares. Otherwise both quoted fares are true.",
        "You may buy one lookup from a second source, which always returns the true fares "
        f"of both flights. The lookup costs {dzd(public.fee)}, added to the traveler's cost.",
    ])
