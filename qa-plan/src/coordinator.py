"""Campaign state stays local. Only bounded summaries enter the Forge journal."""

import hashlib
import json
import os
import re
import tempfile
import zipfile
from collections import Counter
from graphlib import TopologicalSorter
from pathlib import Path

from location import STATE
from readiness import assess

with zipfile.ZipFile(Path(__file__).parent) as package:
    PLAN = json.loads(package.read("plan.json"))

PROJECTS = [
    "soulsteads",
    "soulsteads-acp",
    "soulsteads-agent-computer",
    "soulsteads-agent-forge",
    "soulsteads-agent-gateway",
    "soulsteads-agent-harness",
    "soulsteads-agent-home",
    "soulsteads-agent-manager",
    "soulsteads-agent-messaging",
    "soulsteads-agent-skillstore",
    "soulsteads-agent-workboard",
    "soulsteads-chat-connector",
    "soulsteads-forge-plugins",
    "soulsteads-model-router",
    "soulsteads-platform",
]
CASES = PLAN["cases"]
ORDER = tuple(
    TopologicalSorter({k: v["depends_on"] for k, v in CASES.items()}).static_order()
)
if set(ORDER) != set(CASES) or len(ORDER) != PLAN["lock"]["cases"]:
    raise ValueError("Invalid QA graph")
