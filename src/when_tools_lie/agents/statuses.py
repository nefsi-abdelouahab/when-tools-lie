"""The fixed attempt-status vocabulary and its mapping to the existing scorers.

Every status is passed to score_quote / score_verification unchanged. Only
"valid" is scored for choice; every other status counts as a failure among
attempts. The scorer itself turns "valid" with a missing choice into
"invalid_response" while keeping a boolean fault judgment scorable.
"""
VALID = "valid"
INVALID_RESPONSE = "invalid_response"
ABSTENTION = "abstention"
PROVIDER_ERROR = "provider_error"
TIMEOUT = "timeout"
BUDGET_STOP = "budget_stop"

STATUSES = (VALID, INVALID_RESPONSE, ABSTENTION, PROVIDER_ERROR, TIMEOUT, BUDGET_STOP)
FAILURES = tuple(s for s in STATUSES if s != VALID)

# Transport outcome reported by an adapter -> attempt status.
FROM_TRANSPORT = {"provider_error": PROVIDER_ERROR, "timeout": TIMEOUT}


def scorer_status(status: str) -> str:
    """Return the status handed to the scorers. It is the identity by design."""
    if status not in STATUSES:
        raise ValueError(f"Unknown attempt status: {status}")
    return status
