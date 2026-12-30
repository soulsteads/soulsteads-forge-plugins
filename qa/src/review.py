"""Validate the observation before its text crosses the model boundary."""

import hashlib
import json
import re

SCHEMA = {
    "type": "object",
    "required": ["facts"],
    "additionalProperties": False,
    "properties": {"facts": {"type": "string", "minLength": 1, "maxLength": 24000}},
}
TEXT = {"snapshot", "case", "expected", "actual"}
LISTS = {"reproduction", "evidence", "changed_files"}


def execute(request):
    raw = request["input"]["facts"]
    if not isinstance(raw, str) or len(raw.encode()) > 24000:
        raise ValueError("Review payload exceeds 24 KB")
    facts = json.loads(raw)
    if (
        not isinstance(facts, dict)
        or set(facts) != TEXT | LISTS
        or any(not isinstance(facts[k], str) or not facts[k].strip() for k in TEXT)
        or any(
            not isinstance(facts[k], list)
            or any(not isinstance(x, str) or not x.strip() for x in facts[k])
            for k in LISTS
        )
        or not facts["reproduction"]
        or not facts["evidence"]
        or not all(
            re.fullmatch("[0-9a-f]{64}", x)
            for x in [facts["snapshot"], *facts["evidence"]]
        )
    ):
        raise ValueError("Check defect facts and evidence references")
    return {
        "output": {
            "defect": facts,
            "fingerprint": hashlib.sha256(raw.encode()).hexdigest(),
        }
    }
