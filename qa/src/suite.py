"""Validate immutable campaign snapshots with the proposed upstream evaluator."""

import hashlib
import json
import os
import re
import tempfile
import zipfile
from graphlib import TopologicalSorter
from pathlib import Path

from check_dispatch_readiness import read_json
from run_record import require, summary

with zipfile.ZipFile(Path(__file__).parent) as bundle:
    CASES, CONTRACT, LOCK, RULES = [
        json.loads(bundle.read(key + ".json"))
        for key in ("cases", "dispatch", "plan.lock", "execution")
    ]
ORDER = tuple(
    TopologicalSorter({key: c["depends_on"] for key, c in CASES.items()}).static_order()
)
ROOT = Path.home() / ".local/state/soulsteads/qa-suite"
NAME = r"[a-z][a-z0-9-]{0,47}"
DIGEST = r"[a-f0-9]{64}"
SCHEMA = {
    "type": "object",
    "required": ["campaign", "snapshot"],
    "additionalProperties": False,
    "properties": {
        "campaign": {"type": "string", "pattern": "^" + NAME + "$"},
        "snapshot": {"type": "string", "pattern": "^" + DIGEST + "$"},
    },
}


def folder(name):
    require(re.fullmatch(NAME, name), "Invalid campaign name")
    path = ROOT / name
    require(not path.is_symlink(), "Unexpected link")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()


def write(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(encode(value))
    os.replace(f.name, path)


def read(path):
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_size <= 16_000_000,
        "Check file type and size",
    )
    return read_json(path)


def proof(path, ref):
    require(
        isinstance(ref, str) and re.fullmatch(DIGEST, ref), "Use the digest from attach"
    )
    obj = path / "proof" / ref
    require(
        not obj.is_symlink() and obj.is_file() and 0 < obj.stat().st_size <= 16_000_000,
        "Missing evidence",
    )
    require(digest(obj.read_bytes()) == ref, "Evidence changed")


def verify(path, record):
    require(record["scope"]["run_id"] == path.name, "Wrong campaign")
    for row in record["observations"] + record["checks"] + record["receipts"]:
        for ref in row.get("evidence", []):
            proof(path, ref)


def assess(path, batch):
    require(
        batch["revision"] == LOCK["revision"] and batch["campaign"] == path.name,
        "Wrong plan or campaign",
    )
    records = batch["records"]
    for record in records:
        verify(path, record)
    report = summary(CASES, CONTRACT, records)
    passed = set()
    for tid in ORDER:
        items = [r for r in records if r["test_id"] == tid]
        if not items or len(items) != len(CASES[tid]["variants"] or [None]):
            continue
        results = [r for r in report["results"] if r["test_id"] == tid]
        if all(r["result"] == "pass" for r in results):
            passed.add(tid)
    for rec, row in zip(records, report["results"], strict=True):
        if row["result"] == "pass":
            for receipt in rec["receipts"]:
                if (
                    receipt["kind"] == "ordering-result"
                    and receipt["status"] != "waived"
                ):
                    require(
                        receipt["name"] in passed,
                        "Ordering prerequisite lacks reviewed results",
                    )
    report["verdict"] = (
        "fail"
        if report["counts"]["fail"]
        else "pass"
        if report["complete_pass"]
        else "blocked"
    )
    return report


def execute(request):
    data = request["input"]
    path = folder(data["campaign"])
    key = data["snapshot"]
    require(re.fullmatch(DIGEST, key), "Invalid snapshot")
    batch = read(path / "snapshots" / (key + ".json"))
    require(digest(encode(batch)) == key, "Snapshot changed")
    require(
        batch["profile"] == digest(encode(read(path / "profile.json"))),
        "Profile changed",
    )
    report = assess(path, batch)
    output = {
        k: report[k]
        for k in ("counts", "by_severity", "planned", "unreported", "verdict")
    }
    output.update(
        plan=LOCK,
        campaign=path.name,
        snapshot=key,
        changed_products=len(batch["changed"]),
        impacted_cases=len(batch["impacted"]),
        human_gates=sum(x["human_gate"] for x in CASES.values()),
    )
    return {"output": output}
