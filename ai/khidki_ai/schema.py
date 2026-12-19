# -*- coding: utf-8 -*-
"""Schema loading, validation, and construction helpers for ParsedResponse v1.0."""
import json
import os
from functools import lru_cache
import jsonschema

_AI_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_AI_DIR)
_DEFAULT_SCHEMA_PATH = os.path.join(_REPO_ROOT, "shared_contracts", "parsed_response.schema.json")

CRITICAL_FIELDS = ("combustion_source", "indoor_use", "symptoms_reported")


@lru_cache(maxsize=1)
def load_schema(path: str | None = None) -> dict:
    p = path or _DEFAULT_SCHEMA_PATH
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def validate_parsed(obj: dict) -> None:
    """Validate a ParsedResponse dict against shared_contracts/parsed_response.schema.json."""
    if not isinstance(obj, dict):
        raise ValueError(f"ParsedResponse must be a dict, got {type(obj).__name__}")
    try:
        jsonschema.validate(instance=obj, schema=load_schema())
    except jsonschema.ValidationError as exc:
        loc = ".".join(str(x) for x in exc.absolute_path) or "<root>"
        raise ValueError(f"ParsedResponse invalid at {loc}: {exc.message}") from exc


def make_parsed(household_id: str, **fields) -> dict:
    """Build a schema-valid ParsedResponse dict with safe defaults."""
    obj = {
        "household_id": household_id,
        "combustion_source": fields.get("combustion_source", "unknown"),
        "indoor_use": fields.get("indoor_use", None),
        "ventilation_reported": fields.get("ventilation_reported", "unknown"),
        "occupants_at_risk": fields.get("occupants_at_risk", None),
        "symptoms_reported": fields.get("symptoms_reported", None),
        "confidence": float(fields.get("confidence", 0.0)),
        "uncertain_fields": list(fields.get("uncertain_fields", [])),
        "extraction_status": fields.get("extraction_status", "partial"),
        "flags": list(fields.get("flags", [])),
    }
    if "transcript" in fields and fields["transcript"] is not None:
        obj["transcript"] = fields["transcript"]
    return obj
