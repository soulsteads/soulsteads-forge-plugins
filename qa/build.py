"""Build both v2 plugins from local sources and the exact proposed plan."""

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "plan.lock.json").read_text())


def plan(root):
    if subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip() != LOCK["revision"] or subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=root
    ):
        raise ValueError("Use the clean pinned checkout")
    for script in ("validate_okf", "validate_pass_fail", "validate_test_graph"):
        subprocess.run(
            [sys.executable, "-B", "scripts/" + script + ".py"], cwd=root, check=True
        )
    subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "scripts"],
        cwd=root,
        check=True,
    )
    data = json.loads(
        subprocess.check_output(
            [sys.executable, "-B", "scripts/build_test_manifest.py"], cwd=root
        )
    )
    cases = {c["test_id"]: c for c in data["tests"]}
    if (
        len(cases) != LOCK["cases"]
        or sum(len(c["observations"]) for c in cases.values()) != LOCK["observations"]
        or sum(len(c["variants"]) or 1 for c in cases.values()) != LOCK["variants"]
    ):
        raise ValueError("Plan counts changed")
    files = {
        name: (root / "scripts" / name).read_bytes()
        for name in ("plan.py", "check_dispatch_readiness.py", "run_record.py")
    }
    files.update(
        {
            "cases.json": json.dumps(cases, sort_keys=True),
            "plan.lock.json": (HERE / "plan.lock.json").read_bytes(),
            "dispatch.json": (
                root / "reference/dispatch-prerequisites.json"
            ).read_bytes(),
            "LICENSE": (root / "LICENSE").read_bytes(),
            "NOTICE": "Generated manifest and upstream Python modules from "
            + LOCK["repository"]
            + " (Apache-2.0), see plan.lock.json.",
        }
    )
    rules = json.loads((HERE / "execution.json").read_text())
    if rules["version"] != 1:
        raise ValueError("Unsupported execution format")
    seen = set()
    for item in rules["bindings"]:
        tid = item["test_id"]
        key = (tid, item["step"])
        case = cases[tid]
        if (
            key in seen
            or case["human_gate"]
            or case["variants"]
            or case["depends_on"]
            or case["observations"][item["step"] - 1]["expected"] != item["expected"]
            or item["step"] < 1
            or case["observations"][item["step"] - 1]["action"] != item["action"]
            or (item["runner"], item["assertion"])
            not in {
                ("qa-visual", "exact-rgba"),
                ("inventory", "same-identifiers"),
                ("home-create", "tracked-editable-files"),
            }
        ):
            raise ValueError(
                "Check the pinned action and automation eligibility for " + tid
            )
        seen.add(key)
    files["execution.json"] = json.dumps(rules, sort_keys=True)
    return files


def build(dest, plugin, job, params, files):
    folder = dest / plugin
    folder.mkdir(exist_ok=True, parents=True)
    exe = folder / plugin
    exe.write_bytes(b"#!/usr/bin/env python3\n")
    files.update(
        {
            "identity.py": f"PLUGIN = {plugin!r}\n",
            "__main__.py": (HERE / "src/__main__.py").read_bytes(),
        }
    )
    with zipfile.ZipFile(exe, "a") as archive:
        for name, content in sorted(files.items()):
            archive.writestr(
                zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED
            )
    exe.chmod(0o755)
    description = (
        "Compare a baseline and observed screenshot."
        if plugin == "qa-visual"
        else "Evaluate the proposed suite plan against reviewed variant evidence."
    )
    step = {
        "id": "check",
        "action": {
            "type": "plugin." + plugin,
            "input": {k: {"$ref": "/params/" + k} for k in params},
        },
    }
    workflow = {
        "description": description,
        "enabled": False,
        "work": {
            "type": "workflow",
            "input": {
                "params": params,
                "steps": [step],
                "output": {"report": {"$ref": "/steps/check/output"}},
            },
        },
    }
    if plugin == "qa-advisor":
        description = (
            "Draft a test or diagnose an observation using the configured qa model."
        )
        workflow["description"] = description
        inputs = workflow["work"]["input"]
        inputs["steps"].append(
            {
                "id": "draft",
                "needs": ["check"],
                "action": {
                    "type": "model",
                    "input": {
                        "model": "qa",
                        "prompt": {"$ref": "/steps/check/output/prompt"},
                    },
                },
            }
        )
        inputs["output"]["report"] = {
            "draft": {"$ref": "/steps/draft/output/text"},
            "review_required": True,
        }
    flow = folder / "workflow.json"
    flow.write_text(json.dumps(workflow, indent=2) + "\n")
    manifest = {
        "id": plugin,
        "version": "0.1.0",
        "api_version": "v2",
        "description": description,
        "capabilities": [plugin],
        "requires": [],
        "conflicts": [],
        "runtime": {"executable": "script:main", "timeout_seconds": 90},
        "contributions": [{"kind": "workflow", "id": job}],
        "resource_declarations": [
            {
                "kind": kind,
                "id": key,
                "path": p.name,
                "digest": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for kind, key, p in [("script", "main", exe), ("workflow", job, flow)]
        ],
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--dest", type=Path, default=HERE / "packages")
    args = parser.parse_args()
    build(
        args.dest,
        "qa-visual",
        "compare",
        {"forge_images": {"baseline": {}, "actual": {}}},
        {"visual.py": (HERE / "src/visual.py").read_bytes()},
    )
    build(
        args.dest,
        "qa-advisor",
        "suggest",
        {"mode": "plan", "facts": {}},
        {"advisor.py": (HERE / "src/advisor.py").read_bytes()},
    )
    files = plan(args.checkout)
    for module in ("suite", "operator_cli", "profile_suite", "scope_binding"):
        files[module + ".py"] = (HERE / "src" / (module + ".py")).read_bytes()
    build(
        args.dest,
        "qa-suite",
        "assess",
        {"campaign": "local", "snapshot": "0" * 64},
        files,
    )
