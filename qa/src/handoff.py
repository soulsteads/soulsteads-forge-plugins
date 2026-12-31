"""Preview a verified failed observation; service-backed handoff remains deferred."""

import json
import os
import re
import subprocess

from run_record import require

import review
from suite import digest, encode, load_snapshot, proof


def select(path, args, defects):
    key = args.snapshot
    batch, profile, assessment = load_snapshot(path, key)
    require(assessment["verdict"] == "fail", "Only assessed failures can be reviewed")
    # Use the original observations, never user-editable text from a report.
    bugs = [(r, bug) for r in batch["records"] for bug in defects(r)]
    require(
        0 <= args.defect_index < len(bugs), "Select an existing zero-based defect index"
    )
    rec, bug = bugs[args.defect_index]
    facts = {
        k: bug[k] for k in ("case", "reproduction", "actual", "expected", "evidence")
    }
    facts["snapshot"] = key
    facts["changed_files"] = [
        name + "/" + f
        for name, item in profile["products"].items()
        if bug["case"] in item["cases"]
        for f in (item.get("changed_files") or [])
    ][:30]
    observation = digest(encode(facts))
    context = getattr(args, "context", None)
    if context:
        proof(path, context)
        source = path / "proof" / context
        require(
            source.stat().st_size <= review.MAX_CONTEXT,
            "Attach at most 6000 bytes of redacted context",
        )
        facts["context"] = {
            "sha256": context,
            "excerpt": source.read_bytes().decode("utf-8"),
        }
    params = {"facts": encode(facts).decode()}
    checked = review.execute({"input": params})["output"]
    return rec, bug, params, checked, observation


def inspect(forge, run, work):
    require(re.fullmatch(r"forge-v1-[a-f0-9]{64}", run), "Invalid Forge run ID")
    info = forge("runs", "inspect", run)
    require(
        info["run_id"] == run
        and info["work_id"] == "plugin." + work
        and info["status"] == "SUCCESS",
        "Check the original Forge run",
    )
    return info["output"]["output"]["report"]


def cites_observation(diagnosis, bug):
    quote = diagnosis.get("observed_quote", "").strip()
    return (
        len(quote) >= 4 and any(c.isalnum() for c in quote) and quote in bug["actual"]
    )


def issue(args, bug, run, diagnosis):
    sections = {
        "Scope": json.dumps(bug["scope"], sort_keys=True),
        "Reproduction": "\n".join(
            f"{n}. {a}" for n, a in enumerate(bug["reproduction"], 1)
        ),
        "Expected": bug["expected"],
        "Observed": bug["actual"],
        "Local evidence (SHA-256)": "\n".join(bug["evidence"]),
        "Excerpt cited by Harness": diagnosis["observed_quote"],
        "Hypothesis from Harness": diagnosis["hypothesis"],
        "Next check": diagnosis["next_check"],
        "Assessment snapshot": args.snapshot,
        "Review run": run,
    }
    return {
        "op": "issue_create",
        "project": args.project,
        "kind": "bug",
        "title": f"{bug['severity']} {bug['case']} · {bug['reproduction'][-1][:140]}",
        "description": "\n\n".join(
            f"## {name}\n{value}" for name, value in sections.items()
        ),
        "acceptance_criteria": [bug["expected"]],
        "labels": ["qa"],
    }


def file_bug(args, body, key):
    require(
        args.db
        and args.db.is_absolute()
        and args.db.is_file()
        and not args.db.is_symlink(),
        "Use an existing local Workboard database with an absolute path",
    )
    result = subprocess.run(
        [
            "soulsteads-workboard",
            "--db",
            str(args.db),
            "--actor",
            args.actor,
            "run",
            "--idempotency-key",
            "qa-" + key,
        ],
        env={"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]},
        input=encode(body),
        capture_output=True,
        check=True,
        timeout=30,
    )
    response = json.loads(result.stdout)
    require(
        response["ok"] and response["result"]["key"], "Check Workboard before retrying"
    )
    return {
        "issue": response["result"]["key"],
        "replayed": response.get("replayed", False),
    }


def handle(path, args, defects, forge, workflow):
    require(
        args.action == "review" and not args.submit,
        "Model submission and Workboard filing await independent qualification",
    )
    _, _, _, checked, observation = select(path, args, defects)
    return {
        "preview": checked["defect"],
        "fingerprint": checked["fingerprint"],
        "observation": observation,
        "review_required": True,
        "submitted": False,
    }
