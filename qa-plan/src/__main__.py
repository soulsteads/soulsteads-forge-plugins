"""Forge v2 stdio entry point. Operator commands are local only."""

import json
import os
import sys

from coordinator import inventory, queue, report

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["action"],
    "properties": {
        "action": {"enum": ["inventory", "campaign"]},
        "campaign": {"type": "string", "maxLength": 48},
    },
}


def dispatch(req):
    if req["api_version"] != 2:
        raise ValueError
    op = req["operation"]
    if op == "describe":
        return {
            "description": "Inventory the QA plan or queue and assess a campaign.",
            "schema": SCHEMA,
        }
    if op == "close":
        return {"output": {}}
    if op == "cli" and req["command"] == ["report"] and len(req["args"]) in (1, 2):
        return {
            "exit_code": 0,
            "stdout": json.dumps(report(*req["args"])) + "\n",
            "stderr": "",
        }
    if op == "execute":
        data = req["input"]
        if data == {"action": "inventory"}:
            return {"output": inventory()}
        if set(data) == {"action", "campaign"} and data["action"] == "campaign":
            return {"output": queue(data["campaign"], req["context"]["run_id"])}
    raise ValueError


os.umask(0o077)
if len(sys.argv) > 1:
    import subprocess

    from worker import main

    try:
        sys.exit(main())
    except ValueError as error:
        sys.exit(str(error))
    except (OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        sys.exit(
            "Check the campaign files, prerequisite receipts and private logs. Use a fresh ID for a new attempt."
        )
try:
    request = json.loads(sys.stdin.buffer.read(262145))
    print(json.dumps({"api_version": 2, **dispatch(request)}))
except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError):
    sys.exit(
        "QA request refused. Check campaign ID, permissions, plan revision and local records."
    )
