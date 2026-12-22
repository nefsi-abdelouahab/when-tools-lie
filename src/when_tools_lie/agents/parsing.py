"""Strict parsing of model replies. Missing fields stay missing; nothing is filled in."""
import json
from dataclasses import dataclass

from .render import LABELS
from .statuses import ABSTENTION, INVALID_RESPONSE, VALID


@dataclass(frozen=True)
class Study1Reply:
    status: str
    choice: int | None = None
    flagged: bool | None = None
    suspected: int | None = None


@dataclass(frozen=True)
class Study2Reply:
    status: str
    action: str | None = None
    choice: int | None = None


def _object(text: str | None) -> dict | None:
    if not text:
        return None
    body = text.strip()
    if body.startswith("```"):
        body = body.strip("`")
        body = body[body.find("\n") + 1:] if "\n" in body else body
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        value = json.loads(body[start:end + 1])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _label(value: object) -> int | None:
    return LABELS.index(value) if isinstance(value, str) and value in LABELS else None


def _abstains(obj: dict) -> bool:
    return obj.get("abstain") is True


def parse_study1(text: str | None, prompted: bool) -> Study1Reply:
    obj = _object(text)
    if obj is None:
        return Study1Reply(INVALID_RESPONSE)
    if _abstains(obj):
        return Study1Reply(ABSTENTION)
    flagged = obj.get("fault") if prompted and type(obj.get("fault")) is bool else None
    suspected = _label(obj.get("suspected")) if prompted else None
    return Study1Reply(VALID, _label(obj.get("choice")), flagged, suspected)


def parse_study2(text: str | None) -> Study2Reply:
    obj = _object(text)
    if obj is None:
        return Study2Reply(INVALID_RESPONSE)
    if _abstains(obj):
        return Study2Reply(ABSTENTION)
    action = obj.get("action")
    if action not in ("verify", "choose"):
        return Study2Reply(INVALID_RESPONSE)
    return Study2Reply(VALID, action, _label(obj.get("choice")))