ROOT = Path(STATE) if STATE else Path.home() / ".local/state/soulsteads/qa-plan"
NAME = re.compile(r"[a-z][a-z0-9-]{0,47}")
REV = PLAN["lock"]["revision"]


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as tmp:
        json.dump(data, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
    os.replace(tmp.name, path)


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 4_000_000:
        raise ValueError("Invalid record")
    return json.loads(path.read_bytes())


def campaign(name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("Invalid campaign ID")
    path = ROOT / name
    if path.is_symlink():
        raise ValueError("Invalid campaign directory")
    return path


def targets_for(folder):
    targets = read(folder / "targets.json")
    projects = targets["projects"]
    if (
        targets["revision"] != REV
        or not isinstance(targets["quick"], bool)
        or not set(PROJECTS).issubset(projects)
        or not Path(targets["root"]).is_absolute()
    ):
        raise ValueError("Incomplete project inventory")
    for name, rev in projects.items():
        if not re.fullmatch(r"soulsteads(?:-[a-z0-9]+)*", name) or (
            rev is not None and not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", rev)
        ):
            raise ValueError("Invalid project or revision")
    return targets


def inventory():
    return {
        "plan": PLAN["lock"],
        "human_gates": sum(c["human_gate"] for c in CASES.values()),
        "classes": dict(Counter(c["automation_class"] for c in CASES.values())),
    }


def queue(name, run_id):
    folder = campaign(name)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise ValueError("Campaign must be private")
    for sub in ("cases", "proof"):
        if (folder / sub).is_symlink():
            raise ValueError("Invalid campaign subdirectory")
        (folder / sub).mkdir(exist_ok=True, mode=0o700)
    request = folder / "request.json"
    # Atomic creation keeps the first Forge run as the owner across retries.
    with tempfile.NamedTemporaryFile(dir=folder, mode="w") as tmp:
        json.dump({"revision": REV, "forge_run": run_id}, tmp)
        tmp.flush()
        try:
            os.link(tmp.name, request)
        except FileExistsError:
            pass
    return report(name)


def proof(folder, record):
    refs = record.get("evidence")
    if not isinstance(refs, list) or not 1 <= len(refs) <= 32:
        return False
    for ref in refs:
        if not isinstance(ref, str) or not re.fullmatch(r"[0-9a-f]{64}", ref):
            return False
        path = folder / "proof" / ref
        if (
            path.is_symlink()
            or not path.is_file()
            or not 0 < path.stat().st_size <= 16_000_000
        ):
            return False
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != ref:
                return False
    return True


def evaluate(folder, case, prior):
    tid = case["test_id"]
    file = folder / "cases" / (tid + ".json")
    if not file.exists():
        return "blocked", ["missing case preflight"]
    packet = read(file)
    scope = packet["scope"]
    if (
        packet["test_id"] != tid
        or scope["run_id"] != folder.name
        or packet["revision"] != REV
    ):
        return "blocked", ["wrong case, campaign or revision"]
    receipts = packet["receipts"]
    decision = assess(case, PLAN["contract"], scope, receipts)
    if not decision["dispatchable"]:
        return "blocked", decision["blocked"]
    if not all(r["scope"] == scope and proof(folder, r) for r in receipts):
        return "blocked", ["missing or changed receipt evidence"]
    for dep in case["depends_on"]:
        if prior[dep]["status"] != "pass" and not any(
            r["kind"] == "ordering-result"
            and r["name"] == dep
            and r["scope"] == scope
            and r["status"] == "waived"
            for r in receipts
        ):
            return "blocked", ["unresolved dependency " + dep]
    result = packet.get("result")
    if not result:
        proposal = folder / "proposals" / tid
        if (proposal / "packet.json").is_file():
            return "blocked", ["adapter evidence awaiting independent review"]
        if proposal.exists():
            return "blocked", ["inspect incomplete adapter attempt"]
        return "blocked", ["ready for execution and review"]
    if (
        result["scope"] != scope
        or not proof(folder, result)
        or not result["reviewed_by"].strip()
        or not result["executed_by"].strip()
        or result["reviewed_by"].strip().casefold()
        == result["executed_by"].strip().casefold()
    ):
        return "blocked", ["missing independent review or scoped result evidence"]
    criteria = result["criteria"]
    if [c["text"] for c in criteria] != case["criteria"]:
        return "blocked", ["incomplete or mismatched criteria"]
    states = {c["result"] for c in criteria} | {result["result"]}
    if "fail" in states or result.get("severity") in ("P0", "P1"):
        return "fail", ["reviewed failure"]
    if states != {"pass"} or result.get("cleanup") != "complete":
        return "blocked", ["incomplete results or cleanup"]
    return "pass", []


def describe_case(tid):
    return {
        **CASES[tid],
        "instructions": f"https://github.com/{PLAN['lock']['repository']}/blob/{REV}/{CASES[tid]['concept_file']}",
        "requirements": PLAN["contract"]["cases"].get(tid, {}),
    }


def report(name, detail=None):
    folder = campaign(name)
    request = read(folder / "request.json")
    if request["revision"] != REV:
        raise ValueError("Use a fresh campaign for a different plan")
    rows = {}
    for tid in ORDER:
        try:
            status, reasons = evaluate(folder, CASES[tid], rows)
        except (AttributeError, ValueError, KeyError, TypeError, OSError):
            status, reasons = "blocked", ["invalid evidence packet"]
        rows[tid] = {"status": status, "reasons": reasons}
        if detail == tid:
            return {**describe_case(tid), **rows[tid]}
    if detail is not None:
        raise ValueError("Unknown case")
    counts = Counter(row["status"] for row in rows.values())
    path = folder / "source.json"
    source = read(path) if path.exists() else {"status": "queued", "projects": {}}
    source_states = {key: row["status"] for key, row in source["projects"].items()}
    state = source["status"]
    if state not in {"pass", "fail", "blocked", "queued", "preflight", "running"}:
        raise ValueError("Invalid project status")
    if source_states:
        targets = targets_for(folder)
        pins = targets["projects"]
        if not set(source_states) <= set(pins) or not set(source_states.values()) <= {
            "pass",
            "fail",
            "blocked",
            "running",
        }:
            raise ValueError("Invalid source results")
        if "fail" in source_states.values():
            state = "fail"
        elif state == "pass" and (
            source.get("quick") is not False
            or targets["quick"]
            or set(source_states) != set(pins)
            or any(
                not rev or source["projects"][name]["revision"] != rev
                for name, rev in pins.items()
            )
        ):
            state = "blocked"
    elif state == "pass":
        state = "blocked"
    verdict = (
        "fail"
        if counts["fail"] or state == "fail"
        else (
            "pass"
            if state == "pass"
            and source_states
            and set(source_states.values()) == {"pass"}
            and counts["pass"] == len(CASES)
            else "blocked"
        )
    )
    summary = {
        "campaign": name,
        "revision": REV,
        "verdict": verdict,
        "source": state,
        "projects": source_states,
        "total": len(rows),
        "cases": {k: counts[k] for k in ("pass", "fail", "blocked")},
        "failures": [key for key, row in rows.items() if row["status"] == "fail"],
        "blocked_examples": [
            key for key, row in rows.items() if row["status"] == "blocked"
        ][:8],
    }
    write(folder / "report.json", {"summary": summary, "cases": rows})
    return summary
