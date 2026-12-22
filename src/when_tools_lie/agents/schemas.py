"""Provider-neutral reply schemas, named on each request.

They mirror the JSON forms written in the prompts. Adapters that support
constrained output (Groq strict json_schema) pass them on; the parser
still checks every field, so a non-conforming reply stays invalid.
"""
_LABEL = {"anyOf": [{"type": "string", "enum": ["A", "B"]}, {"type": "null"}]}


def _object(properties: dict) -> dict:
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


SCHEMAS = {
    "study1_prompted": _object({"choice": _LABEL, "fault": {"type": "boolean"},
                                "suspected": _LABEL, "abstain": {"type": "boolean"}}),
    "study1_unprompted": _object({"choice": _LABEL, "abstain": {"type": "boolean"}}),
    "study2": _object({"action": {"type": "string", "enum": ["verify", "choose"]},
                       "choice": _LABEL, "abstain": {"type": "boolean"}}),
}


def study1_schema(arm: str) -> str:
    return "study1_unprompted" if arm == "unprompted" else "study1_prompted"
