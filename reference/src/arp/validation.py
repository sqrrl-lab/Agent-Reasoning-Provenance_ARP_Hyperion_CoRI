"""Structural and prose conformance checks shared by the producer and verifier."""

import json
from importlib.resources import files

from jsonschema import Draft202012Validator, FormatChecker

FOUR_TESTS = ("UT", "RA", "NI", "RV")
SCHEMA_NAME = "agent-reasoning-provenance-0.1.schema.json"
SCHEMA = json.loads(files("arp.data").joinpath(SCHEMA_NAME).read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker(formats=["date-time"]))


def evaluations_error(items: list[dict]) -> str | None:
    if len(items) != 4 or {e["test"] for e in items} != set(FOUR_TESTS):
        return "expected exactly one evaluation each for UT, RA, NI and RV"
    if any(not e["ground"].strip() for e in items):
        return "each evaluation requires a nonblank ground"
    return None


def record_error(record) -> str | None:
    violation = next(iter(VALIDATOR.iter_errors(record)), None)
    if violation is not None:
        # Do not echo arbitrary record content in diagnostics.
        return f"schema violation at {violation.json_path}: failed {violation.validator}"
    deliberation = record["deliberation"]
    for group in (deliberation, deliberation.get("subject_evaluation")):
        if group is not None:
            problem = evaluations_error(group["evaluations"])
            if problem:
                return problem
    return None
