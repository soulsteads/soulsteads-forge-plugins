"""Reproduce the installable Forge package from a reviewed QA plan revision."""

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "plan.lock.json").read_text())


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def inventory(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)

    if git("rev-parse", "HEAD").decode().strip() != LOCK["revision"] or git(
        "status", "--porcelain"
    ):
        raise ValueError("Use a clean checkout at the locked plan revision")
    subprocess.run(["bash", "validate.sh"], cwd=root, check=True)
    data = subprocess.check_output(
        [sys.executable, "-B", "scripts/build_test_manifest.py"], cwd=root
    )
    cases = {}
    for item in json.loads(data)["tests"]:
        key = item["test_id"]
        cases[key] = {
            k: item[k]
            for k in (
                "test_id",
                "title",
                "file",
                "concept_file",
                "automation_class",
                "human_gate",
                "depends_on",
            )
        }
        cases[key]["criteria"] = [
            line[2:].strip()
            for line in item["pass_criteria"].splitlines()
            if line.startswith("- ")
        ]
        if not cases[key]["criteria"]:
            raise ValueError("No pass criteria for " + key)
    if len(cases) != LOCK["cases"]:
        raise ValueError("Incomplete inventory")
    return {
        "lock": LOCK,
        "cases": cases,
        "contract": json.loads(
            git("show", "HEAD:reference/dispatch-prerequisites.json")
        ),
    }


def build(root, dest, state=None):
    plan = inventory(root)
    dest.mkdir(parents=True, exist_ok=True)
    exe = dest / "qa"
    exe.write_bytes(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(exe, "a") as archive:

        def put(name, data):
            archive.writestr(
                zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED
            )

        for name in ("__main__.py", "coordinator.py", "worker.py", "evidence.py"):
            put(name, (HERE / "src" / name).read_bytes())
        put("readiness.py", (root / "scripts/check_dispatch_readiness.py").read_bytes())
        put("LICENSE", (root / "LICENSE").read_bytes())
        put(
            "NOTICE",
            "Plan metadata and readiness checker from "
            + LOCK["repository"]
            + " at "
            + LOCK["revision"]
            + " (Apache-2.0). Metadata reduced to review fields.",
        )
        put("plan.json", json.dumps(plan, sort_keys=True))
        put("location.py", "STATE = " + repr(str(state.resolve()) if state else None))
    exe.chmod(0o755)
    flow = dest / "workflow.json"
    flow.write_bytes((HERE / "workflow.json").read_bytes())
    manifest = {
        "id": "qa-plan",
        "version": "0.1.0",
        "api_version": "v2",
        "description": "Coordinate evidence-backed Soulsteads QA campaigns.",
        "capabilities": ["suite-qa"],
        "requires": [],
        "conflicts": [],
        "runtime": {"executable": "script:main", "timeout_seconds": 60},
        "contributions": [
            {"kind": "workflow", "id": "full-data"},
            {
                "kind": "cli",
                "id": "report",
                "metadata": {
                    "command_path": ["report"],
                    "description": "Show a campaign summary or a case by ID.",
                },
            },
        ],
        "resource_declarations": [
            {
                "kind": kind,
                "id": name,
                "path": path.name,
                "digest": digest(path.read_bytes()),
            }
            for kind, name, path in [
                ("script", "main", exe),
                ("workflow", "full-data", flow),
            ]
        ],
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--dest", type=Path, default=HERE.parent / "dist/qa-plan")
    parser.add_argument(
        "--state", type=Path, help="Private directory for an isolated local build"
    )
    args = parser.parse_args()
    build(args.plan.resolve(), args.dest, args.state)
