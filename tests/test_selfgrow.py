"""TEST ONLY. Uses a signature-verifier stub and a fixture producer, without Seatbelt."""
import argparse
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
GROW = runpy.run_path(str(ROOT / "core/src/selfgrow.py"))


class FixtureLifecycle(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        (self.root / "evidence").mkdir()
        (self.root / "config").mkdir()
        (self.root / "tools/scripts").mkdir(parents=True)
        shutil.copy(ROOT / "config/selfgrow-map.json", self.root / "config")
        shutil.copy(ROOT / "tools/scripts/drbt", self.root / "tools/scripts")
        self.public = b"fixture owner public anchor"
        verifier = patch.dict(GROW["run"].__globals__, {"verify_signature": self.verify_signature})
        verifier.start()
        self.addCleanup(verifier.stop)
        self.probes = list(GROW["probe_archives"]())
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            archive.writestr("extension.vsixmanifest", (
                '<PackageManifest><Metadata><Identity Publisher="fixture" Id="original" Version="2.0"/>'
                '</Metadata><Installation><InstallationTarget Id="Original.Target"/></Installation>'
                '</PackageManifest>'
            ))
            archive.writestr("D:relative", "content")
        archive = stream.getvalue()
        self.expected = {
            "schema": "drbt.vsix-inventory/v1", "sha256": GROW["sha"](archive), "bytes": len(archive),
            "identity": {"publisher": "fixture", "name": "original", "version": "2.0"},
            "manifest_targets": ["Original.Target"], "duplicate_paths": [], "unsafe_paths": ["D:relative"],
        }
        self.artifact = self.root / "synthetic.vsix"
        self.artifact.write_bytes(archive)
        self.args = argparse.Namespace(request="vsix-inventory", artifact=self.artifact,
                                       artifact_sha256=GROW["sha"](archive), revoke=False,
                                       approval=None, offer_sha256=None)
        answers = {GROW["sha"](data): expected for data, expected in self.probes}
        answers[self.args.artifact_sha256] = self.expected
        self.candidate = ("import hashlib, json, sys\n"
                     f"answers = {answers!r}\n"
                     "print(json.dumps(answers[hashlib.sha256(sys.stdin.buffer.read()).hexdigest()]))\n")
        self.phases = []

    def registry(self):
        lineage_id = "drbt.integrity.vsix-distribution-inventory"
        return self.root / "evidence/selfgrow" / (GROW["sha"](lineage_id.encode()) + ".registry.json")

    def execute_fixture(self, folder, source, payload):
        phase = json.loads(self.registry().read_bytes())["state"] if self.registry().exists() else None
        self.phases.append((False, phase))
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".py") as program:
            program.write(source)
            program.flush()
            return subprocess.run([sys.executable, "-I", program.name], input=payload,
                                  capture_output=True, timeout=5, check=True).stdout

    def broker_fixture(self, folder, payload, digest):
        request = json.loads(payload)
        self.assertEqual(set(request), {"schema", "offer_sha256", "capability", "deliverable"})
        self.assertEqual(digest, GROW["sha"](b"fixture broker"))
        self.phases.append((True, None))
        return GROW["encode"]({
            "schema": "drbt.selfgrow.cli-broker-response/v1", "offer_sha256": request["offer_sha256"],
            "cli_id": "fixture-cli", "cli_sha256": "a" * 64, "candidate": self.candidate,
            "candidate_sha256": GROW["sha"](self.candidate.encode()),
        })

    def run_task(self):
        def provision(path, limit):
            return self.public if path == GROW["OWNER_KEY"] else b"fixture broker"
        return GROW["run"](self.root, self.args, self.execute_fixture, provision, self.broker_fixture)

    def verify_signature(self, directory, data, signature, key):
        if signature != GROW["sha"](key + data).encode():
            raise ValueError("APPROVAL_SIGNATURE_INVALID")
        return signature.decode("ascii")

    def sign(self, offer):
        path = Path(offer["offer_path"])
        self.args.approval = path.with_suffix(".json.sig")
        self.args.approval.write_text(GROW["sha"](self.public + path.read_bytes()))
        self.args.offer_sha256 = offer["offer_sha256"]

    def test_external_approval_registration_normal_reuse_and_revocation(self):
        offer = self.run_task()
        self.assertEqual(offer["status"], "APPROVAL_REQUIRED")
        self.assertTrue(offer["offer"]["approval_eligible"])
        self.assertFalse(self.registry().exists())
        self.assertEqual(self.phases, [])
        self.sign(offer)
        admitted = self.run_task()
        self.assertEqual(admitted["output"], self.expected)
        self.assertFalse(admitted["reused"])
        self.assertEqual(self.phases, [(True, None), (False, "CANDIDATE"), (False, "CANDIDATE"), (False, "VALIDATED")])
        with self.assertRaisesRegex(ValueError, "APPROVAL_ALREADY_USED"):
            self.run_task()
        self.args.offer_sha256 = self.args.approval = None
        with patch("time.time", return_value=offer["offer"]["expires_at"]):
            self.assertTrue(self.run_task()["reused"])
        self.assertEqual(len(list(self.registry().parent.glob("*.claimed"))), 1)
        self.assertEqual(sum(delegate for delegate, _ in self.phases), 1)
        self.args.revoke = True
        revocation = self.run_task()
        self.sign(revocation)
        with patch("time.time", return_value=revocation["offer"]["expires_at"]):
            with self.assertRaisesRegex(ValueError, "APPROVAL_EXPIRED"):
                self.run_task()
        self.assertEqual(self.run_task()["status"], "REVOKED")
        with self.assertRaisesRegex(ValueError, "REALIZATION_REVOKED"):
            self.run_task()
        self.args.revoke = False
        with self.assertRaisesRegex(ValueError, "REALIZATION_REVOKED"):
            self.run_task()

    def test_forged_signature_and_changed_artifact_do_not_delegate(self):
        offer = self.run_task()
        self.args.approval = self.root / "forged"
        self.args.approval.write_text("TEST ONLY invalid signature")
        self.args.offer_sha256 = offer["offer_sha256"]
        with self.assertRaisesRegex(ValueError, "APPROVAL_SIGNATURE_INVALID"):
            self.run_task()
        self.sign(offer)
        changed, _ = self.probes[1]
        self.artifact.write_bytes(changed)
        self.args.artifact_sha256 = GROW["sha"](changed)
        with self.assertRaisesRegex(ValueError, "OFFER_STATE_MISMATCH"):
            self.run_task()
        self.assertEqual(self.phases, [])

    def test_validation_failure_leaves_non_executable_candidate(self):
        self.candidate = "print(0)"
        self.sign(self.run_task())
        with self.assertRaisesRegex(ValueError, "REPORT_CONFORMANCE_FAILED"):
            self.run_task()
        self.assertEqual(json.loads(self.registry().read_bytes())["state"], "CANDIDATE")
        self.args.offer_sha256 = self.args.approval = None
        self.assertEqual(self.run_task()["status"], "APPROVAL_REQUIRED")
        self.assertEqual(self.phases, [(True, None), (False, "CANDIDATE")])

    def test_wrong_original_report_leaves_validated_and_incomplete(self):
        self.candidate = self.candidate.replace("'Original.Target'", "'Wrong.Target'")
        self.sign(self.run_task())
        with self.assertRaisesRegex(ValueError, "REPORT_CONFORMANCE_FAILED"):
            self.run_task()
        state = json.loads(self.registry().read_bytes())
        self.assertEqual(state["state"], "VALIDATED")
        self.assertNotIn("original_verification", state)
        self.assertEqual(state["provenance"]["offer_sha256"], self.args.offer_sha256)
        self.assertEqual(list(self.registry().parent.glob("*.receipt.json")), [])
        with self.assertRaisesRegex(ValueError, "APPROVAL_ALREADY_USED"):
            self.run_task()
        self.assertEqual(sum(broker for broker, _ in self.phases), 1)

    def test_expired_offer_cannot_be_reissued_with_same_digest(self):
        offer = self.run_task()
        self.sign(offer)
        with patch("time.time", return_value=offer["offer"]["expires_at"]):
            with self.assertRaisesRegex(ValueError, "APPROVAL_EXPIRED"):
                self.run_task()
            self.args.offer_sha256 = self.args.approval = None
            self.assertNotEqual(self.run_task()["offer_sha256"], offer["offer_sha256"])
        self.assertEqual(self.phases, [])

    def test_modified_scope_even_with_matching_digest_and_signature_is_refused(self):
        result = self.run_task()
        offer = result["offer"]
        offer["scope"]["effects"]["repository_source_writes"] = True
        data = GROW["encode"](offer)
        digest = GROW["sha"](data)
        path = self.registry().parent / (digest + ".offer.json")
        path.write_bytes(data)
        self.sign({"offer_path": path, "offer_sha256": digest})
        with self.assertRaisesRegex(ValueError, "OFFER_STATE_MISMATCH"):
            self.run_task()
        self.assertEqual(self.phases, [])

    def test_broker_failure_burns_approval_and_fresh_approval_recovers(self):
        offer = self.run_task()
        self.sign(offer)
        broker = self.broker_fixture
        self.broker_fixture = unittest.mock.Mock(side_effect=OSError("fixture interruption"))
        with self.assertRaises(OSError):
            self.run_task()
        self.assertFalse(self.registry().exists())
        self.broker_fixture = broker
        with self.assertRaisesRegex(ValueError, "APPROVAL_ALREADY_USED"):
            self.run_task()
        self.assertEqual(self.phases, [])
        self.args.offer_sha256 = self.args.approval = None
        fresh = self.run_task()
        self.assertNotEqual(fresh["offer_sha256"], offer["offer_sha256"])
        self.sign(fresh)
        self.assertEqual(self.run_task()["output"], self.expected)

    def test_oracle_rejects_each_false_semantic_field(self):
        archive, expected = self.probes[1]
        self.assertEqual(GROW["expected_report"](archive), expected)
        for field, value in {
            "identity": {**expected["identity"], "version": "9.9.9"},
            "manifest_targets": [], "duplicate_paths": [], "unsafe_paths": [],
        }.items():
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "REPORT_CONFORMANCE_FAILED"):
                GROW["valid_report"](archive, GROW["encode"]({**expected, field: value}))

    def test_registered_artifact_digest_drift_is_refused(self):
        self.sign(self.run_task())
        self.run_task()
        entry = json.loads(self.registry().read_bytes())
        entry["artifact"] += "\n# drift"
        self.registry().write_bytes(GROW["encode"](entry))
        self.args.offer_sha256 = self.args.approval = None
        with self.assertRaisesRegex(ValueError, "REALIZATION_INTEGRITY_MISMATCH"):
            self.run_task()


if __name__ == "__main__":
    unittest.main()
