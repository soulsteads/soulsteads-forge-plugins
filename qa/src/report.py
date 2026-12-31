"""Export one assessed campaign for private offline review."""

import base64
import json
import os
import tempfile
from html import escape

from run_record import require

from suite import CASES, digest, load_snapshot

HEADER = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'">
<title>Soulsteads QA evidence</title>
<style>
*{box-sizing:border-box}body{background:#f3f6fa;color:#142638;margin:0;font:16px/1.5 system-ui,sans-serif}
main{max-width:1080px;margin:auto;padding:clamp(14px,3vw,36px);overflow-wrap:anywhere}
header{background:#102b43;color:white;border-radius:16px;padding:24px}h1,h2,h3,p{margin:8px 0}
h1{font-size:clamp(25px,4vw,38px)}h2{font-size:21px}h3{font-size:16px;margin-top:18px}
article{background:white;border:1px solid #d9e0e7;border-radius:14px;margin:20px 0;padding:20px}
summary{cursor:pointer;font-weight:600;padding:12px 0}details{border-top:1px solid #dae2ea}
b{font:700 12px/1.5 system-ui;letter-spacing:.05em;display:inline-block;border-radius:5px;padding:3px 9px;
color:#744600;background:#fff0c9;text-transform:uppercase;margin-right:6px}
.pass{background:#d5f6e9;color:#075e48}.fail{background:#ffdfdf;color:#941e26}
code,pre{font:14px/1.5 monospace}pre{background:#f3f6fa;padding:14px;white-space:pre-wrap;overflow-wrap:anywhere}
img{display:block;max-width:100%;height:auto;margin:12px auto;border:1px solid #dde5ee;border-radius:8px}
small{font-size:13px}a{color:#114e93}li{margin:8px 0}
</style><main>"""


def badge(state):
    return f'<b class="{escape(state)}">{escape(state)}</b>'


def observation(text):
    try:
        return escape(json.dumps(json.loads(text), indent=2, ensure_ascii=False))
    except (ValueError, RecursionError):
        return escape(text)


def export(path, key):
    batch, _, report = load_snapshot(path, key)
    target = path / "reports" / (key + ".html")
    records = batch["records"]
    passed = sum(r["result"] == "pass" for rec in records for r in rec["observations"])
    total = sum(len(rec["observations"]) for rec in records)
    pending_steps = sum(
        r["result"] == "pending" for rec in records for r in rec["observations"]
    )
    pending = sum(c["result"] == "pending" for rec in records for c in rec["checks"])
    parts = [
        HEADER,
        f"""<header><small>SOULSTEADS QA · PRIVATE SNAPSHOT</small>
    <h1>{escape(path.name)} {badge(report["verdict"])}</h1>
    <p>{passed} of {total} recorded steps passed · {pending_steps} step{"s" if pending_steps != 1 else ""} pending · {pending} check{"s" if pending != 1 else ""} pending</p>
    <p>{len(records)} of {report["planned"]} variants submitted · {report["unreported"]} unreported</p>
    <p>Review status: {escape(report["review_status"])}. Recorded results do not establish qualification.</p>
    <small>Snapshot <code>{key[:12]}</code> · Select a step to inspect its results and evidence.</small></header>""",
    ]
    budget = 32_000_000
    images = {}
    for rec, row in zip(records, report["results"], strict=True):
        tid = rec["test_id"]
        title = CASES[tid]["title"]
        variant = " · " + str(row["variant"]) if row["variant"] else ""
        parts.append(
            f"<article><h2>{badge(row['result'])} {escape(tid)} · {escape(title + variant)}</h2>"
        )
        for field in ("defect", "blocker"):
            if rec[field]:
                parts.append(f"<p>{field.capitalize()} · {escape(rec[field])}</p>")
        parts.append(
            "<details><summary>Fixture and build</summary><pre>"
            + escape(json.dumps(rec["scope"], indent=2))
            + "</pre></details>"
        )
        for n, step in enumerate(rec["observations"], 1):
            expanded = " open" if step["result"] == "fail" else ""
            parts.append(f"""<details{expanded}><summary>{badge(step["result"])} {n}. {escape(step["action"])}</summary>
            <h3>Expected</h3><p>{escape(step["expected"])}</p><h3>Observed</h3>
            <pre>{observation(step["actual"]) or "Awaiting evidence"}</pre>""")
            for ref in step["evidence"]:
                source = path / "proof" / ref
                if source.stat().st_size <= budget and ref not in images:
                    data = source.read_bytes()
                    require(digest(data) == ref, "Evidence changed during export")
                    if data.startswith(b"\x89PNG\r\n\x1a\n"):
                        images[ref] = base64.b64encode(data).decode("ascii")
                        budget -= len(data)
                label = f"<code>{ref[:12]}</code>"
                if ref in images:
                    parts.append(f'<a href="#proof-{ref}">Image {label}</a> ')
                else:
                    parts.append(f"Local proof {label} ")
            parts.append("</details>")
        parts.append(
            "<h3>Acceptance and cleanup</h3><small>A pass for a failure condition means it was absent.</small><ul>"
        )
        for check in rec["checks"]:
            if check["section"] == "fail_criteria":
                criterion = "Failure condition · " + check["criterion"]
            else:
                criterion = check["criterion"]
            parts.append("<li>" + badge(check["result"]) + escape(criterion))
            if check["actual"]:
                parts.append(
                    "<details><summary>Check details</summary><pre>"
                    + observation(check["actual"])
                    + "</pre></details>"
                )
            parts.append("</li>")
        parts.append("</ul></article>")
    for i, (ref, data) in enumerate(images.items(), 1):
        parts.append(
            f'<article id="proof-{ref}"><h2>Image {i} · {ref[:12]}</h2><img loading="lazy" alt="QA screenshot {i}" src="data:image/png;base64,{data}"><a href="#">Back to results</a></article>'
        )
    parts.append("</main></html>")
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        f.write("".join(parts).encode())
    os.replace(f.name, target)
    return {
        "report": str(target),
        "verdict": report["verdict"],
        "embedded_images": len(images),
        "review_status": report["review_status"],
    }
