"""Offline checks against the exact executable installed by Forge."""

import hashlib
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
PACKAGE = HERE / "package"
QA = PACKAGE / "qa"
sys.path.insert(0, str(QA))
import coordinator as qa
import evidence
import worker

STATIC = "HARNESS-RUN-01"


class Campaign(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        change = patch.object(qa, "ROOT", self.root)
        change.start()
        self.addCleanup(change.stop)
        self.folder = self.root / "test"
        qa.queue("test", "first")
        self.scope = {
            "run_id": "test",
            "fixture_id": "disposable",
            "baseline": "synthetic",
            "builds": dict.fromkeys(
                ["manager", "messaging", "workboard", "agent-runtime"], "fixture"
            ),
            "roles": {"owner": "a", "worker": "b", "reviewer": "c"},
            "lane": "private-https",
            "device": "physical-phone",
        }
        fixture = self.root / "fixture"
        fixture.write_text("unit test only")
        self.digest = evidence.attach(self.folder, fixture)

    def packet(self, tid=STATIC):
        packet = evidence.template(self.folder, tid, self.scope)
        for receipt in packet["receipts"]:
            receipt.update(
                status="approved" if receipt["kind"] == "human-gate" else "pass",
                reviewed_by="approver",
                evidence=[self.digest],
            )
        result = packet["result"]
        result.update(
            executed_by="executor",
            reviewed_by="reviewer",
            cleanup="complete",
            result="pass",
            evidence=[self.digest],
        )
        for criterion in result["criteria"]:
            criterion["result"] = "pass"
        return packet

    def test_package_matches_sources(self):
        for resource in qa.read(PACKAGE / "manifest.json")["resource_declarations"]:
            content = (PACKAGE / resource["path"]).read_bytes()
            self.assertEqual(
                resource["digest"], "sha256:" + hashlib.sha256(content).hexdigest()
            )
        with zipfile.ZipFile(QA) as archive:
            for file in (HERE / "src").glob("*.py"):
                self.assertEqual(archive.read(file.name), file.read_bytes())
            self.assertEqual(archive.read("location.py"), b"STATE = None")
        self.assertEqual(qa.PLAN["lock"], qa.read(HERE / "plan.lock.json"))
        self.assertEqual(
            qa.read(PACKAGE / "workflow.json"), qa.read(HERE / "workflow.json")
        )
        self.assertFalse(qa.read(PACKAGE / "workflow.json")["enabled"])

    def test_protocol_and_replay(self):
        def call(**data):
            return subprocess.run(
                [QA],
                env={"HOME": str(self.root), "PATH": os.environ["PATH"]},
                input=json.dumps(
                    {
                        "api_version": 2,
                        "operation": "execute",
                        "context": {"run_id": "r"},
                        "input": data,
                    }
                ),
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(
            json.loads(call(action="inventory").stdout)["output"]["human_gates"], 159
        )
        self.assertEqual(
            json.loads(call(action="campaign", campaign="local").stdout)["output"][
                "cases"
            ]["blocked"],
            235,
        )
        self.assertNotEqual(call(action="campaign", campaign="../bad").returncode, 0)
        self.assertNotEqual(
            call(action="campaign", campaign="local", script="x").returncode, 0
        )
        qa.queue("test", "second")
        self.assertEqual(qa.read(self.folder / "request.json")["forge_run"], "first")

    def test_review_and_evidence(self):
        packet = self.packet()
        packet["result"]["reviewed_by"] = " EXECUTOR "
        self.assertEqual(evidence.record(self.folder, packet)["status"], "blocked")
        packet = self.packet()
        packet["result"]["criteria"].pop()
        self.assertEqual(evidence.record(self.folder, packet)["status"], "blocked")
        packet = self.packet()
        self.assertEqual(evidence.record(self.folder, packet)["status"], "pass")
        packet["result"]["result"] = "fail"
        with self.assertRaises(ValueError):
            evidence.record(self.folder, packet)
        (self.folder / "proof" / self.digest).write_text("changed")
        self.assertEqual(qa.report("test", STATIC)["status"], "blocked")

    def test_gate_role_lane_and_scope(self):
        tid = "UI-ACCEPT-18"
        packet = self.packet(tid)
        packet["receipts"][0]["scope"] = {**self.scope, "run_id": "other"}
        with self.assertRaises(ValueError):
            evidence.record(self.folder, packet)
        for key, value in [
            ("device", "emulator"),
            ("roles", {"owner": "a"}),
            ("lane", "local"),
        ]:
            packet = self.packet(tid)
            original = self.scope[key]
            self.scope[key] = value
            self.assertEqual(qa.evaluate(self.folder, qa.CASES[tid], {})[0], "blocked")
            qa.write(self.folder / "cases" / (tid + ".json"), packet)
            self.assertEqual(qa.report("test", tid)["status"], "blocked")
            self.scope[key] = original
        packet = self.packet(tid)
        for receipt in packet["receipts"]:
            if receipt["kind"] in {"human-gate", "fixture"}:
                receipt["status"] = "waived"
        qa.write(self.folder / "cases" / (tid + ".json"), packet)
        self.assertEqual(qa.report("test", tid)["status"], "blocked")
        with self.assertRaises(ValueError):
            evidence.dispatch(self.folder, self.root / (tid + ".py"), self.root, 1)

    def test_failure_and_dependency(self):
        tid = "HARNESS-RUN-02"
        self.assertIn(STATIC, qa.CASES[tid]["depends_on"])
        self.assertEqual(
            evidence.record(self.folder, self.packet(tid))["status"], "blocked"
        )
        failed = self.packet()
        failed["result"]["criteria"][0]["result"] = "fail"
        evidence.record(self.folder, failed)
        self.assertEqual(qa.report("test")["verdict"], "fail")
        self.assertEqual(qa.report("test", tid)["status"], "blocked")
        waived = self.packet(tid)
        for receipt in waived["receipts"]:
            if receipt["kind"] == "ordering-result":
                receipt["status"] = "waived"
        self.assertEqual(evidence.record(self.folder, waived)["status"], "pass")
        self.assertEqual(qa.report("test")["verdict"], "fail")

    def test_adapter_cannot_self_approve_or_replay(self):
        script = self.root / (STATIC + ".py")
        script.write_text(
            'import os,json\nassert "FORGE_TOKEN" not in os.environ\nprint(json.dumps({"criteria":["pass"]*3}))'
        )
        packet = self.packet()
        del packet["result"]
        evidence.record(self.folder, packet)
        with patch.dict(os.environ, FORGE_TOKEN="fixture"):
            path = Path(evidence.dispatch(self.folder, script, self.root, 10))
        self.assertEqual(qa.report("test", STATIC)["status"], "blocked")
        self.assertEqual(qa.read(path)["result"]["reviewed_by"], "")
        with self.assertRaisesRegex(ValueError, "readiness"):
            evidence.dispatch(self.folder, script, self.root, 10)

    def test_all_cases_require_full_source_inventory(self):
        evidence.export(self.folder, self.root / "export", self.scope)
        index = qa.read(self.root / "export/index.json")
        self.assertEqual([case["test_id"] for case in index], list(qa.ORDER))
        for tid in qa.ORDER:
            qa.write(self.folder / "cases" / (tid + ".json"), self.packet(tid))
        self.assertEqual(qa.report("test")["cases"]["pass"], 235)
        self.assertEqual(qa.report("test")["verdict"], "blocked")
        pins = dict.fromkeys(qa.PROJECTS, "1" * 40)
        targets = {
            "projects": pins,
            "quick": False,
            "root": str(self.root),
            "revision": qa.REV,
        }
        source = {
            "projects": {
                name: {"revision": rev, "status": "pass"} for name, rev in pins.items()
            },
            "quick": False,
            "status": "pass",
        }
        qa.write(self.folder / "targets.json", targets)
        qa.write(self.folder / "source.json", source)
        self.assertEqual(qa.report("test")["verdict"], "pass")
        source["quick"] = True
        qa.write(self.folder / "source.json", source)
        self.assertEqual(qa.report("test")["verdict"], "blocked")
        source["quick"] = False
        source["projects"].pop("soulsteads")
        qa.write(self.folder / "source.json", source)
        self.assertEqual(qa.report("test")["verdict"], "blocked")

    def test_worker_isolates_and_resumes(self):
        repo = self.root / "soulsteads"
        repo.mkdir()
        (repo / "validate.sh").write_text(
            'test "$#" = 0 && test "$TMPDIR/.." -ef "'
            + str(self.root)
            + '" && test -z "${FORGE_TOKEN:-}" && touch generated'
        )
        for args in [
            ["init", "-q"],
            ["add", "validate.sh"],
            [
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-qm",
                "Fixture",
            ],
        ]:
            subprocess.run(["git", *args], cwd=repo, check=True)
        worker.pin(self.folder, self.root, [], False)
        with patch.dict(os.environ, FORGE_TOKEN="fixture"), patch("builtins.print"):
            worker.worker(self.folder, 10)
        self.assertFalse((repo / "generated").exists())
        source = qa.read(self.folder / "source.json")
        self.assertEqual(source["projects"]["soulsteads"]["status"], "pass")
        self.assertEqual(source["status"], "blocked")
        source["projects"]["soulsteads"]["status"] = "running"
        qa.write(self.folder / "source.json", source)
        with patch.object(worker, "run_project", side_effect=AssertionError):
            worker.worker(self.folder, 10)
        self.assertEqual(qa.report("test")["projects"]["soulsteads"], "blocked")
