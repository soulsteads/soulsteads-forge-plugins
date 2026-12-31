"""Prepare and assess local campaign evidence in an offline preview."""

import argparse
import fcntl
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from check_dispatch_readiness import assess as ready
from run_record import evaluate, receipt_templates, require

from profile_suite import git, prepare
from suite import (
    CASES,
    CONTRACT,
    LOCK,
    RULES,
    assess,
    assessment_output,
    digest,
    encode,
    folder,
    prepared_profile,
    proof,
    read,
    verify,
    write,
)


def forge(*args, body=None):
    p = subprocess.run(
        ["soulsteads-forge", *args],
        input=encode(body) if body else None,
        capture_output=True,
        timeout=120,
        check=True,
    )
    return json.loads(p.stdout)


def workflow(work, params):
    key = "qa-" + digest(encode([work, params]))
    run = forge(
        "work", "run", "plugin." + work, "--key", key, "--params", "-", body=params
    )["run_id"]
    print("Forge run", run, file=sys.stderr)
    for _ in range(300):
        info = forge("runs", "inspect", run)
        if info["status"] == "SUCCESS":
            return run, info["output"]["output"]["report"]
        require(
            info["status"] in {"ENQUEUED", "PENDING", "ADMITTED"},
            "Inspect the failed Forge run",
        )
        time.sleep(0.5)
    raise ValueError("Run still pending. Inspect it before retrying.")


def attach(path, data):
    require(0 < len(data) <= 16_000_000, "Use a nonempty redacted file up to 16 MB")
    ref = digest(data)
    target = path / "proof" / ref
    if not target.exists():
        with target.open("xb") as out:
            out.write(data)
    proof(path, ref)
    return ref


def inventory(root):
    require(
        git(root, "rev-parse", "HEAD").strip() == LOCK["revision"]
        and not git(root, "status", "--porcelain"),
        "Use a clean locked checkout",
    )
    paths = git(root, "ls-tree", "--name-only", "-r", "HEAD").splitlines()
    names = [
        Path(p).stem
        for p in paths
        if p.startswith("tests/") and p.endswith(".md") and p != "tests/index.md"
    ]
    index = re.findall(
        r"^\| ([A-Z][A-Z0-9-]*-\d+) \|",
        git(root, "show", "HEAD:reference/test-index.md"),
        re.MULTILINE,
    )
    source = re.findall(
        r"^## ([A-Z][A-Z0-9-]*-\d+): ",
        git(
            root,
            "grep",
            "-hE",
            "^## [A-Z][A-Z0-9-]*-[0-9]+: ",
            "HEAD",
            "--",
            "*.md",
            ":(exclude)tests/**",
        ),
        re.MULTILINE,
    )
    sets = {"source": source, "concepts": names, "index": index}
    errors = {
        k: {
            "missing": sorted(set(CASES) - set(ids)),
            "extra": sorted(set(ids) - set(CASES)),
            "duplicates": sorted(key for key, n in Counter(ids).items() if n > 1),
        }
        for k, ids in sets.items()
    }
    return {
        "counts": {k: len(v) for k, v in sets.items()},
        "errors": errors,
        "match": not any(any(v.values()) for v in errors.values()),
    }


def visual(path, baseline, actual):
    refs = {
        k: forge("images", "import", "qa-visual", str(f.resolve()))
        for k, f in (("baseline", baseline), ("actual", actual))
    }
    run, report = workflow("qa-visual.compare", {"forge_images": refs})
    require(report["images"] == refs, "Unexpected comparison inputs")
    with tempfile.TemporaryDirectory() as tmp:
        for i, ref in enumerate(
            [*refs.values(), *report.get("evidence_images", {}).values()]
        ):
            filename = Path(tmp) / str(i)
            forge("images", "export", run, ref["sha256"], str(filename))
            require(
                attach(path, filename.read_bytes()) == ref["sha256"],
                "Image verification failed",
            )
    return {"forge_run": run, **report}


