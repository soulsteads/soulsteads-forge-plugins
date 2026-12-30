"""Local handoff between an operator, a case executor and an independent reviewer."""

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile

from readiness import scope_valid

from coordinator import (
    CASES,
    ORDER,
    PLAN,
    REV,
    describe_case,
    proof,
    read,
    report,
    write,
)


def template(folder, tid, scope):
    case = CASES[tid]
    if scope is None:
        scope = {
            "run_id": folder.name,
            "fixture_id": "",
            "baseline": "",
            "builds": {},
            "lane": "",
            "roles": {},
            "device": "",
        }
    elif not scope_valid(scope) or scope["run_id"] != folder.name:
        raise ValueError("Invalid campaign scope")
    required = [("preflight", tid)]
    if case["human_gate"]:
        required.append(("human-gate", tid))
    required.extend(("ordering-result", dep) for dep in case["depends_on"])
    requirements = PLAN["contract"]["cases"].get(tid, {})
    required.extend(
        ("fixture", name) for name in requirements.get("required_receipts", [])
    )
    return {
        "test_id": tid,
        "revision": REV,
        "scope": scope,
        "receipts": [
            {
                "kind": kind,
                "name": name,
                "scope": scope,
                "status": "blocked",
                "reviewed_by": "",
                "evidence": [],
            }
            for kind, name in required
        ],
        "result": {
            "scope": scope,
            "executed_by": "",
            "reviewed_by": "",
            "evidence": [],
            "result": "blocked",
            "cleanup": "pending",
            "criteria": [
                {"text": text, "result": "blocked"} for text in case["criteria"]
            ],
        },
    }


def export(folder, directory, scope):
    directory.mkdir(parents=True, exist_ok=False)
    packets = directory / "packets"
    packets.mkdir()
    index = []
    for tid in ORDER:
        write(packets / (tid + ".json"), template(folder, tid, scope))
        index.append(describe_case(tid))
    write(directory / "index.json", index)


def attach(folder, path):
    if (
        path.is_symlink()
        or not path.is_file()
        or not 0 < path.stat().st_size <= 16_000_000
    ):
        raise ValueError("Supply a nonempty redacted evidence file up to 16 MB")
    data = path.read_bytes()
    ref = hashlib.sha256(data).hexdigest()
    with tempfile.NamedTemporaryFile(dir=folder / "proof") as tmp:
        tmp.write(data)
        tmp.flush()
        try:
            os.link(tmp.name, folder / "proof" / ref)
        except FileExistsError:
            if not proof(folder, {"evidence": [ref]}):
                raise ValueError("Stored evidence has changed")
    return ref


def record(folder, packet):
    tid = packet["test_id"]
    scope = packet["scope"]
    expected = template(folder, tid, scope)
    if packet["revision"] != REV or not scope_valid(scope):
        raise ValueError("Wrong revision or incomplete scope")
    receipts = packet["receipts"]

    def keys(rows):
        return sorted((r["kind"], r["name"]) for r in rows)

    if keys(receipts) != keys(expected["receipts"]):
        raise ValueError("Include exactly the required receipts")
    result = packet.get("result")
    for row in receipts + ([result] if result else []):
        if row["scope"] != scope or not proof(folder, row):
            raise ValueError("Missing, changed or mismatched evidence")
    path = folder / "cases" / (tid + ".json")
    with (folder / "record.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.exists():
            previous = read(path)
            if previous == packet:
                return report(folder.name, tid)
            if previous["scope"] != scope or report(folder.name, tid)["status"] in (
                "pass",
                "fail",
            ):
                raise ValueError("Use a new campaign for a different scope or a retest")
        write(path, packet)
        return report(folder.name, tid)


def dispatch(folder, script, root, timeout):
    """Only an explicit local CLI invocation can select an adapter."""
    tid = script.stem
    case = CASES[tid]
    if (
        script.suffix != ".py"
        or case["human_gate"]
        or case["automation_class"] == "human"
    ):
        raise ValueError("Requires manual execution")
    with (folder / "record.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        packet = read(folder / "cases" / (tid + ".json"))
        if packet.get("result") or report(folder.name, tid)["reasons"] != [
            "ready for execution and review"
        ]:
            raise ValueError("Check readiness before dispatch")
        directory = folder / "proposals" / tid
        # A failed or interrupted attempt must never replay on a retry.
        directory.mkdir(parents=True, exist_ok=False)
        request = {
            "case": case,
            "scope": packet["scope"],
            "revision": REV,
            "count": len(CASES),
            "root": str(root.resolve()),
        }
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "HOME": tmp,
                "TMPDIR": tmp,
                "PATH": os.environ["PATH"],
                "LANG": "C.UTF-8",
                "GIT_TERMINAL_PROMPT": "0",
            }
            with (
                (directory / "output.json").open("xb") as out,
                (directory / "stderr.log").open("xb") as err,
            ):
                subprocess.run(
                    [sys.executable, "-I", str(script.resolve(strict=True))],
                    env=env,
                    cwd=tmp,
                    timeout=timeout,
                    check=True,
                    input=json.dumps(request).encode(),
                    stdout=out,
                    stderr=err,
                )
        observed = read(directory / "output.json")
        result = template(folder, tid, packet["scope"])["result"]
        states = observed["criteria"]
        if len(states) != len(result["criteria"]) or not set(states) <= {
            "pass",
            "fail",
            "blocked",
        }:
            raise ValueError("Invalid adapter observations")
        for row, state in zip(result["criteria"], states):
            row["result"] = state
        result.update(
            executed_by=script.name,
            evidence=[attach(folder, directory / "output.json")],
            result="fail"
            if "fail" in states
            else "blocked"
            if "blocked" in states
            else "pass",
        )
        packet["result"] = result
        write(directory / "packet.json", packet)
        return str(directory / "packet.json")
