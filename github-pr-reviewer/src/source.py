"""Read Git objects without checking out a working tree or running project code."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from github import require
from review_skills import select

SENSITIVE = re.compile(r"(^|/)(\.env(\..*)?|\.npmrc|\.netrc|id_rsa|credentials[^/]*|[^/]+\.(pem|p12|key))$", re.I)
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_|gh[pousr]_[a-zA-Z0-9]{20,}|sk-[a-zA-Z0-9_-]{30,}")


def git(directory, *args):
    # Fetch public objects without GitHub credentials or inherited Git configuration.
    env = {"PATH": os.environ["PATH"], "HOME": str(directory), "LANG": "C",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
           "GIT_ALLOW_PROTOCOL": "https"}
    for name in ("HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy", "SSL_CERT_FILE"):
        if name in os.environ:
            env[name] = os.environ[name]
    cmd = ["git", "-c", "http.followRedirects=false", "-c", "core.hooksPath=/dev/null",
           "-c", "core.quotePath=false", *args]
    with tempfile.TemporaryFile(dir=directory) as output:
        subprocess.run(cmd, cwd=directory, env=env, stdin=subprocess.DEVNULL, stdout=output,
                       stderr=subprocess.DEVNULL, timeout=90, check=True)
        require(output.tell() <= 200_000, "Git output exceeds review limit")
        output.seek(0)
        return output.read().decode("utf-8")


def added_lines(diff, names):
    files = iter(names)
    line = None
    locations = {}
    for row in diff.split("\n"):
        if row.startswith("diff --git "):
            name = next(files, None)
            require(name is not None, "unexpected patch header")
            locations[name] = []
            line = None
        elif row.startswith("@@ "):
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
            require(match, "invalid patch hunk")
            line = int(match[1])
        elif line is not None and row.startswith(("+", " ")):
            if row.startswith("+"):
                locations[name].append(line)
            line += 1
    require(len(locations) == len(names), "incomplete patch")
    return locations


def test_paths(paths):
    """Identify nearby unit tests by convention without scanning file contents."""
    for path in paths:
        file = Path(path)
        ext = file.suffix
        if ext in (".ts", ".js", ".tsx", ".jsx"):
            for tag in ("test", "spec"):
                yield str(file.with_suffix("." + tag + ext))
                yield str(file.parent / "__tests__" / (file.stem + "." + tag + ext))
        elif ext == ".py":
            yield str(file.with_name("test_" + file.name))
            yield "tests/test_" + file.name
        elif ext == ".go":
            yield str(file.with_name(file.stem + "_test.go"))
        elif ext == ".rs":
            yield "tests/" + file.name


def packet(client, pr, discussion):
    head, base = pr["head"]["sha"], pr["base"]["sha"]
    require(all(re.fullmatch("[0-9a-f]{40}", s) for s in (head, base)), "invalid commit")
    require(0 < pr["changed_files"] <= 80, "file count outside review limits")
    with tempfile.TemporaryDirectory(prefix="forge-review-") as tmp:
        root = Path(tmp)
        git(root, "clone", "--bare", "--no-tags", "--single-branch",
            "--filter=blob:none", "--branch", pr["base"]["ref"],
            f"https://github.com/{client.repo}.git", "repo.git")

        def read(*args):
            return git(root, "--git-dir=repo.git", *args)

        require(read("rev-parse", "HEAD").strip() == base, "base moved during clone")
        read("fetch", "--no-tags", "origin", f"refs/pull/{int(pr['number'])}/head")
        require(read("rev-parse", "FETCH_HEAD").strip() == head, "head moved during fetch")
        ancestor = read("merge-base", "--all", base, head).strip()
        require(re.fullmatch("[a-f0-9]{40}", ancestor), "ambiguous merge base")
        options = ("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                   "--ignore-submodules=none", "--no-color")
        stats = read(*options, "--numstat", "-z", ancestor, head, "--")
        names = []
        for entry in stats.rstrip("\0").split("\0"):
            added, removed, path = entry.split("\t", 2)
            require(added.isdigit() and removed.isdigit(), "binary change requires a human")
            require(path.isprintable() and not SENSITIVE.search(path), "restricted path")
            names.append(path)
        require(pr["changed_files"] <= len(names) <= 80, "incomplete or oversized change set")
        diff = read(*options, "--unified=8", ancestor, head, "--")
        require("Subproject commit " not in diff and "version https://git-lfs.github.com/spec/" not in diff,
                "submodule or Git LFS change requires a human")
        require(len(diff.encode()) <= 60_000, "patch exceeds review limit")
        locations = added_lines(diff, names)
        result = {"status": "ready", "repository": client.repo, "number": pr["number"],
                  "title": pr["title"], "description": pr["body"] or "", "head": head,
                  "diff": diff, "discussion": discussion, "file_context": {},
                  "skills": select(names, diff, discussion)}
        # Provide complete small changed files in addition to all diff hunks.
        size = len(json.dumps({"packet": result}, indent=2))
        require(size <= 100_000, "packet exceeds Forge runner limit")
        # Resolve related test paths with literal pathspecs, without interpreting
        # project-controlled globs or dereferencing symlinks.
        related = sorted(set(test_paths(names)) - set(names))[:64]
        tests = []
        if related:
            files = read("--literal-pathspecs", "ls-tree", "-r", "--name-only", "-z",
                         head, "--", *related)
            tests = [p for p in files.split("\0") if p in related and not SENSITIVE.search(p)]
        for name in [*tests, *names]:
            if size >= 95_000:
                break
            if name in locations and not locations[name]:
                continue
            obj = f"{head}:{name}"
            if int(read("cat-file", "-s", obj)) > 24_000:
                continue
            content = read("cat-file", "blob", obj)
            extra = len(json.dumps({name: content})) + 16
            if size + extra <= 100_000:
                result["file_context"][name] = content
                size += extra
        require(not SECRET.search(json.dumps(result)), "potential secret in review input")
        return result, locations
