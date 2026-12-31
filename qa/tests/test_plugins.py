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
        for plugin in ("qa-suite", "qa-advisor", "qa-visual"):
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
