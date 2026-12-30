"""Build a reproducible installable Forge v2 directory with a single Python zipapp."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
ID = "github-pr-reviewer"
SKILL_IDS = ("code-review", "rust-best-practices", "dbos-rust",
             "supabase-postgres-best-practices", "receiving-code-review")


def load_skills():
    # Explicit package inputs only. Never discover skills in a checkout or agent home.
    rules = {}
    for name in SKILL_IDS:
        path = HERE / "guidance" / (name + ".md")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"missing or linked reviewer skill: {name}")
        text = path.read_text(encoding="utf-8").strip()
        if not text or "${" in text or "\0" in text:
            raise ValueError(f"invalid reviewer skill: {name}")
        rules[name] = text
    # Forge caps the complete prompt at 120,000 bytes, including its wrapper.
    if len("\n\n".join(rules.values()).encode()) > 10_000:
        raise ValueError("reviewer skills exceed the instruction budget")
    return rules


def build(dest, profile, verifier=None, schedule_only=False):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", profile):
        raise ValueError("invalid Forge runner profile")
    if verifier == profile:
        raise ValueError("primary and verifier profiles must be distinct")
    dest.mkdir(parents=True, exist_ok=True)
    flow = json.loads((HERE / "review.json").read_text())
    skills = load_skills()
    digest = hashlib.sha256(json.dumps(skills, sort_keys=True).encode()).hexdigest()
    flow["description"] += f" Reviewer skills {digest[:12]}."
    steps = flow["work"]["input"]["steps"]
    if schedule_only:
        # Forge v0.5.1 cannot stage a parameterized first plugin step.
        del flow["work"]["input"]["params"]
        del steps[0]["action"]["input"]["target"]
    steps[1]["action"]["input"]["profile"] = profile
    if verifier is not None:
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", verifier):
            raise ValueError("invalid verifier profile")
        # The second reviewer sees the original evidence, never the first decision.
        verify = copy.deepcopy(steps[1])
        verify["id"] = "verify"
        verify["action"]["input"]["profile"] = verifier
        verify["action"]["input"]["prompt"] += (
            " Independently trace caller-visible behavior and error paths. Look for"
            " a concrete counterexample before agreeing that the change is correct.")
        steps.insert(2, verify)
        steps[-1]["needs"].append("verify")
        steps[-1]["action"]["input"]["verification"] = {"$ref": "/steps/verify/output/result"}

    workflow = dest / "review.json"
    workflow.write_text(json.dumps(flow, indent=2) + "\n")

    # Forge retains the exact work definition across uninstall/reinstall.
    revision = hashlib.sha256(workflow.read_bytes()).hexdigest()[:12]
    name = "review-" + revision
    work_id = f"plugin.{ID}.{name}"
    script = dest / "reviewer"
    script.write_bytes(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(script, "a") as archive:
        for path in sorted((HERE / "src").glob("*.py")):
            archive.writestr(zipfile.ZipInfo(path.name), path.read_bytes())
        policy = f"VERIFY = {verifier is not None}\nWORK_ID = {work_id!r}\nSKILLS = {skills!r}\n"
        archive.writestr(zipfile.ZipInfo("policy.py"), policy)
        archive.writestr(zipfile.ZipInfo("LICENSE"), (HERE.parent / "LICENSE").read_bytes())
        for notice in ("SOURCES.md", "LICENSE-MIT.txt"):
            archive.writestr(zipfile.ZipInfo("guidance/" + notice),
                             (HERE / "guidance" / notice).read_bytes())
    script.chmod(0o755)

    def resource(kind, name, path):
        return {"kind": kind, "id": name, "path": path.name,
                "digest": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()}

    manifest = {
        "id": ID, "version": "0.2.0", "api_version": "v2",
        "description": "Review selected GitHub pull requests with a Forge runner.",
        "capabilities": ["github-pr-review"], "requires": [], "conflicts": [],
        "runtime": {"executable": "script:main", "timeout_seconds": 300},
        "contributions": [
            {"kind": "workflow", "id": name},
            {"kind": "cli", "id": "pending", "metadata": {
                "command_path": ["pending"], "description": "Check for reviewable changes without running an agent."}},
        ],
        "resource_declarations": [resource("script", "main", script),
                                  resource("workflow", name, workflow)],
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return work_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="pr-review")
    parser.add_argument("--verifier-profile")
    parser.add_argument("--schedule-only", action="store_true", help="Build for Forge v0.5.1 without PR targets")
    parser.add_argument("--package", action="store_true", help="Rebuild the checked-in default installation directory")
    args = parser.parse_args()
    if args.package and (args.schedule_only or args.verifier_profile or args.profile != "pr-review"):
        parser.error("the checked-in package uses the default runner and targeted workflow")
    dest = HERE / "package" if args.package else HERE.parent / "dist" / ID
    print(build(dest, args.profile, args.verifier_profile, args.schedule_only))
