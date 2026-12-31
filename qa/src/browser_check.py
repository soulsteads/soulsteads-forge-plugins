"""Operator-only browser fixtures. No target URL, credentials or actions from a plan."""

import hashlib
import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
import zipfile
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from run_record import require

from suite import LOCK, digest, encode

IMAGE = "postgres:17-bookworm"
VIEWPORT = {"width": 1440, "height": 1000}
WORK = "release-readiness"


def command(*args, env=None):
    return (
        subprocess.run(args, env=env, capture_output=True, check=True, timeout=60)
        .stdout.decode()
        .strip()
    )


def wait_ready(probe):
    for _ in range(60):
        try:
            return probe()
        except subprocess.CalledProcessError:
            time.sleep(0.5)
    raise TimeoutError("Fixture startup timed out")


@contextmanager
def fixture(root, forge, name):
    password = secrets.token_hex(24)
    # The CLI never takes a user-supplied connection, container or fixture home.
    container = command(
        "docker",
        "run",
        "--pull",
        "never",
        "-d",
        "--rm",
        "--name",
        name,
        "-p",
        "127.0.0.1::5432",
        "-e",
        "POSTGRES_DB=forgeqa",
        "-e",
        "POSTGRES_PASSWORD",
        IMAGE,
        env={**os.environ, "POSTGRES_PASSWORD": password},
    )
    try:
        address = command("docker", "port", container, "5432/tcp")
        require(address.startswith("127.0.0.1:"), "Use a local Docker engine")
        wait_ready(
            lambda: command(
                "docker",
                "exec",
                container,
                "pg_isready",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
                "-d",
                "forgeqa",
            )
        )
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = str(s.getsockname()[1])
        url = "http://127.0.0.1:" + port
        env = {"HOME": str(root), "PATH": os.environ["PATH"], "LANG": "C.UTF-8"}
        client = {**env, "FORGE_HOME": str(root / "forge"), "FORGE_URL": url}
        command(forge, "init", env=client)
        token = json.loads((root / "forge/config.json").read_text())["actors"][
            "operator"
        ]["token"]

        def query(*args):
            return json.loads(
                command(forge, *args, env={**client, "FORGE_TOKEN": token})
            )

        with subprocess.Popen(
            [forge, "serve", "--host", "127.0.0.1", "--port", port],
            env={
                **client,
                "FORGE_DATABASE_URL": f"postgresql://postgres:{password}@{address}/forgeqa",
            },
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as server:
            try:

                def snapshot():
                    if server.poll() is not None:
                        raise RuntimeError("Fixture exited")
                    return query("snapshot")

                first = wait_ready(snapshot)
                require(
                    first["work"] == [] and first["runs"] == [], "Use an empty fixture"
                )
                yield url, token, env, query
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
    finally:
        command("docker", "stop", "-t", "5", container)


def action_snapshot(locator):
    count = locator.count()
    if count != 1:
        return {
            "count": count,
            "label": "",
            "href": None,
            "visible": False,
            "box": None,
        }
    return {
        "count": count,
        "label": locator.inner_text(),
        "href": locator.get_attribute("href"),
        "visible": locator.is_visible(),
        "box": locator.bounding_box(),
    }


def initial_action(action, viewport, label, href):
    if (
        action["count"] != 1
        or action["label"] != label
        or action["href"] != href
        or not action["visible"]
        or action["box"] is None
    ):
        return False
    box = action["box"]
    return (
        box["width"] > 0
        and box["height"] > 0
        and box["x"] >= 0
        and box["y"] >= 0
        and box["x"] + box["width"] <= viewport["width"]
        and box["y"] + box["height"] <= viewport["height"]
    )


def journey(page, url, token, query, record):
    page.set_default_timeout(15000)
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(url + "/")
            else route.abort()
        ),
    )
    page.goto(url)
    page.fill("#token", token)
    page.click("#connect-submit")
    page.wait_for_selector("#ov-health")
    page.wait_for_selector("#token", state="hidden")
    record(2, True, {"view": "Overview", "operator_signed_in": True})
    # Read the actual initial viewport before any click can scroll to the link.
    primary = action_snapshot(page.locator("#ov-upcoming-empty a.primary"))
    link = page.locator('#ov-upcoming-empty a[href="#/transfer"]')
    imported = action_snapshot(link)
    viewport = page.evaluate(
        "() => ({width: innerWidth, height: innerHeight, x: scrollX, y: scrollY})"
    )
    create_in_view = initial_action(
        primary, viewport, "Create workflow", "#/workflows?mode=new"
    )
    import_in_view = initial_action(imported, viewport, "Import workflow", "#/transfer")
    record(
        3,
        create_in_view and import_in_view,
        {
            "work": 0,
            "primary": primary["label"],
            "href": primary["href"],
            "visible": primary["visible"],
            "viewport": viewport,
            "create": primary,
            "import": imported,
            "create_in_initial_view": create_in_view,
            "import_in_initial_view": import_in_view,
        },
    )
    # Never manufacture an onboarding success by bypassing the actual affordance.
    # If the link exists but is off-screen, step 3 fails; a later click may scroll
    # for the remaining journey, and does not change that recorded result.
    if (
        imported["count"] != 1
        or imported["label"] != "Import workflow"
        or imported["href"] != "#/transfer"
        or not imported["visible"]
    ):
        return
    with zipfile.ZipFile(Path(__file__).parent) as bundle:
        definition = bundle.read("release-readiness.json")
    link.click()
    page.fill("#tr-defs", definition.decode())
    page.click("#tr-defs-dry")
    status = page.inner_text("#tr-defs-status")
    preview = {
        "status": status,
        "named": WORK in page.inner_text("#tr-defs-result"),
        "import_enabled": page.is_enabled("#tr-defs-import"),
        "work": len(query("snapshot")["work"]),
        "bundle": digest(definition),
    }
    ok = (
        status == "Dry run: nothing was written."
        and preview["named"]
        and preview["import_enabled"]
        and preview["work"] == 0
    )
    record(4, ok, preview)
    if not ok:
        return
    page.click("#tr-defs-import")
    page.locator("#tr-defs-status").filter(has_text="Imported.").wait_for()
    page.goto(url + "/#/workflows")
    row = page.locator(f'#wf-table tr[data-workflow="{WORK}"]')
    row.wait_for()
    actions = {
        name: row.get_by_label(name + " " + WORK, exact=True).is_visible()
        for name in ("Open", "Run")
    }
    if not all(actions.values()):
        record(5, False, actions)
        return
    row.get_by_label("Run " + WORK, exact=True).click()
    page.fill("#run-params-json", "{")
    page.click("#wf-run")
    actions["invalid_rejected"] = page.locator(".wf-run-card .alert.error").is_visible()
    actions["runs_after_invalid"] = len(query("runs", "list"))
    if not actions["invalid_rejected"] or actions["runs_after_invalid"]:
        record(5, False, actions)
        return
    page.fill("#run-params-json", json.dumps({"task": "example checklist ready"}))
    page.click("#wf-run")
    run_id = page.get_attribute("#run-head", "data-run-id")
    runs = query("runs", "list")
    record(
        5,
        len(runs) == 1 and runs[0]["run_id"] == run_id,
        {**actions, "run_id": run_id, "runs": len(runs)},
    )
    page.wait_for_selector(
        '#run-head:is([data-run-status="SUCCESS"],[data-run-status="ERROR"],[data-run-status="FAILED"])'
    )
    info = query("runs", "inspect", run_id)
    steps = page.locator("#run-steps [data-step-id]").evaluate_all(
        "nodes=>nodes.map(n=>n.dataset.stepId)"
    )
    evidence = page.locator('#run-steps [data-step-control="output"]').count()
    final = page.locator('[aria-label="Final output"]')
    output = json.loads(final.inner_text()) if final.is_visible() else None
    status = page.get_attribute("#run-head", "data-run-status")
    ok = (
        info["status"] == status == "SUCCESS"
        and steps == ["produce", "consume"]
        and evidence == 2
        and output
        == info["output"]["output"]
        == {"report": "Observed: example checklist ready"}
        and page.get_attribute("#run-head", "data-run-id") == run_id
    )
    record(
        6,
        ok,
        {
            "run_id": run_id,
            "steps": steps,
            "step_outputs": evidence,
            "status": status,
            "report": output,
            "report_sha256": digest(encode(output)),
        },
    )


