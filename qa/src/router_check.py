"""Run UI-ACCEPT-12 with an isolated owner, inference client and two loopback models."""

import json
import secrets
import signal
import socket
import subprocess
import time
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from browser_check import command
from suite import digest

HOST = "127.0.0.1"
ALIAS = "qa-chat"
PHONE = {"width": 390, "height": 740}


@contextmanager
def endpoint(letter):
    """A real HTTP backend. Only the provider response is synthetic."""
    model = "qa-model-" + letter

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body):
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if not server.online:
                self.reply(503, {})
            elif self.path == "/v1/models":
                self.reply(200, {"data": [{"id": model}]})
            elif self.path == "/health":
                self.reply(200, {})
            else:
                self.reply(404, {})

        def do_POST(self):
            size = int(self.headers.get("Content-Length", "0"))
            if self.path != "/v1/chat/completions" or not 0 < size <= 4096:
                return self.reply(400, {})
            data = json.loads(self.rfile.read(size))
            if data.get("model") != model:
                return self.reply(400, {})
            if not server.online:
                return self.reply(503, {"error": {"message": "Fixture paused"}})
            self.reply(
                200,
                {
                    "id": "chatcmpl-qa",
                    "object": "chat.completion",
                    "created": 1,
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {"role": "assistant", "content": server.marker},
                        }
                    ],
                    "usage": {
                        "prompt_tokens": 8,
                        "completion_tokens": 1,
                        "total_tokens": 9,
                    },
                },
            )

    with ThreadingHTTPServer((HOST, 0), Handler) as server:
        server.online = True
        server.model = model
        server.marker = "fixture-" + letter
        server.url = f"http://{HOST}:{server.server_port}"
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def request(port, client, alias=ALIAS):
    conn = HTTPConnection(HOST, port, timeout=10)
    try:
        conn.request(
            "POST",
            "/v1/chat/completions",
            json.dumps(
                {
                    "model": alias,
                    "max_tokens": 16,
                    "messages": [{"role": "user", "content": "Say hello."}],
                }
            ),
            {"Content-Type": "application/json", "Authorization": "Bearer " + client},
        )
        response = conn.getresponse()
        data = json.loads(response.read(65536))
        result = {
            "alias": alias,
            "http": response.status,
            "trace": response.getheader("x-request-id"),
        }
        if response.status == 200:
            content = data["choices"][0]["message"]["content"]
            result["marker"] = (
                content if content in ("fixture-a", "fixture-b") else "unexpected"
            )
        else:
            error = data.get("error")
            category = error.get("type") if isinstance(error, dict) else None
            result["category"] = (
                category
                if category
                in {
                    "invalid_request_error",
                    "server_error",
                    "service_unavailable",
                    "permission_error",
                }
                else "unclassified"
            )
        return result
    except HTTPException as exc:
        raise RuntimeError("Router HTTP response unavailable") from exc
    finally:
        conn.close()


def ports():
    with socket.socket() as first, socket.socket() as second:
        first.bind((HOST, 0))
        second.bind((HOST, 0))
        return first.getsockname()[1], second.getsockname()[1]