def execute(path, args):
    rec = read(args.file)
    verify(path, rec)
    case = CASES[rec["test_id"]]
    require(
        evaluate(rec, case, CONTRACT)["result"] == "pending", "Use a pending record"
    )
    decision = ready(case, CONTRACT, rec["scope"], rec["receipts"])
    require(
        decision["dispatchable"]
        and not case["human_gate"]
        and not case["depends_on"]
        and not case["variants"],
        "Check preflight and operator permissions",
    )
    rule = next(
        (
            r
            for r in RULES["bindings"]
            if r["test_id"] == rec["test_id"] and r["step"] == args.step
        ),
        None,
    )
    require(rule is not None, "No reviewed runner for this observation")
    row = rec["observations"][args.step - 1]
    require(
        row["result"] == "pending" and not row["evidence"],
        "Observation already recorded",
    )
    require(
        rule["runner"] == "inventory",
        "Product and visual runners await independent qualification",
    )
    require(
        args.checkout and rec["scope"]["builds"].get("plan") == LOCK["revision"],
        "Pin builds.plan to the plan revision and supply --checkout",
    )
    observed = inventory(args.checkout)
    receipt = {
        "revision": LOCK["revision"],
        "rule": rule,
        "scope": rec["scope"],
        "observation": observed,
    }
    ref = attach(path, encode(receipt))
    row.update(actual=json.dumps(observed), evidence=[ref])
    row["result"] = "pass" if observed["match"] else "fail"
    rec["performed_by"] = "qa-suite.inventory"
    if not observed["match"]:
        rec["defect"] = "inventory-" + ref[:12]
    return rec


def defects(record):
    for group in ("observations", "checks"):
        for i, row in enumerate(record[group], 1):
            if row["result"] != "fail":
                continue
            yield {
                "case": record["test_id"],
                "variant": record["scope"].get("variant"),
                "severity": record["severity"],
                "defect": record["defect"],
                "scope": record["scope"],
                "reproduction": [
                    r["action"]
                    for r in record["observations"][
                        : i if group == "observations" else None
                    ]
                ],
                "expected": row.get("expected", row.get("criterion")),
                "actual": row["actual"],
                "evidence": row["evidence"],
                "next_check": "Repeat on a clean fixture and compare with the last known good build.",
            }


def check_ready(path, args):
    """Run only explicitly requested fixtures, each with a matching reviewed preflight."""
    require(
        not (
            args.actual
            or args.baseline
            or args.home_checkout
            or getattr(args, "forge_browser", None)
            or getattr(args, "router_browser", None)
            or getattr(args, "chromium", None)
        ),
        "Product and visual runners await independent qualification; attach reviewed evidence instead",
    )
    sources = {
        "inventory": args.plan_checkout,
        "home-create": args.home_checkout,
        "qa-visual": args.actual,
    }
    for rule in RULES["bindings"]:
        runner = rule["runner"]
        if not sources[runner]:
            continue
        sources_path = sources[runner]
        sources[runner] = None
        key = digest(encode([rule["test_id"], None]))
        file = path / "records" / (key + ".json")
        record = read(file)
        row = record["observations"][rule["step"] - 1]
        if row["result"] != "pending" or row["evidence"]:
            continue
        result = execute(
            path,
            argparse.Namespace(
                file=file,
                step=rule["step"],
                checkout=sources_path,
                actual=args.actual,
                baseline=args.baseline,
            ),
        )
        verify(path, result)
        evaluate(result, CASES[result["test_id"]], CONTRACT)
        write(file, result)


def run(path, profile):
    records = [read(f) for f in sorted((path / "records").glob("*.json"))]
    batch = {
        "revision": LOCK["revision"],
        "campaign": path.name,
        "profile": digest(encode(profile)),
        "changed": profile["changed"],
        "impacted": profile["impacted"],
        "records": records,
    }
    key = digest(encode(batch))
    report = assess(path, batch)
    report["defects"] = [bug for rec in records for bug in defects(rec)]
    for defect in report["defects"]:
        defect["changed_files_for_review"] = {
            name: item["changed_files"][:30]
            for name, item in profile["products"].items()
            if item.get("changed_files") and defect["case"] in item["cases"]
        }
    require(
        len(encode(batch)) <= 16_000_000,
        "Campaign snapshot exceeds 16 MB. Attach long evidence separately.",
    )
    write(path / "snapshots" / (key + ".json"), batch)
    write(path / "reports" / (key + ".json"), report)
    return assessment_output(path, batch, key, report)


