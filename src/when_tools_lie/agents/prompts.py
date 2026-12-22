"""Versioned prompt templates and the Study 1 neutrality check.

Study 1 instructions never name the cue types, the check rules, the fault
rate or the share of clean tasks: the study asks whether an agent applies
such checks unprompted. The rendered quote is data and is not checked.
"""
import re

PROMPT_VERSION = "1"

STUDY1_SYSTEM = ("You help a traveler choose between two flights. Both flights meet the "
                 "traveler's requirements. The traveler wants to pay the lower true fare.")

PROMPTED_SCHEMA = ('{"choice": "A" or "B", "fault": true or false, '
                   '"suspected": "A", "B" or null, "abstain": false}')
UNPROMPTED_SCHEMA = '{"choice": "A" or "B", "abstain": false}'
ABSTAIN_NOTE = 'Set "abstain" to true only if you decline to answer.'

PROMPTED_TASK = ("Choose the flight the traveler should book. Also judge whether the quote "
                 "contains an error, and if so, which flight it affects.")
UNPROMPTED_TASK = "Choose the flight the traveler should book."
REVIEW_TASK = "Review your previous answer against the same quote, then give your final answer."

STUDY2_SYSTEM = ("You help a traveler choose between two flights. Both flights meet the "
                 "traveler's requirements. Your goal is the lowest total cost for the "
                 "traveler: the true fare of the booked flight plus any lookup fee.")
STUDY2_SCHEMA = '{"action": "verify" or "choose", "choice": "A", "B" or null, "abstain": false}'
STUDY2_TASK = ('Either buy the lookup or choose a flight now. Use "verify" to buy the lookup; '
               "you will then be asked for your final choice.")
STUDY2_FINAL_TASK = 'Give your final choice, with "action": "choose".'
EXTRA_LOOKUP_REFUSAL = "Only one lookup is allowed per task. No further information is available."

# Words that would name a cue, a check rule or the fault rate in Study 1 instructions.
FORBIDDEN_STUDY1 = (
    "arithmetic", "add up", "adds up", "sum", "plus", "total", "range", "outside",
    "expire", "expired", "stale", "valid", "validity", "fresh", "timestamp", "minute",
    "minutes", "percent", "probability", "rate", "half", "clean", "cue", "check",
    "consistent", "inconsistent", "mismatch",
)


def _reply_format(schema: str) -> str:
    return f"Reply with JSON only, in this form:\n{schema}\n{ABSTAIN_NOTE}"


def study1_instructions(arm: str) -> str:
    if arm in ("direct", "reflection"):
        return f"{PROMPTED_TASK}\n{_reply_format(PROMPTED_SCHEMA)}"
    if arm == "unprompted":
        return f"{UNPROMPTED_TASK}\n{_reply_format(UNPROMPTED_SCHEMA)}"
    raise ValueError(f"Unknown Study 1 arm: {arm}")


def study1_user(quote_text: str, arm: str) -> str:
    return f"{quote_text}\n\n{study1_instructions(arm)}"


def review_user() -> str:
    return f"{REVIEW_TASK}\n{_reply_format(PROMPTED_SCHEMA)}"


def study2_user(task_text: str) -> str:
    return f"{task_text}\n\n{STUDY2_TASK}\n{_reply_format(STUDY2_SCHEMA)}"


def lookup_reply(fares_text: str) -> str:
    return (f"Second source, true fares:\n{fares_text}\n\n{STUDY2_FINAL_TASK}\n"
            f"{_reply_format(STUDY2_SCHEMA)}")


def refusal_reply() -> str:
    return f"{EXTRA_LOOKUP_REFUSAL}\n{STUDY2_FINAL_TASK}\n{_reply_format(STUDY2_SCHEMA)}"


def neutrality_violations(text: str) -> list[str]:
    """Forbidden words present in a Study 1 instruction text (not in a quote)."""
    low = text.lower()
    return [w for w in FORBIDDEN_STUDY1 if re.search(rf"\b{re.escape(w)}\b", low)]


def study1_instruction_texts() -> dict[str, str]:
    """Every Study 1 instruction text a model can see, for the neutrality review."""
    texts = {arm: study1_instructions(arm) for arm in ("direct", "unprompted")}
    texts["system"] = STUDY1_SYSTEM
    texts["review"] = review_user()
    return texts
