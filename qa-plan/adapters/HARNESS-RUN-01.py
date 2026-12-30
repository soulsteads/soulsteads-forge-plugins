"""Verify the pinned case graph and byte-for-byte regeneration in a disposable clone."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

request = json.load(sys.stdin)
rev = request["revision"]
if request["scope"]["builds"].get("plan") != rev:
    sys.exit("Scope must identify the pinned plan build")
source = Path(request["root"]) / "soulsteads-test-plan"
subprocess.run(
    [
        "git",
        "clone",
        "--quiet",
        "--no-hardlinks",
        "--no-checkout",
        "--",
        source,
        "plan",
    ],
    check=True,
)
subprocess.run(
    ["git", "-C", "plan", "checkout", "--quiet", "--detach", rev], check=True
)


def run(*args):
    return subprocess.run(args, cwd="plan", text=True, capture_output=True, check=True)


validation = run("bash", "validate.sh")
manifest = run(sys.executable, "-B", "scripts/build_test_manifest.py").stdout
items = json.loads(manifest)["tests"]
if len(items) != request["count"]:
    sys.exit("Unexpected manifest size")
run(sys.executable, "-B", "scripts/generate_okf_tests.py")
changed = run("git", "status", "--porcelain").stdout.splitlines()
print(
    json.dumps(
        {
            "revision": rev,
            "count": len(items),
            "validation": validation.stdout + validation.stderr,
            "manifest_sha256": hashlib.sha256(manifest.encode()).hexdigest(),
            "changed": changed,
            "criteria": ["pass", "pass", "fail" if changed else "pass"],
        }
    )
)
