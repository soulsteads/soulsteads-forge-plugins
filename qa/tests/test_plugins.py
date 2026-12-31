"""Test the same zipapps that Forge installs, without a network or product credentials."""

import argparse
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
PACK = HERE / "packages"
sys.path.insert(0, str(PACK / "qa-suite/qa-suite"))
from run_record import receipt_templates, skeleton

import operator_cli as cli
import suite
from profile_suite import prepare

try:
    from PIL import Image
except ImportError:
    Image = None


def invoke(plugin, body, **context):
    result = subprocess.run(
        [PACK / plugin / plugin],
        input=json.dumps(
            {
                "api_version": 2,
                "operation": "execute",
                "input": body,
                "context": context,
            }
        ),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(result.stdout)


class Packages(unittest.TestCase):
    def test_manifests_bind_executables_and_sources(self):
        for plugin in ("qa-suite", "qa-advisor", "qa-visual", "qa-review"):
            folder = PACK / plugin
            manifest = suite.read(folder / "manifest.json")
            self.assertFalse(suite.read(folder / "workflow.json")["enabled"])
            for resource in manifest["resource_declarations"]:
                self.assertEqual(
                    "sha256:" + suite.digest((folder / resource["path"]).read_bytes()),
                    resource["digest"],
                )
            with zipfile.ZipFile(folder / plugin) as archive:
                for name in archive.namelist():
                    source = HERE / "src" / name
                    if source.is_file():
                        self.assertEqual(source.read_bytes(), archive.read(name))
        self.assertEqual(suite.LOCK, suite.read(HERE / "plan.lock.json"))
        self.assertEqual(suite.RULES, suite.read(HERE / "execution.json"))

    def test_review_has_a_fixed_read_only_profile_and_bounded_inputs(self):
        flow = suite.read(PACK / "qa-review/workflow.json")["work"]["input"]
        task = flow["steps"][1]["action"]
        self.assertEqual(task["type"], "harness")
        self.assertEqual(task["input"]["profile"], "qa-reviewer")
        self.assertEqual(task["input"]["permissions"], "read-only")
        facts = {
            "case": "FORGE-01",
            "reproduction": ["Sign in"],
            "expected": "Overview",
            "actual": "Disconnected",
            "snapshot": "a" * 64,
            "evidence": ["b" * 64],
            "changed_files": [],
        }
        raw = json.dumps(facts)
        output = invoke("qa-review", {"facts": raw})["output"]
        self.assertEqual(output["fingerprint"], suite.digest(raw.encode()))
        self.assertEqual(output["defect"]["observed"], "Disconnected")
        self.assertNotIn("evidence", output["defect"])
        text = "A public source line"
        context = {"excerpt": text, "sha256": suite.digest(text.encode())}
        result = invoke(
            "qa-review", {"facts": json.dumps({**facts, "context": context})}
        )["output"]
        self.assertEqual(result["defect"]["source_or_log"], text)
        self.assertNotEqual(result["fingerprint"], output["fingerprint"])
        for invalid in (
            {"evidence": []},
            {"actual": "x" * 24001},
            {"command": "untrusted"},
            {"snapshot": "abc"},
            {"context": {**context, "excerpt": "edited"}},
            {"context": {"excerpt": "x" * 6001, "sha256": suite.digest(b"x" * 6001)}},
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                invoke("qa-review", {"facts": json.dumps({**facts, **invalid})})

    def test_advisor_is_a_prompt_only(self):
        result = invoke(
            "qa-advisor",
            {"mode": "diagnose", "facts": {"observed": "Fixture state changed"}},
        )
        self.assertEqual(set(result["output"]), {"prompt"})
        self.assertIn("unconfirmed", result["output"]["prompt"])
        with self.assertRaises(subprocess.CalledProcessError):
            invoke("qa-advisor", {"mode": "plan", "facts": {"x": "a" * 24001}})

    @unittest.skipUnless(Image, "Install Pillow to exercise screenshots")
    def test_compare_pixels_alpha_size_and_tampering(self):
        def compare(left, right, bad=False):
            refs = {}
            data = {}
            for label, im in (("baseline", left), ("actual", right)):
                buf = io.BytesIO()
                im.save(buf, "PNG")
                image = buf.getvalue()
                refs[label] = {
                    "plugin": "qa-visual",
                    "sha256": "bad" if bad else hashlib.sha256(image).hexdigest(),
                    "width": im.width,
                    "height": im.height,
                }
                data[label] = base64.b64encode(image).decode()
            return invoke("qa-visual", {"forge_images": refs}, image_data=data)

        baseline = Image.new("RGBA", (6, 8), "white")
        self.assertEqual(
            compare(baseline, baseline)["output"]["comparison"], "identical"
        )
        actual = baseline.copy()
        actual.putpixel((2, 3), (255, 255, 255, 0))
        changed = compare(baseline, actual)
        self.assertEqual(changed["output"]["bounds"], [2, 3, 3, 4])
        self.assertEqual(changed["output"]["changed_pixels"], 1)
        data = base64.b64decode(changed["image_artifacts"]["difference"])
        with Image.open(io.BytesIO(data)) as mask:
            self.assertEqual(mask.getpixel((2, 3)), 255)
        self.assertEqual(
            compare(baseline, baseline.resize((5, 5)))["output"]["comparison"],
            "size-changed",
        )
        with self.assertRaises(subprocess.CalledProcessError):
            compare(baseline, baseline, True)


class Campaign(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "campaign"
        self.path.mkdir()
        for sub in ("records", "proof", "snapshots"):
            (self.path / sub).mkdir()
        self.profile = {
            "revision": suite.LOCK["revision"],
            "products": {
                "soulsteads": {"revision": "a" * 40, "cases": list(suite.CASES)}
            },
            "changed": [],
            "impacted": [],
            "build_declarations": {},
        }
        suite.create_prepared_profile(self.path, self.profile)
        self.ref = cli.attach(self.path, b"offline fixture only")

    def record(self, key="HARNESS-RUN-01", variant=None):
        case = suite.CASES[key]
        rec = skeleton(case, variant)
        rec["scope"].update(
            run_id="campaign",
            fixture_id="test",
            lane="local",
            device="cli",
            baseline="synthetic",
            roles={"operator": "worker"},
            builds={"plan": suite.LOCK["revision"]}
            if key == "HARNESS-RUN-01"
            else {"suite": "a" * 40},
        )
        rec["receipts"] = receipt_templates(rec, case)
        for receipt in rec["receipts"]:
            receipt.update(reviewed_by="checker", evidence=[self.ref], status="pass")
        for row in rec["observations"] + rec["checks"]:
            row.update(
                result="pass", evidence=[self.ref], actual="Measured fixture result"
            )
        rec.update(performed_by="worker", reviewed_by="reviewer")
        return rec

    def assess(self, *records):
        return suite.assess(
            self.path,
            {
                "revision": suite.LOCK["revision"],
                "campaign": "campaign",
                "profile": suite.digest(suite.encode(self.profile)),
                "changed": self.profile["changed"],
                "impacted": self.profile["impacted"],
                "records": list(records),
            },
        )

    def test_incomplete_scope_and_duplicate_variant(self):
        self.assertEqual(len(suite.CASES), 313)
        self.assertEqual(
            sum(len(x["observations"]) for x in suite.CASES.values()), 1651
        )
        self.assertEqual(self.assess()["unreported"], 506)
        rec = self.record()
        report = self.assess(rec)
        self.assertEqual(report["counts"]["pass"], 1)
        self.assertEqual(report["verdict"], "blocked")
        with self.assertRaises(ValueError):
            self.assess(rec, rec)
        rec["scope"]["run_id"] = "elsewhere"
        with self.assertRaises(ValueError):
            self.assess(rec)

    def test_gate_variant_and_order(self):
        with self.assertRaises(ValueError):
            self.assess(self.record("BOARD-01"))
        with self.assertRaises(ValueError):
            self.assess(self.record("CONTRACT-02"))
        tid = next(k for k, c in suite.CASES.items() if c["variants"])
        with self.assertRaises(ValueError):
            self.record(tid, "invalid-variant")

    def test_evidence_and_review_integrity(self):
        rec = self.record()
        rec["reviewed_by"] = "Worker"
        with self.assertRaises(ValueError):
            self.assess(rec)
        rec = self.record()
        rec["observations"][0]["expected"] = "edited expectation"
        with self.assertRaises(ValueError):
            self.assess(rec)
        (self.path / "proof" / self.ref).write_bytes(b"substitution")
        with self.assertRaises(ValueError):
            self.assess(self.record())

    def test_failed_observation_keeps_reproduction_and_wins_over_blocker(self):
        rec = self.record()
        rec["observations"][1].update(result="fail", actual="One extra concept")
        rec.update(defect="fixture-incident", blocker="No followup fixture")
        self.assertEqual(self.assess(rec)["verdict"], "fail")
        issue = next(cli.defects(rec))
        self.assertEqual(len(issue["reproduction"]), 2)
        self.assertEqual(issue["actual"], "One extra concept")
        self.assertEqual(issue["evidence"], [self.ref])

    def test_unqualified_execution_never_launches(self):
        args = argparse.Namespace(
            actual="a", baseline="b", plan_checkout="plan", home_checkout=None
        )
        with (
            patch.object(cli, "execute", side_effect=AssertionError),
            self.assertRaisesRegex(ValueError, "await independent qualification"),
        ):
            cli.check_ready(self.path, args)

    def test_prepared_profile_binding_and_asserted_review(self):
        rec = self.record()
        self.assertEqual(self.assess(rec)["review_status"], "asserted-only")
        rec["scope"]["builds"]["plan"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "prepared profile"):
            self.assess(rec)
        rec = self.record()
        with self.assertRaises(FileExistsError):
            suite.create_prepared_profile(self.path, self.profile)
        changed = {**self.profile, "changed": ["other"]}
        suite.write(self.path / "profile.json", changed)
        with self.assertRaisesRegex(ValueError, "Prepared profile digest changed"):
            self.assess(rec)
        with self.assertRaisesRegex(ValueError, "Prepared profile digest changed"):
            suite.verify(self.path, rec)
        # Recomputing a new batch digest from the modified profile cannot reassign
        # already prepared evidence to that altered campaign.
        forged = {
            "revision": suite.LOCK["revision"],
            "campaign": "campaign",
            "profile": suite.digest(suite.encode(changed)),
            "changed": changed["changed"],
            "impacted": changed["impacted"],
            "records": [rec],
        }
        with self.assertRaisesRegex(ValueError, "Prepared profile digest changed"):
            suite.assess(self.path, forged)

    def test_first_workflow_links_must_be_in_the_initial_viewport(self):
        from browser_check import initial_action

        view = {"width": 1280, "height": 720}
        create = {
            "count": 1,
            "label": "Create workflow",
            "href": "#/workflows?mode=new",
            "visible": True,
            "box": {"x": 20, "y": 30, "width": 140, "height": 40},
        }
        self.assertTrue(initial_action(create, view, "Create workflow", create["href"]))
        for action in (
            {**create, "label": "Create schedule"},
            {**create, "href": "#/schedules"},
            {**create, "count": 2},
            {**create, "visible": False},
            {**create, "box": {**create["box"], "y": 700}},
            {**create, "box": {**create["box"], "x": -1}},
            {**create, "box": {**create["box"], "width": 0}},
            {**create, "box": {**create["box"], "height": 0}},
            {**create, "box": None},
        ):
            self.assertFalse(
                initial_action(action, view, "Create workflow", create["href"])
            )
        imported = {**create, "label": "Import workflow", "href": "#/transfer"}
        self.assertTrue(initial_action(imported, view, "Import workflow", "#/transfer"))
        self.assertFalse(
            initial_action({**imported, "count": 0}, view, "Import workflow", "#/transfer")
        )

    def test_browser_flags_rejected_before_any_fixture_or_inventory(self):
        for forge, router, chrome in (
            ("binary", None, None), (None, None, "chromium"),
            ("binary", None, "chromium"), (None, "router", "chromium"),
            ("binary", "router", "chromium"),
        ):
            args = argparse.Namespace(
                actual=None, baseline=None, forge_browser=forge, router_browser=router, chromium=chrome,
                plan_checkout="read-only-plan", home_checkout=None,
            )
            with (
                patch("browser_check.browse", side_effect=AssertionError) as launch,
                patch.object(cli, "execute", side_effect=AssertionError) as inventory,
                self.assertRaisesRegex(ValueError, "await independent qualification"),
            ):
                cli.check_ready(self.path, args)
            launch.assert_not_called()
            inventory.assert_not_called()

    def test_review_preview_uses_pinned_evidence_and_never_dispatches(self):
        import handoff

        rec = self.record("FORGE-01")
        rec["observations"][2].update(result="fail", actual="Create schedule")
        rec["defect"] = "first-visit"
        batch = {
            "revision": suite.LOCK["revision"],
            "campaign": "campaign",
            "profile": suite.digest(suite.encode(self.profile)),
            "changed": self.profile["changed"],
            "impacted": self.profile["impacted"],
            "records": [rec],
        }
        key = suite.digest(suite.encode(batch))
        suite.write(self.path / "snapshots" / (key + ".json"), batch)
        # The offline review preview must not trust a mutable report or access Forge.
        (self.path / "reports").mkdir()
        suite.write(self.path / "reports" / (key + ".json"), {"defects": [{"actual": "edited"}]})
        with (
            patch.object(cli, "forge", side_effect=AssertionError) as forge,
            patch.object(cli, "workflow", side_effect=AssertionError) as workflow,
            patch.object(handoff, "file_bug", side_effect=AssertionError) as file,
        ):
            def call(**kwargs):
                defaults = {
                    "snapshot": key, "action": "review", "submit": False,
                    "defect_index": 0, "confirm": False, "project": "QA",
                    "actor": "reviewer", "context": None,
                }
                return handoff.handle(
                    self.path, argparse.Namespace(**{**defaults, **kwargs}),
                    cli.defects, forge, workflow,
                )

            preview = call()
            self.assertEqual(preview["preview"]["observed"], "Create schedule")
            self.assertNotIn("evidence", preview["preview"])
            context = cli.attach(self.path, b"redacted source excerpt")
            excerpt = call(context=context)
            self.assertEqual(excerpt["preview"]["source_or_log"], "redacted source excerpt")
            self.assertEqual(excerpt["observation"], preview["observation"])
            self.assertNotEqual(excerpt["fingerprint"], preview["fingerprint"])
            (self.path / "proof" / context).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                call(context=context)
            self.assertFalse(preview["submitted"])
            with self.assertRaises(ValueError):
                call(defect_index=-1)
            for flags in (
                {"submit": True},
                {"action": "file"},
                {"action": "file", "confirm": True},
            ):
                with self.assertRaisesRegex(ValueError, "await independent qualification"):
                    call(**flags)
            self.assertTrue(handoff.cites_observation({"observed_quote": "Create schedule"}, {"actual": "Create schedule"}))
            self.assertFalse(handoff.cites_observation({"observed_quote": "Expected workflow"}, {"actual": "Create schedule"}))
            self.assertFalse(handoff.cites_observation({"observed_quote": "...."}, {"actual": "Create schedule ...."}))
            (self.path / "proof" / self.ref).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                call()
        forge.assert_not_called()
        workflow.assert_not_called()
        file.assert_not_called()

    def test_router_checks_keep_human_review_and_failed_recovery_open(self):
        import router_check

        rec = self.record("UI-ACCEPT-12")
        for row in rec["observations"]:
            row["actual"] = json.dumps({"fixture": "measured result"})
        for row in rec["checks"]:
            row.update(result="pending", actual="", evidence=[])
        rec["observations"][4]["result"] = "fail"
        rec["defect"] = "failed-recovery"
        router_check.router_checks(rec)
        self.assertEqual([r["result"] for r in rec["checks"]], ["pending"] * 7)
        self.assertEqual(self.assess(rec)["verdict"], "fail")
        rec["observations"][4]["result"] = "pass"
        rec["defect"] = ""
        router_check.router_checks(rec)
        # Pass flags without the measured recovery receipt prove no criterion.
        self.assertEqual([r["result"] for r in rec["checks"]], ["pending"] * 7)

        rec["observations"][3]["actual"] = json.dumps(
            {
                "draft_retained": True,
                "policy_unchanged": True,
                "after_cancel": {"http": 200, "marker": "fixture-b"},
            }
        )
        rec["observations"][4]["actual"] = json.dumps(
            {
                "unknown_alias": {"http": 404, "category": "invalid_request_error"},
                "paused": {"state": "unavailable", "health": "Endpoint unavailable"},
                "request": {"http": 503, "category": "service_unavailable"},
                "restored": {"http": 200, "state": "eligible", "marker": "fixture-b"},
            }
        )
        # Correct marker with an unverified policy association remains pending.
        rec["observations"][2]["actual"] = json.dumps(
            {
                "first": {"marker": "fixture-a"},
                "after_restart": {"marker": "fixture-b"},
                "policy_association": "unexpected",
            }
        )
        # Partial recovery evidence cannot certify the whole criterion.
        rec["observations"][4]["result"] = "pending"
        router_check.router_checks(rec)
        self.assertEqual([r["result"] for r in rec["checks"]], ["pending"] * 7)
        # A full independently qualified recovery observation can support the
        # measured cancellation/recovery criterion, but not the other ones.
        rec["observations"][4]["result"] = "pass"
        actual = json.loads(rec["observations"][4]["actual"])
        actual["paused"]["health"] = ""
        rec["observations"][4]["actual"] = json.dumps(actual)
        router_check.router_checks(rec)
        self.assertEqual([r["result"] for r in rec["checks"]], ["pending"] * 7)
        actual["paused"]["health"] = "Endpoint unavailable"
        rec["observations"][4]["actual"] = json.dumps(actual)
        router_check.router_checks(rec)
        self.assertEqual(
            [r["result"] for r in rec["checks"]],
            ["pending", "pending", "pending", "pass", "pending", "pending", "pending"],
        )
        self.assertEqual(self.assess(rec)["counts"]["pending"], 1)

    def test_router_client_drops_unexpected_provider_content(self):
        import router_check

        with patch.object(router_check, "HTTPConnection") as http:
            response = http.return_value.getresponse.return_value
            response.status = 200
            response.getheader.return_value = "trace-id"
            response.read.return_value = (
                b'{"choices":[{"message":{"content":"private-text"}}]}'
            )
            result = router_check.request(12345, "fixture-only")
            http.assert_called_once_with("127.0.0.1", 12345, timeout=10)
            self.assertEqual(result["marker"], "unexpected")
            self.assertNotIn("private-text", str(result))
            response.status = 503
            response.read.return_value = (
                b'{"error":{"type":"unexpected-content","message":"provider error"}}'
            )
            result = router_check.request(12345, "fixture-only")
            self.assertEqual(result["category"], "unclassified")
            self.assertNotIn("provider error", str(result))
            self.assertEqual(http.return_value.close.call_count, 2)

    def test_private_report_escapes_text_and_rechecks_images(self):
        from report import export

        profile = self.profile
        (self.path / "reports").mkdir()
        rec = self.record("FORGE-01")
        png = cli.attach(
            self.path,
            base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
            ),
        )
        for row in rec["observations"][:2]:
            row.update(actual="visible <button> & example", evidence=[png])
        batch = {
            "revision": suite.LOCK["revision"],
            "campaign": "campaign",
            "records": [rec],
            "profile": suite.digest(suite.encode(profile)),
            "changed": profile["changed"],
            "impacted": profile["impacted"],
        }
        key = suite.digest(suite.encode(batch))
        suite.write(self.path / "snapshots" / (key + ".json"), batch)
        result = export(self.path, key)
        target = Path(result["report"])
        html = target.read_text()
        self.assertEqual(result["embedded_images"], 1)
        self.assertEqual(result["review_status"], "asserted-only")
        self.assertIn("Review status: asserted-only", html)
        self.assertEqual(html.count("data:image/png;base64,"), 1)
        self.assertIn("visible &lt;button&gt; &amp; example", html)
        self.assertNotIn("<button>", html)
        self.assertIn("1 of 506 variants submitted · 505 unreported", html)
        self.assertIn("0 checks pending", html)
        self.assertEqual(target.stat().st_mode & 0o077, 0)
        (self.path / "proof" / png).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            export(self.path, key)
        self.assertEqual(target.read_text(), html)
        (self.path / "proof" / png).write_bytes(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        ))
        suite.write(self.path / "profile.json", {**profile, "changed": ["tampered"]})
        with self.assertRaisesRegex(ValueError, "Prepared profile digest changed"):
            export(self.path, key)
        self.assertEqual(target.read_text(), html)

    def test_profile_tracks_commits_and_preserves_plan(self):
        repo = self.root / "soulsteads-agent-forge"
        repo.mkdir()

        def git(*args):
            subprocess.run(
                ["git", *args],
                cwd=repo,
                check=True,
                env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull},
            )

        git("init", "-q")
        previous = None
        for i in (1, 2):
            (repo / "README.md").write_text(f"## Features {i}\n--port")
            git("add", "README.md")
            git(
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-qm",
                "Fixture",
            )
            path = self.root / f"test-{i}"
            self.assertEqual(prepare(path, self.root, previous)["variants"], 506)
            previous = path
        profile = suite.read(path / "profile.json")
        self.assertIn("FORGE-01", profile["impacted"])
        item = profile["products"][repo.name]
        self.assertEqual(item["changed_files"], ["README.md"])
        self.assertEqual(item["options"], ["--port"])
        self.assertEqual(len(list((path / "templates").glob("*.json"))), 506)
