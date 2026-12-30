import json
import os
import sys

from identity import PLUGIN

os.umask(0o077)
if len(sys.argv) > 1:
    if PLUGIN != "qa-suite":
        sys.exit("Use the Forge workflow.")
    from operator_cli import main

    sys.exit(main())


def handle(req):
    if req["api_version"] != 2:
        raise ValueError
    if req["operation"] == "close":
        return {"output": {}}
    if PLUGIN == "qa-visual":
        from visual import SCHEMA, compare

        execute = compare
    elif PLUGIN == "qa-review":
        from review import SCHEMA, execute
    elif PLUGIN == "qa-advisor":
        from advisor import SCHEMA, execute
    else:
        from suite import SCHEMA, execute
    if req["operation"] == "describe":
        return {
            "schema": SCHEMA,
            "description": {
                "qa-visual": "Compare screenshots",
                "qa-advisor": "Prepare a draft for review",
                "qa-review": "Prepare a bounded defect for independent review",
                "qa-suite": "Assess the proposed test plan",
            }[PLUGIN],
        }
    if req["operation"] == "execute":
        return execute(req)
    raise ValueError


try:
    request = json.loads(sys.stdin.buffer.read(24 * 1024 * 1024 + 1))
    print(json.dumps({"api_version": 2, **handle(request)}, allow_nan=False))
except (
    KeyError,
    TypeError,
    ValueError,
    AttributeError,
    IndexError,
    OSError,
    ImportError,
    OverflowError,
    RuntimeError,
):
    sys.exit(
        "QA input, dependencies or evidence unavailable. Check the operator guide."
    )
