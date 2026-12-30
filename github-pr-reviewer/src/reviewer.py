"""Select public PRs and validate run-bound previews for human review."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import time

from github import GitHub, Refused, app_jwt, require
from source import packet, SECRET

ROOT = Path.home() / ".config" / "soulsteads" / "github-pr-reviewer"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def settings(root):
    for path in (root, root / "config.json", root / "app.pem"):
        info = path.lstat()
        kind = stat.S_ISDIR if path == root else stat.S_ISREG
        require(kind(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
                "private reviewer directory and files required")
    cfg = json.loads((root / "config.json").read_text())
    require(set(cfg) == {"app_id", "repositories"} and type(cfg["app_id"]) is int
            and cfg["app_id"] > 0, "invalid application configuration")
    repos = cfg["repositories"]
    require(isinstance(repos, dict) and repos and len(set(k.lower() for k in repos)) == len(repos),
            "configure unique repositories")
    for name, rule in repos.items():
        require(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_][A-Za-z0-9_.-]*", name)
                and isinstance(rule, dict) and set(rule) == {"branches"}
                and isinstance(rule["branches"], list) and rule["branches"]
                and all(isinstance(b, str) and b and "*" not in b for b in rule["branches"]),
                "invalid repository policy")
    return cfg


def public_repo(repo, name):
    return (isinstance(repo, dict) and isinstance(repo.get("full_name"), str)
            and repo["full_name"].casefold() == name.casefold()
            and repo.get("visibility") == "public" and repo.get("private") is False)


def eligible(client, pr, rule):
    return (pr["state"] == "open" and pr["draft"] is False and not pr.get("merged")
            and pr["user"]["login"] != client.bot and pr["base"]["ref"] in rule["branches"]
            and all(public_repo(pr[side]["repo"], client.repo) for side in ("base", "head")))


def conversation(client, pr):
    number = int(pr["number"])
    reviews = list(client.pages(f"/pulls/{number}/reviews"))
    inline = list(client.pages(f"/pulls/{number}/comments"))
    issues = list(client.pages(f"/issues/{number}/comments"))
    mention = re.compile(r"(?<![\w-])@" + re.escape(client.bot.removesuffix("[bot]")) + r"(?![\w-])", re.I)
    feedback, states = [], {}
    for kind, records in (("review", reviews), ("line", inline), ("comment", issues)):
        for record in records:
            login = record["user"]["login"]
            body = record.get("body") or ""
            entry = {"kind": kind, "id": record["id"], "author": login, "body": body,
                     "date": record.get("updated_at") or record.get("submitted_at")}
            if kind == "line":
                entry.update(path=record["path"], line=record.get("line"),
                             parent=record.get("in_reply_to_id"))
            if kind == "review":
                entry["state"] = record["state"]
            trusted = (login == pr["user"]["login"] or
                       record.get("author_association") in ("OWNER", "MEMBER", "COLLABORATOR"))
            if not trusted or record["user"].get("type") != "User":
                continue
            if kind == "review" and record["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                states[login] = record["state"]
            if kind in ("review", "line") or mention.search(body):
                feedback.append(entry)
    feedback.sort(key=lambda e: e["date"] or "")
    return {"feedback": feedback}, "CHANGES_REQUESTED" in states.values()


def candidate(client, number, rule, app_id):
    pr = client.api(f"/pulls/{number}")
    require(pr["number"] == number, "unexpected pull request number")
    if not eligible(client, pr, rule):
        return None
    discussion, blocked = conversation(client, pr)
    # Base branch movement alone must not create a review storm.
    key = digest(["preview", app_id, client.repo, number, pr["base"]["ref"], pr["head"]["sha"],
                  discussion, rule, pr["title"], pr["body"]])
    return pr, discussion, key, blocked


def safe_text(text, limit):
    require(isinstance(text, str) and 0 < len(text.strip()) <= limit and not SECRET.search(text)
            and not re.search(r"<!--|!\[|<img|\x00", text, re.I), "invalid review text")
    # Avoid notifying arbitrary users or activating slash commands from generated text.
    text = re.sub(r"\b[0-9a-fA-F]{40,64}\b", lambda m: m[0][:10], text.strip())
    return re.sub(r"(?m)^([ \t]*)/", r"\1／", text.replace("@", "＠"))


def payload(review, binding):
    require(set(review) == {"decision", "complete", "summary", "findings"} and type(review["complete"]) is bool, "invalid review")
    event = review["decision"]
    findings = review["findings"]
    require(event in ("REQUEST_CHANGES", "APPROVE", "COMMENT") and isinstance(findings, list)
            and len(findings) <= 12 and (event != "REQUEST_CHANGES" or findings)
            and (event != "APPROVE" or not findings), "inconsistent decision")
    comments = []
    for finding in findings:
        path, line = finding["path"], finding["line"]
        require(set(finding) == {"path", "line", "body"} and type(line) is int
                and line in binding["lines"].get(path, []), "finding outside added lines")
        comments.append({"path": path, "line": line, "side": "RIGHT",
                         "body": safe_text(finding["body"], 1500)})
    if not review["complete"] or (event == "APPROVE" and binding["blocked"]):
        event = "COMMENT"
    body = safe_text(review["summary"], 4000)
    return {"commit_id": binding["head"], "event": event, "comments": comments,
            "body": body}


def consensus(review, verification, binding):
    body = payload(review, binding)
    if verification is None:
        return body
    second = payload(verification, binding)
    if body["event"] == second["event"] == "APPROVE":
        return body
    # A change request requires independent evidence on at least one common line.
    def location(comment):
        return (comment["path"], comment["line"])

    first_lines = {location(c) for c in body["comments"]}
    second_lines = {location(c) for c in second["comments"]}
    overlap = first_lines & second_lines
    if body["event"] == second["event"] == "REQUEST_CHANGES" and overlap:
        body["comments"] = [c for c in body["comments"] if location(c) in overlap]
        return body
    body["event"] = "COMMENT"
    body["body"] = ("Human decision needed\n\n"
                    + safe_text(review["summary"], 4000) + "\n\n**Independent review**\n\n"
                    + safe_text(verification["summary"], 4000))
    body["comments"].extend(c for c in second["comments"] if location(c) not in first_lines)
    return body


class Reviewer:
    def __init__(self, root=ROOT):
        self.cfg = settings(root)
        self.repos = self.cfg["repositories"]
        self.jwt = app_jwt(self.cfg["app_id"], root / "app.pem")
        self.db = sqlite3.connect(root / "reviews.sqlite3", timeout=10)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS runs (
              run TEXT PRIMARY KEY, item TEXT, revision TEXT, state TEXT, expires REAL, data TEXT);
            CREATE INDEX IF NOT EXISTS by_item ON runs(item, state);
            CREATE TABLE IF NOT EXISTS visited (item TEXT PRIMARY KEY, checked REAL);
        """)

    def scan(self, run=None, target=None):
        # A trigger may narrow the private allowlist. It cannot choose a URL or
        # change the repository policy, and a stale event never falls back to another PR.
        selected = None
        if target is not None and target != {}:
            require(isinstance(target, dict) and set(target) == {"repository", "number"}
                    and isinstance(target["repository"], str) and type(target["number"]) is int
                    and 0 < target["number"] < 2**53, "invalid pull request target")
            selected = next((r for r in self.repos if r.lower() == target["repository"].lower()), None)
            require(selected, "pull request repository is not selected")
        if run is not None and self.db.execute("SELECT 1 FROM runs WHERE run=?", (run,)).fetchone():
            raise Refused("run already collected")
        # Persist a rotation cursor so a busy or broken repository cannot starve the others.
        with self.db:
            self.db.execute("UPDATE runs SET state='expired',data=NULL WHERE state='claimed' AND expires<=?",
                            (time.time(),))
        visited = dict(self.db.execute("SELECT item,checked FROM visited"))
        errors = []
        repos = [selected] if selected else sorted(self.repos, key=lambda k: visited.get(k, 0))
        for repo in repos:
            rule = self.repos[repo]
            item = repo
            self.touch(repo)
            try:
                client = GitHub(self.jwt, repo)
                if target:
                    numbers = [target["number"]]
                else:
                    numbers = [int(p["number"]) for p in client.pages("/pulls?state=open&sort=created&direction=asc")
                               if eligible(client, p, rule)]
                for number in sorted(numbers, key=lambda n: visited.get(f"{repo}#{n}", 0)):
                    item = f"{repo}#{number}"
                    self.touch(item)
                    found = candidate(client, number, rule, self.cfg["app_id"])
                    if not found:
                        continue
                    pr, discussion, key, blocked = found
                    previous = self.db.execute("""SELECT state FROM runs WHERE item=? AND
                        revision=? AND ((state='claimed' AND expires>?) OR (state='preview' AND data IS NOT NULL))""",
                        (item, key, time.time())).fetchone()
                    if previous:
                        continue
                    if run is None:
                        return {"status": "pending", "item": item, "revision": key, "errors": errors,
                                "target": {"repository": repo, "number": number}}
                    result, lines = packet(client, pr, discussion)
                    binding = {"repo": repo, "number": number, "head": pr["head"]["sha"],
                               "base": pr["base"]["sha"], "lines": lines, "blocked": blocked}
                    with self.db:
                        self.db.execute("INSERT INTO runs VALUES (?,?,?,'claimed',?,?)",
                                        (run, item, key, time.time() + 3600, json.dumps(binding)))
                    return result
            except (Refused, OSError, subprocess.SubprocessError, ValueError, http.client.HTTPException) as exc:
                reason = str(exc) if isinstance(exc, Refused) else "GitHub or clone failure"
                errors.append({"item": item, "reason": reason})
        return {"status": "idle", "errors": errors}

    def touch(self, item):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO visited VALUES (?,?)", (item, time.time()))

    def preview(self, run, review, verification=None):
        row = self.db.execute("SELECT item,revision,state,expires,data FROM runs WHERE run=?", (run,)).fetchone()
        if not row:
            return {"status": "idle"}
        item, key, state, expires, data = row
        receipt = {"item": item, "revision": key}
        if state == "preview":
            return json.loads(data) if data is not None else dict(receipt, status="unavailable")
        if state != "claimed":
            return dict(receipt, status=state)
        binding = json.loads(data)
        repo, number = binding["repo"], binding["number"]
        rule = self.repos.get(repo)
        if not rule or time.time() >= expires:
            return dict(receipt, status="expired")
        client = GitHub(self.jwt, repo)
        current = candidate(client, number, rule, self.cfg["app_id"])
        if current:
            pr, _, fresh_key, blocked = current
        if not current or fresh_key != key or pr["base"]["sha"] != binding["base"]:
            self.finish(run, "stale")
            return dict(receipt, status="stale")
        binding["blocked"] = binding["blocked"] or blocked
        body = consensus(review, verification, binding)
        result = dict(receipt, status="preview", event=body["event"], head=binding["head"],
                      base=binding["base"], proposed=body)
        # Commit the complete proposal before returning. A lost stdio response
        # can then be replayed without asking GitHub or recomputing a decision.
        self.finish(run, "preview", json.dumps(result))
        return result

    def finish(self, run, state, data=None):
        with self.db:
            self.db.execute("UPDATE runs SET state=?,data=? WHERE run=?", (state, data, run))
