import concurrent.futures
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import urllib.error
import zipfile


ROOT = Path(__file__).resolve().parents[1]
CLI = runpy.run_path(str(ROOT / "tools/scripts/drbt"))
ENGINE = runpy.run_path(str(ROOT / "core/src/marketplace_release.py"))
PRINCIPAL = "abdf003f-7b81-4c36-ab6c-157806d05d19"
EXTENSION_ID = "95eb98c0-ec2e-4bd4-b400-3c04f40df2e3"


class MarketplaceRelease(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.state = self.root / "claims"
        self.state.mkdir(mode=0o700)
        self.args = SimpleNamespace(
            release_request=self.root / "request.json", artifact=self.root / "sample.vsix",
            channel="vs-marketplace", visibility="public", reconcile_only=False, dry_preflight=False,
        )
        self.request = {
            "schema": "drbt.immutable-release/v1", "operation_id": "approved-test-version",
            "publisher": "sample-org", "extension": "demo", "version": "2.0.0",
            "channel": self.args.channel, "visibility": self.args.visibility,
        }
        self.approval = {"operation": "create", "principal_id": PRINCIPAL}
        self.make_artifact()
        self.admit()
        self.listing = None
        self.public_version = "2.0.0"
        self.served = self.args.artifact.read_bytes()
        self.role_identity = PRINCIPAL
        self.writes = []
        self.ambiguous = False

    def make_artifact(self, xml_version="2.0.0"):
        with zipfile.ZipFile(self.args.artifact, "w") as archive:
            archive.writestr("extension/package.json", json.dumps({
                "publisher": "sample-org", "name": "demo", "version": "2.0.0"}))
            archive.writestr("extension.vsixmanifest",
                '<PackageManifest xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">'
                '<Metadata><Identity Publisher="sample-org" Id="demo" Version="' + xml_version +
                '"/><GalleryFlags>Public</GalleryFlags></Metadata></PackageManifest>')
        self.request["artifact_sha256"] = CLI["sha"](self.args.artifact.read_bytes())

    def admit(self):
        raw = CLI["encode"](self.request)
        self.args.release_request.write_bytes(raw)
        self.policy = {"state_dir": str(self.state), "approvals": {CLI["sha"](raw): self.approval}}

    def extension(self, version):
        return {"publisher": {"publisherName": "sample-org"}, "extensionName": "demo",
                "extensionId": EXTENSION_ID, "flags": "public, validated",
                "versions": [{"version": version}]}

    def transport(self, url, *, authorization=None, method="GET", body=None, query=None, package=False):
        if query is not None:
            self.assertIsNone(authorization)
            self.assertTrue(url.endswith("/_apis/public/gallery/extensionquery"))
            self.assertEqual(query["filters"][0]["criteria"][0]["value"], "sample-org.demo")
            return {"results": [{"extensions": [self.extension(self.public_version)]}]}
        if package:
            self.assertIsNone(authorization)
            self.assertTrue(url.endswith("/vsextensions/demo/2.0.0/vspackage"))
            return self.served
        self.assertEqual(authorization, "fixture")
        if body is not None:
            claims = list(self.state.glob("*.claim.json"))
            self.assertEqual(len(claims), 1)
            claim = json.loads(claims[0].read_bytes())
            self.assertEqual(claim["status"], "CLAIMED")
            self.assertEqual(claim["artifact_sha256"], CLI["sha"](body))
            self.writes.append((method, url))
            if self.ambiguous:
                raise TimeoutError()
            return 201 if method == "POST" else 200
        if url == ENGINE["PROFILE"]:
            return {"id": PRINCIPAL}
        if "/roleassignments/" in url:
            self.assertIn("/resources/sample-org?", url)
            return {"value": [{"identity": {"id": self.role_identity},
                               "role": {"name": "Contributor", "scope": "gallery.publisher"}}]}
        if self.listing is None:
            raise urllib.error.HTTPError(url, 404, "fixture missing", {}, None)
        return self.listing

    def invoke(self, connection=lambda _: "fixture"):
        record = {"submissions": 0}
        ENGINE["run"](self.args, self.policy, record, CLI["bounded_file"],
                      CLI["unique_json_object"], http=self.transport, connection=connection)
        return record

    def test_create_claim_and_public_verification(self):
        record = self.invoke()
        self.assertEqual(record["status"], "PUBLIC_PACKAGE_VERIFIED")
        self.assertEqual(self.writes, [("POST", ENGINE["GALLERY"] + "/extensions" + ENGINE["API"])])
        self.assertEqual(record["submissions"], 1)

    def test_approved_update_requires_higher_version(self):
        self.approval.update(operation="update", extension_id=EXTENSION_ID)
        self.listing = self.extension("2.0.0")
        with self.assertRaisesRegex(ENGINE["Refusal"], "UPDATE_REQUIRES_NEWER_VERSION"):
            self.invoke()
        self.listing = self.extension("1.9.0")
        self.assertEqual(self.invoke()["status"], "PUBLIC_PACKAGE_VERIFIED")
        self.assertEqual(self.writes, [("PUT", ENGINE["GALLERY"] +
                                       "/publishers/sample-org/extensions/demo" + ENGINE["API"])])

    def test_timeout_and_repeat_are_readback_only(self):
        self.ambiguous = True
        self.public_version = "1.9.0"
        self.assertEqual(self.invoke()["status"], "RECONCILE_ONLY")
        self.public_version = "2.0.0"
        repeat = self.invoke(connection=lambda _: self.fail("repeat opened a connection"))
        self.assertEqual(repeat["status"], "PUBLIC_PACKAGE_VERIFIED")
        self.assertEqual(repeat["submissions"], 0)
        self.assertEqual(len(self.writes), 1)

    def test_wrong_principal_or_existing_create_refuses(self):
        self.role_identity = EXTENSION_ID
        with self.assertRaisesRegex(ENGINE["Refusal"], "PUBLISHER_WRITE_ROLE_NOT_VERIFIED"):
            self.invoke()
        self.role_identity = PRINCIPAL
        self.listing = self.extension("1.9.0")
        with self.assertRaisesRegex(ENGINE["Refusal"], "EXTENSION_ALREADY_EXISTS"):
            self.invoke()
        self.assertEqual(list(self.state.iterdir()), [])

    def test_modified_request_and_cross_manifest_mismatch_refuse(self):
        with self.args.release_request.open("ab") as stream:
            stream.write(b" ")
        with self.assertRaisesRegex(ENGINE["Refusal"], "IMMUTABLE_REQUEST_NOT_ADMITTED"):
            self.invoke()
        self.make_artifact(xml_version="1.0.0")
        self.admit()
        with self.assertRaisesRegex(ENGINE["Refusal"], "VSIX_MANIFEST_IDENTITY_MISMATCH"):
            self.invoke()

    def test_readback_digest_mismatch_remains_unverified(self):
        self.served = b"other bytes"
        self.args.reconcile_only = True
        record = self.invoke(connection=lambda _: self.fail("reconcile opened a connection"))
        self.assertEqual(record["reason"], "PUBLIC_PACKAGE_DIGEST_MISMATCH")
        self.assertEqual(self.writes, [])

    def test_connected_readiness_only_reads_live_authority_and_destination(self):
        self.args.connected_readiness = True
        with patch.object(self, "transport", wraps=self.transport) as http:
            record = self.invoke()
        self.assertEqual(record["status"], "CONNECTED_READINESS_PASSED")
        self.assertTrue(record["publisher_write_verified"])
        self.assertEqual(record["submissions"], 0)
        self.assertEqual(len(http.call_args_list), 3)
        self.assertEqual(http.call_args_list[0].args[0], ENGINE["PROFILE"])
        self.assertIn("/roleassignments/", http.call_args_list[1].args[0])
        self.assertIn("/publishers/sample-org/extensions/demo?", http.call_args_list[2].args[0])
        for call in http.call_args_list:
            self.assertEqual(call.kwargs, {"authorization": "fixture"})
        self.assertEqual(list(self.state.iterdir()), [])
        self.assertEqual(self.writes, [])

    def test_connected_readiness_refuses_invalid_destination_and_existing_claim(self):
        self.args.connected_readiness = True
        self.approval.update(operation="update", extension_id=EXTENSION_ID)
        self.listing = self.extension("2.0.0")
        with self.assertRaisesRegex(ENGINE["Refusal"], "UPDATE_REQUIRES_NEWER_VERSION"):
            self.invoke()
        self.listing = self.extension("1.9.0")
        claim = self.state / (CLI["sha"](b"sample-org.demo@2.0.0") + ".claim.json")
        claim.write_bytes(b"existing claim")
        with self.assertRaisesRegex(ENGINE["Refusal"], "RELEASE_ALREADY_CLAIMED"):
            self.invoke()
        self.assertEqual(claim.read_bytes(), b"existing claim")
        self.assertEqual(self.writes, [])

    def test_dry_preflight_is_local_even_with_existing_claim(self):
        self.args.dry_preflight = True
        claim = self.state / (CLI["sha"](b"sample-org.demo@2.0.0") + ".claim.json")
        claim.touch()
        with patch.object(self, "transport", side_effect=AssertionError("dry preflight used HTTP")):
            record = self.invoke(connection=lambda _: self.fail("dry preflight opened a connection"))
        self.assertEqual(record["status"], "PREFLIGHT_PASSED")
        self.assertEqual(record["submissions"], 0)

    def test_claim_is_exclusive_and_complete(self):
        claim = self.state / "same.claim.json"
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda i: ENGINE["claim_once"](claim, {"number": i}), range(2)))
        self.assertEqual(results.count(True), 1)
        self.assertEqual(json.loads(claim.read_bytes()), {"number": results.index(True)})

    def test_isolated_azure_cli_captures_token_without_inherited_environment(self):
        connection = self.root / "isolated"
        connection.mkdir(mode=0o700)
        for name in ("config", "home", "tmp", "extensions"):
            (connection / name).mkdir(mode=0o700)
        approval = {"connection_dir": str(connection), "tenant_id": EXTENSION_ID}
        for key in ("azure_cli", "azure_python"):
            runtime = self.root / key
            runtime.write_bytes(key.encode())
            runtime.chmod(0o700)
            approval.update({key: str(runtime), key + "_uid": os.getuid(),
                             key + "_sha256": CLI["sha"](runtime.read_bytes())})
        with patch("subprocess.run", return_value=SimpleNamespace(
                stdout=b"fixture.token\n", returncode=0)) as mock:
            result = ENGINE["connect"](approval)
        self.assertTrue(result.startswith("Basic "))
        self.assertEqual(mock.call_args.kwargs["env"]["AZURE_CONFIG_DIR"], str(connection / "config"))
        self.assertEqual(mock.call_args.kwargs["stderr"], subprocess.DEVNULL)
        self.assertNotIn("fixture.token", str(mock.call_args))
        self.assertEqual(mock.call_args.kwargs["env"]["AZ_PYTHON"], approval["azure_python"])
        argv = mock.call_args.args[0]
        self.assertEqual(argv[argv.index("--tenant") + 1], EXTENSION_ID)
        alias = self.root / "alias"
        alias.symlink_to(approval["azure_cli"])
        for changes, reason in (
            ({"tenant_id": None}, "ENTRA_TENANT_PIN_REQUIRED"),
            ({"azure_cli": str(alias)}, "AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH"),
            ({"azure_python_sha256": "0" * 64}, "AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH"),
            ({"azure_cli_uid": os.getuid() + 1}, "AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH"),
            ({"azure_python": None}, "AZURE_CLI_RUNTIME_PIN_REQUIRED"),
        ):
            with self.subTest(changes=changes), patch("subprocess.run") as rejected:
                with self.assertRaisesRegex(ENGINE["Refusal"], reason):
                    ENGINE["connect"]({**approval, **changes})
                rejected.assert_not_called()

    def test_release_plan_still_has_no_authority_or_submissions(self):
        proposal = self.root / "proposal.json"
        output = self.root / "plan.json"
        artifact = self.args.artifact.read_bytes()
        proposal.write_bytes(CLI["encode"]({
            "schema": "drbt.release-request-proposal/v1",
            "operation_id": "planning-smoke",
            "artifact": str(self.args.artifact),
            "authority": None,
            "scope": {
                "product": "demo", "version": "2.0.0", "platform": "universal",
                "publisher": "sample-org", "provider": "microsoft",
                "destination": "marketplace", "connection": "test",
                "channel": "vs-marketplace", "visibility": "public",
                "artifact_bytes": len(artifact), "artifact_sha256": CLI["sha"](artifact),
            },
        }))
        state = self.root / "unused-plan-state"
        result = subprocess.run(
            [str(ROOT / "tools/scripts/drbt"), "release", "plan", "--request", str(proposal),
             "--output", str(output), "--state-dir", str(state)],
            capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(output.read_bytes())
        self.assertEqual(plan, json.loads(result.stdout))
        self.assertFalse(plan["authorized"])
        self.assertEqual(plan["effects"], {"submissions": 0})
        self.assertFalse(state.exists())

    def test_production_cli_unadmitted_and_historical_paths_are_inert(self):
        self.assertFalse((ROOT / "config/marketplace-admission.json").exists())
        for subject in (("sample-org", "demo", "2.0.0"), ("life-tech", "drbt", "0.1.0")):
            with self.subTest(subject=subject):
                self.request.update(zip(("publisher", "extension", "version"), subject))
                self.admit()
                result = subprocess.run(
                    [str(ROOT / "tools/scripts/drbt"), "release", "publish",
                     "--channel", self.args.channel, "--visibility", self.args.visibility,
                     "--release-request", str(self.args.release_request), "--artifact", str(self.args.artifact),
                     "--receipt-dir", str(self.root)],
                    capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, result.stderr)
                record = json.loads(result.stdout)
                self.assertEqual(record["reason"], "MARKETPLACE_ROUTE_OR_RECEIPT_DIRECTORY_NOT_ADMISSIBLE")
                self.assertEqual(record["submissions"], 0)
                self.assertFalse(record["publisher_write_verified"])
                self.assertNotIn("command_receipt", record)

    def test_production_cli_connected_readiness_requires_admission(self):
        result = subprocess.run(
            [str(ROOT / "tools/scripts/drbt"), "release", "publish", "--connected-readiness",
             "--channel", self.args.channel, "--visibility", self.args.visibility,
             "--release-request", str(self.args.release_request), "--artifact", str(self.args.artifact),
             "--receipt-dir", str(self.root)],
            capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 2, result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(record["reason"], "MARKETPLACE_ROUTE_OR_RECEIPT_DIRECTORY_NOT_ADMISSIBLE")
        self.assertEqual(record["submissions"], 0)
        self.assertFalse(record["publisher_write_verified"])
        self.assertEqual(list(self.state.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