@contextmanager
def router(binary, state, env, dashboard):
    command(binary, "--check-config", state / "config.yaml", env=env)
    with subprocess.Popen(
        [binary, "./config.yaml"],
        cwd=state,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env={
            **env,
            "SOULSTEADS_ROUTER_DASHBOARD_PORT": str(dashboard),
            "SOULSTEADS_ROUTER_DASHBOARD_STATE_DIR": str(state / "dashboard"),
            "SOULSTEADS_ROUTER_FIRST_ENDPOINT": "1",
        },
    ) as child:
        try:
            for _ in range(100):
                if child.poll() is not None:
                    raise RuntimeError("Router exited")
                try:
                    with socket.create_connection((HOST, dashboard), timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError("Router startup")
            yield
        finally:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                raise


def section(page, view):
    link = page.locator(f'#operator-nav a[data-view="{view}"]')
    if not link.is_visible():
        page.get_by_role("button", name="Sections", exact=True).press("Enter")
    link.press("Enter")
    page.locator(
        f'#operator-nav a[data-view="{view}"][aria-current="location"]'
    ).wait_for(state="attached")


def sign_in(page, origin, password, setup=None):
    page.goto(origin + "/dashboard")
    if setup:
        page.fill("#setup-code", setup.read_text().strip())
    page.wait_for_selector("#operator-fields:enabled")
    if page.is_visible("#operator-method"):
        page.select_option("#operator-method", "password")
    page.fill("#username", "qa-owner")
    page.fill("#password", password)
    page.click("#operator-submit")
    page.wait_for_selector(
        "#operator-nav a[data-view=endpoints]:not([hidden])", state="attached"
    )
    section(page, "endpoints")
    page.wait_for_selector("#first-endpoint-url")


def sign_out(page):
    page.click("#signout-button")
    page.wait_for_selector("#operator-submit")


def save(page, backend, edit=False):
    if edit:
        page.get_by_role("button", name="Edit " + ALIAS, exact=True).click()
    page.fill("#first-endpoint-url", backend.url)
    page.click("#first-endpoint-discover")
    page.select_option("#first-endpoint-model", backend.model)
    page.fill("#first-endpoint-context", "8192")
    if not edit:
        page.fill("#first-endpoint-alias", ALIAS)
        if page.is_visible("#first-endpoint-first-auto"):
            page.uncheck("#first-endpoint-first-auto")
    page.click("#first-endpoint-submit")
    page.locator("#first-endpoint-list .endpoint-row").filter(
        has_text=backend.model
    ).wait_for()
    page.locator("#first-endpoint-activation").filter(
        has_text="restart required"
    ).wait_for()


def route_status(page, backend, state):
    section(page, "routes")
    card = page.locator(f'#routes article[data-state="{state}"]').filter(
        has_text=backend.model
    )
    # A fresh Router polls each backend every 60s. The dashboard polls status every 5s.
    card.wait_for(timeout=85000)
    return {
        "model": backend.model,
        "state": card.get_attribute("data-state"),
        "health": card.locator(".badge").inner_text(),
    }


def run_router(root, binary, env, page, record, capture):
    api, dashboard = ports()
    origin = f"http://{HOST}:{dashboard}"
    state = root / "state"
    command(binary, "setup", "init", state, "--port", str(api), env=env)
    client = (state / "client.key").read_text().strip()
    password = secrets.token_urlsafe(24)
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith(origin + "/")
            else route.abort()
        ),
    )

    def serving(backend):
        health = route_status(page, backend, "eligible")
        reply = request(api, client)
        return {**health, **reply}

    with endpoint("a") as a, endpoint("b") as b:
        with router(binary, state, env, dashboard):
            sign_in(page, origin, password, state / "dashboard/setup-code")
            empty = page.get_by_text("No saved endpoints yet.", exact=True).is_visible()
            help_text = page.inner_text("#first-endpoint-local-help")
            record(
                1,
                empty and "Local discovery" in help_text,
                {"empty": empty, "instructions": help_text},
            )
            save(page, a)
            saved = capture()
            sign_out(page)

        with router(binary, state, env, dashboard):
            sign_in(page, origin, password)
            listed = (
                page.locator("#first-endpoint-list .endpoint-row")
                .filter(has_text=ALIAS)
                .inner_text()
            )
            health = route_status(page, a, "eligible")
            # The snapshot guidance lives inside a collapsed disclosure.
            help_button = page.get_by_text("How to read these results", exact=True)
            help_button.click()
            page.wait_for_selector("#route-triage-note")
            hint = page.inner_text("#route-triage-note")
            record(
                2,
                None
                if a.model in listed and "snapshot" in hint and a.url in listed
                else False,
                {
                    "qualification": "partial: saved policy and live alias binding not witnessed",
                    "saved_alias": ALIAS,
                    "route_matches": a.model in listed and a.url in listed,
                    "guidance": hint,
                    **health,
                },
                [saved],
            )
            help_button.click()
            first = serving(a)
            section(page, "endpoints")
            save(page, b, edit=True)
            before_restart = request(api, client)
            sign_out(page)

        config = state / "config.yaml"
        with router(binary, state, env, dashboard):
            sign_in(page, origin, password)
            second = serving(b)
            record(
                3,
                None
                if (
                    first.get("marker") == before_restart.get("marker") == a.marker
                    and second.get("marker") == b.marker
                    and bool(first["trace"] and second["trace"])
                )
                else False,
                {
                    "qualification": "partial: policy and alias-to-route association not verified",
                    "edit": "Updated the local alias in Model endpoints and restarted Router",
                    "first": first,
                    "pending_restart": before_restart,
                    "after_restart": second,
                },
            )
            section(page, "endpoints")
            before = digest(config.read_bytes())
            page.get_by_role("button", name="Edit " + ALIAS, exact=True).click()
            page.fill("#first-endpoint-url", a.url)
            for view in ("overview", "routes", "routing", "aliases", "endpoints"):
                section(page, view)
            retained = page.input_value("#first-endpoint-url") == a.url
            page.click("#first-endpoint-cancel-edit")
            unchanged = before == digest(config.read_bytes())
            after_cancel = request(api, client)
            record(
                4,
                retained and unchanged and after_cancel.get("marker") == b.marker,
                {
                    "draft_retained": retained,
                    "policy_unchanged": unchanged,
                    "after_cancel": after_cancel,
                },
            )
            invalid = request(api, client, "not-configured")
            b.online = False
            try:
                offline = route_status(page, b, "unavailable")
                rejected = request(api, client)
                evidence = capture()
            finally:
                b.online = True
            restored = serving(b)
            record(
                5,
                None
                if (
                    invalid["http"] in (400, 403, 404)
                    and invalid["category"] != "unclassified"
                    and rejected["http"] in (502, 503)
                    and rejected["category"] != "unclassified"
                    and restored.get("marker") == b.marker
                )
                else False,
                {
                    "qualification": "partial: attempted external fallback not independently excluded",
                    "unknown_alias": invalid,
                    "paused": offline,
                    "request": rejected,
                    "restored": restored,
                },
                [evidence],
            )
            page.reload()
            page.set_viewport_size(PHONE)
            section(page, "endpoints")
            page.wait_for_selector("#first-endpoint-client")
            separate = "client.key" in page.inner_text("#first-endpoint-client")
            compact = route_status(page, b, "eligible")
            fits = page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            phone = capture()
            sign_out(page)
            still_active = request(api, client)
            record(
                6,
                None
                if fits and separate and still_active.get("marker") == b.marker
                else False,
                {
                    "qualification": "partial: old dashboard session invalidation not verified",
                    "mobile": compact,
                    "viewport": PHONE,
                    "keyboard": True,
                    "fits": fits,
                    "client_key_guidance": separate,
                    "login_form_observed_after_sign_out": True,
                    "client_after_sign_out": still_active,
                },
                [phone],
            )