def process(args):
    path = folder(args.campaign)
    if args.action == "prepare":
        return prepare(
            path,
            args.root,
            folder(args.previous) if args.previous else None,
            read(args.build_declarations) if args.build_declarations else None,
        )
    profile = prepared_profile(path)
    require(
        profile["revision"] == LOCK["revision"], "Create a fresh campaign for this plan"
    )
    if args.action == "report":
        from report import export

        return export(path, args.snapshot)
    if args.action in ("review", "file"):
        from handoff import handle

        return handle(path, args, defects, forge, workflow)
    if args.action in ("record", "run"):
        with (path / "worker.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == "run":
                check_ready(path, args)
                return run(path, profile)
            return accept(path, args)
    return accept(path, args)


def accept(path, args):
    if args.action == "attach":
        require(
            args.file.is_file()
            and not args.file.is_symlink()
            and args.file.stat().st_size <= 16_000_000,
            "Check file",
        )
        return attach(path, args.file.read_bytes())
    if args.action == "execute":
        return execute(path, args)
    if args.action == "advise":
        facts = read(args.file)
        require(
            isinstance(facts, dict) and facts and len(encode(facts)) <= 24000,
            "Supply a small reviewed JSON object",
        )
        # Preview reviewed data only; no model call from this evidence-only pilot.
        return {
            "mode": args.mode,
            "facts": facts,
            "review_required": True,
            "submitted": False,
        }
    rec = read(args.file)
    verify(path, rec)
    case = CASES[rec["test_id"]]
    row = evaluate(rec, case, CONTRACT)
    if args.action == "receipts":
        rec["receipts"] = receipt_templates(rec, case)
        return rec
    name = digest(encode([rec["test_id"], row["variant"]]))
    target = path / "records" / (name + ".json")
    if target.exists():
        old = read(target)
        require(
            old == rec
            or (
                old["scope"] == rec["scope"]
                and evaluate(old, case, CONTRACT)["result"] in ("pending", "blocked")
            ),
            "New scope or retest needs a new campaign",
        )
    write(target, rec)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in (
        "prepare",
        "attach",
        "receipts",
        "record",
        "execute",
        "run",
        "advise",
        "review",
        "file",
        "report",
    ):
        sub = commands.add_parser(action)
        sub.add_argument("campaign")
        if action == "prepare":
            sub.add_argument("root", type=Path)
            sub.add_argument("--previous")
            sub.add_argument("--build-declarations", type=Path)
        elif action == "report":
            sub.add_argument("snapshot")
        elif action in ("review", "file"):
            sub.add_argument("snapshot")
            sub.add_argument("--defect-index", type=int, required=True)
            sub.add_argument("--context", help="Digest of an attached, reviewed UTF-8 source or log excerpt")
            if action == "review":
                sub.add_argument("--submit", action="store_true", help="Unavailable during qualification")
            else:
                sub.add_argument("--project", required=True)
                sub.add_argument("--actor")
                sub.add_argument("--db", type=Path)
                sub.add_argument("--confirm", action="store_true", help="Unavailable during qualification")
        elif action != "run":
            sub.add_argument("file", type=Path)
        if action == "run":
            for key in ("plan-checkout", "home-checkout", "baseline", "actual", "forge-browser", "router-browser", "chromium"):
                sub.add_argument("--" + key, type=Path)
        if action == "execute":
            sub.add_argument("--step", type=int, required=True)
            for key in ("checkout", "baseline", "actual"):
                sub.add_argument("--" + key, type=Path)
        if action == "advise":
            sub.add_argument("--mode", choices=["plan", "diagnose"], required=True)
    args = parser.parse_args()
    try:
        result = process(args)
        print(json.dumps(result, indent=2) if not isinstance(result, str) else result)
        if args.action == "run":
            return {"pass": 0, "fail": 1, "blocked": 2}[result["verdict"]]
    except ValueError as error:
        sys.exit(str(error))
    except (
        TypeError,
        KeyError,
        AttributeError,
        IndexError,
        OSError,
        subprocess.SubprocessError,
    ):
        sys.exit("Check the campaign, record, installed plugins and Forge permissions.")
