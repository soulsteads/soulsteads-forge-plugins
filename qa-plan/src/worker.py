"""Local operator side. The Forge protocol cannot supply commands or checkout paths."""

import argparse
import fcntl
import json
import os
import re
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import evidence
from coordinator import ORDER, PROJECTS, REV, campaign, read, report, targets_for, write

WORK = "plugin.qa-plan.full-data"


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", repo, *args], text=True, stderr=subprocess.DEVNULL, timeout=90
    ).strip()


def pin(folder, root, extras, quick):
    projects = {}
    for name in PROJECTS + extras:
        if name in projects or not re.fullmatch(r"soulsteads(?:-[a-z0-9]+)*", name):
            raise ValueError("Invalid or repeated project")
        repo = root / name
        rev = None
        if (repo / ".git").exists():
            rev = git(repo, "rev-parse", "--verify", "HEAD^{commit}")
        projects[name] = rev
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    data = {
        "revision": REV,
        "root": str(root.resolve()),
        "projects": projects,
        "quick": quick,
    }
    with (folder / "targets.json").open("x") as stream:
        json.dump(data, stream, indent=2)
    return projects


def commands(project, checkout, quick):
    if (checkout / "validate.sh").is_file():
        yield ["bash", "validate.sh"] + (["--quick"] if quick else [])
    elif (checkout / "pyproject.toml").is_file() and (
        checkout / "rust/Cargo.lock"
    ).is_file():
        yield ["python3", "-B", "-m", "pytest", "--collect-only" if quick else "-q"]
        if not quick:
            yield ["cargo", "test", "--locked", "--manifest-path", "rust/Cargo.toml"]
    else:
        raise ValueError("no supported validation entry point")
    if quick:
        return
    if project == "soulsteads-agent-workboard":
        yield ["cargo", "build", "--locked", "--bin", "soulsteads-workboard"]
        yield [
            "python3",
            "scripts/validate_recovery.py",
            "target/debug/soulsteads-workboard",
            "../recovery-evidence",
        ]
    if project == "soulsteads-agent-gateway":
        yield ["cargo", "build", "--locked", "--bin", "soulsteads-agent-gateway"]
        for drill in ("audit-drill", "recovery-drill"):
            yield [
                "python3",
                f"scripts/{drill}.py",
                "target/debug/soulsteads-agent-gateway",
            ]