def router_checks(rec):
    """Promote only criteria supported by the recorded functional observations.

    A correct inference marker alone cannot prove the saved policy/alias binding,
    editable-build labeling, session invalidation, or visual clarity.
    """

    def observation(step):
        row = rec["observations"][step - 1]
        if row["result"] != "pass" or not row["evidence"]:
            return None
        try:
            actual = json.loads(row["actual"])
        except (TypeError, ValueError):
            return None
        return actual if isinstance(actual, dict) else None

    def field(actual, name):
        value = actual.get(name)
        return value if isinstance(value, dict) else {}

    def pass_check(index, steps):
        check = rec["checks"][index]
        if check["result"] == "pending":
            rows = [rec["observations"][step - 1] for step in steps]
            check.update(
                result="pass",
                actual=json.dumps([json.loads(row["actual"]) for row in rows]),
                evidence=[ref for row in rows for ref in row["evidence"]],
            )

    recovery = observation(5)
    if recovery is None:
        return
    unknown = field(recovery, "unknown_alias")
    paused = field(recovery, "paused")
    rejected = field(recovery, "request")
    restored = field(recovery, "restored")
    categories = (
        "invalid_request_error",
        "server_error",
        "service_unavailable",
        "permission_error",
    )
    if not (
        unknown.get("http") in (400, 403, 404)
        and unknown.get("category") in categories
        and paused.get("state") == "unavailable"
        and isinstance(paused.get("health"), str)
        and bool(paused["health"].strip())
        and rejected.get("http") in (502, 503)
        and rejected.get("category") in categories
        and restored.get("http") == 200
        and restored.get("state") == "eligible"
        and restored.get("marker") == "fixture-b"
    ):
        return
    # The observed outage/recovery does not independently establish absence
    # of attempted outbound fallback. Criterion 0 remains pending until the
    # fixture's isolation and complete route set have been independently reviewed.

    cancel = observation(4)
    if cancel is not None:
        after = field(cancel, "after_cancel")
        if (
            cancel.get("draft_retained") is True
            and cancel.get("policy_unchanged") is True
            and after.get("http") == 200
            and after.get("marker") == "fixture-b"
        ):
            pass_check(3, (4, 5))

    # Criteria 1 and 2 require editable/read-only/build labels and verified
    # alias-to-route and policy association. Leave them and the subjective
    # checks pending.