def check_binary(path, rec, binary, chromium, runner):
    product = runner.removesuffix("-browser")
    with binary.open("rb") as stream:
        require(
            hashlib.file_digest(stream, "sha256").hexdigest()
            == rec["scope"]["builds"].get(product),
            f"Pin builds.{product} to the exact binary SHA-256",
        )
    require(
        chromium.is_file()
        and all(
            r["result"] == "pending" and not r["evidence"]
            for r in rec["observations"] + rec["checks"]
        ),
        f"Use Chromium and a fresh {rec['test_id']} record",
    )
    require(
        not (path / (runner + ".started")).exists(),
        "Inspect the previous fixture and start a fresh campaign",
    )


def forge_checks(rec, step, actual, refs):
    # The plan pins these check positions. Leave subjective UX review to a person.
    for check in {3: (1, 4), 5: (2, 5), 6: (3,)}.get(step, ()):
        rec["checks"][check].update(
            result="pass", actual=json.dumps(actual), evidence=refs
        )
    if step == 6 and rec["observations"][4]["result"] == "pass":
        rec["checks"][0].update(
            result="pass",
            actual="Invalid JSON rejected without starting a run. Corrected report matched.",
            evidence=rec["observations"][4]["evidence"] + refs,
        )


def browse(path, rec, binary, chromium, attach, runner):
    from playwright.sync_api import Error, sync_playwright

    # Never silently replay an interrupted attempt.
    name = "qa-" + runner.removesuffix("-browser") + "-" + secrets.token_hex(10)
    with (path / (runner + ".started")).open("x") as marker:
        marker.write(name)
    rec["performed_by"] = "qa-suite." + runner
    console = []
    page = None
    meta = {
        "scope": rec["scope"],
        "revision": LOCK["revision"],
        "case": rec["test_id"],
        "fixture": name,
    }

    def capture(full_page=True):
        return attach(
            path,
            page.screenshot(
                full_page=full_page, mask=[page.locator("input[type=password], #token")]
            ),
        )

    def record(step, ok, actual, extra=()):
        receipt = {
            **meta,
            "step": step,
            "observed": actual,
            "console_types": console,
            "timestamp": datetime.now(UTC).isoformat(),
            "viewport": page.viewport_size if page else None,
        }
        refs = [attach(path, encode(receipt)), *extra]
        if page:
            refs.append(
                capture(full_page=not (runner == "forge-browser" and step == 3))
            )
        result = "pending" if ok is None else ("pass" if ok else "fail")
        rec["observations"][step - 1].update(
            result=result, actual=json.dumps(actual), evidence=refs
        )
        if result == "fail" and not rec["defect"]:
            rec["defect"] = runner + "-" + refs[0][:12]
        if ok and runner == "forge-browser":
            forge_checks(rec, step, actual, refs)

    @contextmanager
    def open_page(env):
        nonlocal page
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                executable_path=str(chromium.resolve()), env=env
            )
            try:
                meta["chromium"] = browser.version
                page = browser.new_page(viewport=VIEWPORT, service_workers="block")
                page.set_default_timeout(15000)
                page.on(
                    "console",
                    lambda msg: (
                        console.append(msg.type) if len(console) < 100 else None
                    ),
                )
                yield page
            finally:
                browser.close()

    try:
        if runner == "forge-browser":
            with (
                tempfile.TemporaryDirectory(dir=path) as tmp,
                fixture(Path(tmp), binary.resolve(), name) as (url, token, env, query),
            ):
                meta.update(database=IMAGE, container=name)
                record(
                    1, True, {"database": "forgeqa", "work": 0, "runs": 0, "live": True}
                )
                with open_page(env) as current:
                    journey(current, url, token, query, record)
            cleanup = (
                "Stopped the isolated Forge process and PostgreSQL container " + name
            )
        elif runner == "router-browser":
            from router_check import router_checks, run_router

            # Router creates a Unix socket. A campaign directory can exceed its path limit.
            with tempfile.TemporaryDirectory(prefix="qa-router-", dir="/tmp") as tmp:
                env = {"HOME": tmp, "LANG": "C.UTF-8", "PATH": os.environ["PATH"]}
                with open_page(env) as current:
                    run_router(
                        Path(tmp), binary.resolve(), env, current, record, capture
                    )
            router_checks(rec)
            cleanup = "Stopped the local Router and both fixture endpoints and removed temporary routes."
        else:
            raise ValueError("Unsupported runner")
        rec["checks"][-1].update(
            result="pass",
            actual=cleanup,
            evidence=[attach(path, encode({**meta, "cleanup": cleanup}))],
        )
    except (
        OSError,
        RuntimeError,
        subprocess.SubprocessError,
        Error,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        # Never store raw provider output, browser diagnostics or credentials.
        done = sum(row["result"] != "pending" for row in rec["observations"])
        rec["blocker"] = (
            f"{type(exc).__name__} after {done} observations of {rec['test_id']}. Check the local fixture and cleanup before starting a fresh campaign."
        )
    return rec
