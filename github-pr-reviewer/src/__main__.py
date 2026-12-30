"""Forge stdio v2. No user-supplied URLs, credentials, commands or policy changes."""
import fcntl
import json
import os
import sys

from github import Refused, require
from policy import SKILLS, VERIFY, WORK_ID
from review_skills import collection_output
from reviewer import Reviewer, ROOT

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["action"],
    "properties": {"action": {"enum": ["collect", "preview"]}, "review": {"type": "object"},
                   "verification": {"type": "object"}, "target": {"type": "object"}},
}


def dispatch(req):
    require(req["api_version"] == 2, "protocol v2 required")
    op = req["operation"]
    if op == "describe":
        return {"description": "Collect evidence or preview a review without posting to GitHub.", "schema": SCHEMA}
    require(op in ("execute", "cli"), "unsupported operation")
    if op == "execute":
        run = req["context"]["run_id"]
        data = req["input"]
        collect = data.get("action") == "collect" and set(data) <= {"action", "target"}
        fields = {"action", "review", "verification"} if VERIFY else {"action", "review"}
        require(collect or (set(data) == fields and data["action"] == "preview"), "invalid action")
        if VERIFY and not collect:
            require(isinstance(data["verification"], dict), "independent assessment required")
    reviewer = Reviewer()
    with (ROOT / "review.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if op == "cli":
            args = req["args"]
            require(req["command"] == ["pending"] and (not args or
                    (len(args) == 2 and args[1].isascii() and args[1].isdigit())),
                    "expected pending [OWNER/REPOSITORY NUMBER]")
            target = {"repository": args[0], "number": int(args[1])} if args else {}
            result = dict(reviewer.scan(target=target), work_id=WORK_ID)
            return {"exit_code": 0, "stdout": json.dumps(result) + "\n", "stderr": ""}
        if collect:
            return {"output": collection_output(reviewer.scan(run, data.get("target", {})), SKILLS)}
        return {"output": reviewer.preview(run, data["review"], data.get("verification"))}


os.umask(0o077)
request = json.load(sys.stdin)
try:
    reply = dispatch(request)
except Exception as exc:
    # Never print tokens, tracebacks, response bodies or untrusted process output.
    reason = str(exc) if isinstance(exc, Refused) else "check private config, GitHub App access and local dependencies"
    if request.get("operation") == "cli":
        reply = {"exit_code": 1, "stdout": "", "stderr": reason + "\n"}
    else:
        print(reason, file=sys.stderr)
        sys.exit(1)
print(json.dumps({"api_version": 2, **reply}))