def execute(argv, directory, env, log, timeout):
    process = subprocess.Popen(
        argv,
        cwd=directory,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        return process.wait(timeout=timeout)
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def checkout(source, dest, revision, env, log):
    # Independent objects, refs and untracked files. Never execute in the operator checkout.
    for args in (
        [
            "clone",
            "--quiet",
            "--no-hardlinks",
            "--no-checkout",
            "--",
            str(source),
            str(dest),
        ],
        ["-C", str(dest), "checkout", "--quiet", "--detach", revision],
    ):
        if execute(["git", *args], dest.parent, env, log, 180):
            raise ValueError("checkout unavailable")


def run_project(name, rev, targets, log, timeout, scratch):
    if not rev:
        return {"status": "blocked", "reason": "missing checkout"}
    source = Path(targets["root"]) / name
    # Installer tests reject any world-writable ancestor, including /tmp.
    with tempfile.TemporaryDirectory(prefix="qa-", dir=scratch) as temp:
        tmp = Path(temp)
        repo = tmp / "source"
        home = tmp / "home"
        home.mkdir()
        env = {
            "PATH": os.environ["PATH"],
            "HOME": str(home),
            "TMPDIR": temp,
            "LANG": "C.UTF-8",
            "GIT_TERMINAL_PROMPT": "0",
            "PYTHONNOUSERSITE": "1",
            "RUSTUP_HOME": os.environ.get("RUSTUP_HOME", str(Path.home() / ".rustup")),
        }
        # A dedicated cache can be shared between disposable test homes.
        if os.environ.get("QA_CARGO_HOME"):
            env["CARGO_HOME"] = os.environ["QA_CARGO_HOME"]
        if (source / ".venv/bin/python3").is_file():
            env["PATH"] = str(source / ".venv/bin") + os.pathsep + env["PATH"]
        checkout(source, repo, rev, env, log)
        for line in git(repo, "ls-tree", "-r", "HEAD").splitlines():
            if not line.startswith("160000 "):
                continue
            meta, path = line.split("\t", 1)
            if path not in ("platform", "vendor/soulsteads-platform"):
                raise ValueError("unknown submodule")
            dep = source / path
            if not (dep / ".git").exists():
                dep = source.parent / "soulsteads-platform"
            checkout(dep, repo / path, meta.split()[-1], env, log)
        deadline = time.monotonic() + timeout
        for i, argv in enumerate(commands(name, repo, targets["quick"]), 1):
            log.write(("\n$ " + " ".join(argv) + "\n").encode())
            log.flush()
            rc = execute(argv, repo, env, log, max(0, deadline - time.monotonic()))
            if rc:
                return {"status": "fail", "step": i, "exit_code": rc}
        return {"status": "pass"}


def worker(folder, timeout):
    if read(folder / "request.json")["revision"] != REV:
        raise ValueError("No matching Forge submission")
    targets = targets_for(folder)
    with (folder / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = folder / "source.json"
        data = (
            read(path)
            if path.exists()
            else {"status": "running", "projects": {}, "quick": targets["quick"]}
        )
        if data["quick"] != targets["quick"]:
            raise ValueError("Campaign mode changed")
        for name, rev in targets["projects"].items():
            rows = data["projects"]
            if name in rows:
                if rows[name]["status"] == "running":
                    rows[name].update(
                        status="blocked", reason="interrupted, inspect before retry"
                    )
                continue
            rows[name] = {"revision": rev, "status": "running"}
            write(path, data)
            start = time.monotonic()
            try:
                with (folder / (name + ".log")).open("xb") as log:
                    outcome = run_project(
                        name, rev, targets, log, timeout, folder.parent
                    )
            except subprocess.TimeoutExpired:
                outcome = {"status": "blocked", "reason": "timeout"}
            except (OSError, ValueError, subprocess.CalledProcessError):
                outcome = {
                    "status": "blocked",
                    "reason": "check checkout and prerequisites",
                }
            rows[name].update(outcome, seconds=round(time.monotonic() - start, 2))
            write(path, data)
            print(name, outcome["status"], flush=True)
        states = {v["status"] for v in rows.values()}
        data["status"] = (
            "fail"
            if "fail" in states
            else "blocked"
            if states != {"pass"}
            else "preflight"
            if targets["quick"]
            else "pass"
        )
        write(path, data)


def forge(*args, data=None):
    result = subprocess.run(
        ["soulsteads-forge", *args],
        check=False,
        text=True,
        capture_output=True,
        input=json.dumps(data) if data is not None else None,
        timeout=90,
    )
    if result.returncode:
        raise ValueError(
            "Forge command failed. Check connectivity, plugin activation and actor grants."
        )
    return json.loads(result.stdout)


def submit(name, key):
    run_id = forge(
        "work", "run", WORK, "--key", key, "--params", "-", data={"campaign": name}
    )["run_id"]
    print("Forge run", run_id, flush=True)
    for _ in range(120):
        row = forge("runs", "inspect", run_id)
        if row["status"] == "SUCCESS":
            summary = row["output"]["output"]["report"]
            if summary["campaign"] != name or summary["revision"] != REV:
                raise ValueError("Mismatched Forge campaign")
            return summary
        if row["status"] not in ("ADMITTED", "ENQUEUED", "PENDING"):
            raise ValueError("Inspect the failed Forge run")
        time.sleep(0.5)
    raise ValueError("Forge is still processing. Inspect the run before retrying.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("campaign")
    prepare.add_argument("root", type=Path)
    prepare.add_argument("--extra", action="append", default=[])
    prepare.add_argument("--quick", action="store_true")
    for action in ("run", "worker", "refresh"):
        sub = commands.add_parser(action)
        sub.add_argument("campaign")
        if action != "refresh":
            sub.add_argument(
                "--timeout", type=int, default=7200, help="seconds per project"
            )
    export = commands.add_parser("export")
    export.add_argument("campaign")
    export.add_argument("directory", type=Path)
    export.add_argument("--scope", type=Path)
    template = commands.add_parser("template")
    template.add_argument("campaign")
    template.add_argument("test_id")
    template.add_argument("--scope", type=Path)
    for action in ("attach", "record", "dispatch"):
        sub = commands.add_parser(action)
        sub.add_argument("campaign")
        sub.add_argument("file", type=Path)
        if action == "dispatch":
            sub.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    name = args.campaign
    folder = campaign(name)
    if args.action == "prepare":
        print(json.dumps(pin(folder, args.root, args.extra, args.quick), indent=2))
        return 0
    if args.action in ("export", "template", "attach", "record", "dispatch"):
        if read(folder / "request.json")["revision"] != REV:
            raise ValueError("Mismatched Forge request")
        if args.action == "export":
            scope = read(args.scope) if args.scope else None
            evidence.export(folder, args.directory, scope)
        elif args.action == "template":
            scope = read(args.scope) if args.scope else None
            print(json.dumps(evidence.template(folder, args.test_id, scope), indent=2))
        elif args.action == "attach":
            print(evidence.attach(folder, args.file))
        elif args.action == "record":
            if args.file.is_dir():
                entries = {x.stem: x for x in args.file.glob("*.json")}
                if not entries or set(entries) - set(ORDER):
                    raise ValueError("Supply a directory of TEST-ID.json packets")
                for tid in ORDER:
                    if tid in entries:
                        packet = read(entries[tid])
                        if packet["test_id"] != tid:
                            raise ValueError("Wrong case filename")
                        print(
                            tid, evidence.record(folder, packet)["status"], flush=True
                        )
            else:
                print(json.dumps(evidence.record(folder, read(args.file)), indent=2))
        else:
            root = Path(targets_for(folder)["root"])
            print(evidence.dispatch(folder, args.file, root, args.timeout))
        return 0
    if args.action == "run":
        submit(name, "qa-start-" + name)
    if args.action != "refresh":
        worker(folder, args.timeout)
    summary = (
        report(name)
        if args.action == "worker"
        else submit(name, f"qa-report-{name}-{time.time_ns()}")
    )
    print(json.dumps(summary, indent=2))
    return {"pass": 0, "fail": 1, "blocked": 2}[summary["verdict"]]
