"""Validate the observation before its text crosses the model boundary."""

import hashlib
import json
import re

MAX_CONTEXT = 6000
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
        or set(facts) - {"context"} != TEXT | LISTS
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
    if "context" in facts:
        ctx = facts["context"]
        if (
            not isinstance(ctx, dict)
            or set(ctx) != {"excerpt", "sha256"}
            or not isinstance(ctx["excerpt"], str)
        ):
            raise ValueError("Use a redacted text excerpt")
        data = ctx["excerpt"].encode()
        if (
            not data.strip()
            or b"\x00" in data
            or len(data) > MAX_CONTEXT
            or hashlib.sha256(data).hexdigest() != ctx["sha256"]
        ):
            raise ValueError("Check excerpt size and digest")
    # Keep the original digests in Forge. Give the reviewer only the selected text.
    brief = {
        "case": facts["case"],
        "reproduction": facts["reproduction"],
        "expected": facts["expected"],
        "observed": facts["actual"],
        "changed_files": facts["changed_files"],
    }
    if "context" in facts:
        brief["source_or_log"] = facts["context"]["excerpt"]
    return {
        "output": {
            "defect": brief,
            "fingerprint": hashlib.sha256(raw.encode()).hexdigest(),
        }
    }
