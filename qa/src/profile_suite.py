"""Profile public product documentation at pinned Git commits, without running it."""

import re
import subprocess
from pathlib import Path

from run_record import skeleton
from scope_binding import bindings

from suite import CASES, LOCK, ORDER, create_prepared_profile, prepared_profile, write


def git(repo, *argv):
    return subprocess.check_output(
        ["git", "-C", repo, *argv],
        stderr=subprocess.DEVNULL,
        timeout=30,
        text=True,
        errors="replace",
    )


def profile(repo, old):
    rev = git(repo, "rev-parse", "HEAD^{commit}").strip()
    files = git(repo, "ls-tree", "-r", "--name-only", rev).splitlines()
    docs = [
        p
        for p in files
        if p == "README.md" or p.startswith("docs/") and p.endswith(".md")
    ]
    text = "\n".join(git(repo, "show", rev + ":" + f)[:80000] for f in docs[:30])
    name = (
        repo.name.removeprefix("soulsteads-").removeprefix("agent-").replace("-", " ")
    )
    terms = ["website", "soulsteads"] if name == "soulsteads" else [name]
    mapped = [
        key
        for key in ORDER
        if any(
            re.search(
                r"\b" + re.escape(term) + r"\b", CASES[key]["products"], re.IGNORECASE
            )
            for term in terms
        )
    ]
    changed = None
    if old and old["revision"] != rev:
        try:
            changed = git(
                repo, "diff", "--name-only", old["revision"], rev, "--"
            ).splitlines()
        except subprocess.CalledProcessError:
            pass
    return {
        "revision": rev,
        "cases": mapped,
        "docs": docs[:30],
        "features": list(
            dict.fromkeys(re.findall(r"^## ([^\n]{2,120})$", text, re.MULTILINE))
        )[:80],
        "options": sorted(set(re.findall(r"(?<!\w)--[a-z][a-z0-9-]{2,50}", text)))[
            :150
        ],
        "integrations": sorted(
            set(re.findall(r"github\.com/soulsteads/(soulsteads-[a-z-]+)", text))
        ),
        "changed_files": changed,
        "config_examples": [
            p
            for p in files
            if "example" in p and p.endswith((".toml", ".yaml", ".json"))
        ][:50],
    }


def prepare(path, root, previous, build_declarations=None):
    old = prepared_profile(previous)["products"] if previous else {}
    products = {
        r.name: profile(r, old.get(r.name))
        for r in sorted(Path(root).iterdir())
        if re.fullmatch(r"soulsteads(?:-[a-z0-9]+)*", r.name) and (r / ".git").exists()
    }
    if not products:
        raise ValueError("No sibling Soulsteads checkouts found")
    changed = sorted(
        k
        for k in set(old) | set(products)
        if old.get(k, {}).get("revision") != products.get(k, {}).get("revision")
    )
    impacted = {
        key
        for name in changed
        for key in (products.get(name) or old[name])["cases"]
        if key in CASES
    }
    if not previous or any(not products.get(k, {}).get("cases") for k in changed):
        impacted = set(CASES)
    for key in reversed(ORDER):
        if key in impacted:
            impacted.update(CASES[key]["depends_on"])
    prepared = {
        "revision": LOCK["revision"],
        "products": products,
        "changed": changed,
        "impacted": sorted(impacted),
        "build_declarations": {} if build_declarations is None else build_declarations,
    }
    bindings(prepared, LOCK["revision"])
    path.mkdir(mode=0o700, parents=True)
    for sub in ("proof", "templates", "records", "snapshots", "reports"):
        (path / sub).mkdir(mode=0o700)
    index = []
    for key in ORDER:
        case = CASES[key]
        for variant in case["variants"] or [None]:
            record = skeleton(case, variant)
            record["scope"]["run_id"] = path.name
            filename = f"{len(index) + 1:03}-{key}.json"
            write(path / "templates" / filename, record)
            index.append(
                {
                    "test_id": key,
                    "variant": variant,
                    "file": filename,
                    "severity": case["severity"],
                    "human_gate": case["human_gate"],
                    "impacted": key in impacted,
                    "products": case["products"],
                }
            )
    write(path / "index.json", index)
    create_prepared_profile(path, prepared)
    return {
        "campaign": path.name,
        "directory": str(path),
        "products": len(products),
        "changed": changed,
        "impacted_cases": len(impacted),
        "variants": len(index),
    }
