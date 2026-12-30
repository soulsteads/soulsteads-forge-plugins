"""Optional timer. Check pending work before admitting a native Forge run."""
import argparse
import json
import re
import subprocess
import sys
import uuid


def pending(*args):
    output = subprocess.check_output(
        ["soulsteads-forge", "plugins", "run", "github-pr-reviewer", "pending", *args],
        timeout=320)
    return json.loads(output)


def candidates(repo):
    if repo is None:
        yield pending()
        return
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_][A-Za-z0-9_.-]*", repo):
        raise ValueError("expected OWNER/REPOSITORY")
    # gh only discovers open PR numbers. The plugin separately checks App access,
    # branch policy, revisions and feedback on each candidate.
    output = subprocess.check_output([
        "gh", "api", "--hostname", "github.com", "--paginate",
        f"repos/{repo}/pulls?state=open&per_page=100&sort=created&direction=asc",
        "--jq", ".[] | select(.draft == false and .head.repo.id == .base.repo.id) | .number",
    ], timeout=90)
    for number in output.splitlines():
        yield pending(repo, str(int(number)))


def poll(repo=None):
    failed = False
    for result in candidates(repo):
        for problem in result["errors"]:
            print(problem["item"], problem["reason"], file=sys.stderr)
            failed = True
        if result["status"] == "pending":
            subprocess.run(["soulsteads-forge", "work", "run", result["work_id"],
                            "--key", "review-" + uuid.uuid4().hex, "--params", "-"],
                           input=json.dumps({"target": result["target"]}).encode(),
                           check=True, timeout=60)
            break
    return int(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gh-repo", help="Discover PR numbers with gh for one selected OWNER/REPOSITORY")
    sys.exit(poll(parser.parse_args().gh_repo))
