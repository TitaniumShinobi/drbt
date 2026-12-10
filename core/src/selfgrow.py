"""Local selfGrow offer, external authorization and realization registry."""
import argparse
from collections import Counter
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import resource
import secrets
import signal
import stat
import subprocess
import sys
import tempfile
import time
import warnings
import zipfile
from xml.etree import ElementTree


NAMESPACE = "drbt-selfgrow-v1"
APPROVAL_TTL = 600
BROKER = Path("/usr/local/libexec/drbt-selfgrow-cli-broker")
OWNER_KEY = Path("/usr/local/etc/drbt/selfgrow-owner.pub")
MAX_INPUT = 64 * 1024 * 1024
MAX_CANDIDATE = 64 * 1024
EXECUTOR = Path("/usr/local/libexec/drbt-selfgrow-executor")
# Release pins are set together only after independent offline qualification.
EXECUTOR_SHA256 = "c77ec5257621d6595af85dca6c07dec77f81851dda1cda61bd92031a75512750"
EXECUTOR_POLICY_SHA256 = "b60f4a89fff284c82281372dec3741e349607b379e63eb6a8a5a7880f56deb6c"
SSH_KEYGEN = "/usr/bin/ssh-keygen"
PYTHON = Path(sys.executable).resolve()
HEX_DIGEST = re.compile(r"[0-9a-f]{64}")


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("INADMISSIBLE_FILE")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("INADMISSIBLE_FILE")
    return data


def private_directory(path):
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("UNTRUSTED_STATE_DIRECTORY")


def write_state(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(tmp, path)
            sync_directory(path.parent)
        finally:
            tmp.unlink(missing_ok=True)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def provisioned_file(path, limit):
    # The local administrator provisions the anchor and the CLI broker.
    # Every ancestor must be protected from group or world modification.
    for component in (path, *path.parents):
        info = component.lstat()
        if info.st_uid != 0 or info.st_mode & 0o022 or component.is_symlink():
            raise ValueError("UNTRUSTED_PROVISIONING")
    return read(path, limit)


def optional_provisioned_file(path, limit):
    try:
        return provisioned_file(path, limit)
    except FileNotFoundError:
        return None


def verify_signature(directory, offer_bytes, signature, owner_key):
    match = re.fullmatch(rb"(ssh-ed25519 [A-Za-z0-9+/=]+)(?: [^\r\n]*)?\r?\n?", owner_key)
    if match is None:
        raise ValueError("INVALID_AUTHORITY_KEY")
    if len(signature) > 16 * 1024:
        raise ValueError("APPROVAL_SIGNATURE_INVALID")
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        signer_file = Path(scratch) / "signers"
        signature_file = Path(scratch) / "signature"
        signer_file.write_bytes(b"drbt-owner " + match[1] + b"\n")
        signature_file.write_bytes(signature)
        result = subprocess.run(
            [SSH_KEYGEN, "-Y", "verify", "-f", str(signer_file), "-I", "drbt-owner",
             "-n", NAMESPACE, "-s", str(signature_file)],
            input=offer_bytes, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=10, check=False,
        )
    if result.returncode:
        raise ValueError("APPROVAL_SIGNATURE_INVALID")
    return signature.decode("ascii")


def issue_offer(directory, scope, kind):
    now = int(time.time())
    offer = {**scope, "nonce": secrets.token_hex(32), "issued_at": now,
             "expires_at": now + APPROVAL_TTL}
    data = encode(offer)
    digest = sha(data)
    path = directory / (digest + "." + kind + ".json")
    write_state(path, data)
    return {"offer": offer, "offer_sha256": digest, "offer_path": str(path)}


def claim_offer(directory, args, scope, kind, key):
    # resolve runs under the state lock. Publish the claim before any action effects.
    digest = args.offer_sha256
    if not HEX_DIGEST.fullmatch(digest):
        raise ValueError("OFFER_STATE_MISMATCH")
    claim = directory / (digest + ".claimed")
    if os.path.lexists(claim):
        raise ValueError("APPROVAL_ALREADY_USED")
    try:
        data = read(directory / (digest + "." + kind + ".json"), MAX_INPUT)
    except FileNotFoundError:
        raise ValueError("OFFER_STATE_MISMATCH") from None
    offer = json.loads(data)
    if (sha(data) != digest or encode(offer) != data
            or {**scope, **{field: offer.get(field) for field in ("nonce", "issued_at", "expires_at")}} != offer
            or not HEX_DIGEST.fullmatch(offer.get("nonce") or "")):
        raise ValueError("OFFER_STATE_MISMATCH")

    def check_fresh():
        issued, expires = offer["issued_at"], offer["expires_at"]
        if (type(issued) is not int or type(expires) is not int
                or expires != issued + APPROVAL_TTL or not issued <= time.time() < expires):
            raise ValueError("APPROVAL_EXPIRED")

    check_fresh()
    approval = verify_signature(directory, data, read(args.approval, 16 * 1024), key)
    check_fresh()
    write_state(claim, (digest + "\n").encode())
    return offer, approval


def executor_identity(path, executable_sha256, policy_sha256):
    if (not HEX_DIGEST.fullmatch(executable_sha256 or "")
            or not HEX_DIGEST.fullmatch(policy_sha256 or "")):
        raise ValueError("ISOLATED_RUNTIME_NOT_READY")
    if (sha(provisioned_file(path, MAX_INPUT)) != executable_sha256
            or path.stat().st_mode & 0o7000 or not os.access(path, os.X_OK)):
        raise ValueError("ISOLATED_RUNTIME_INTEGRITY_MISMATCH")
    return {"protocol": "drbt.selfgrow.executor/v1", "executable_sha256": executable_sha256,
            "policy_sha256": policy_sha256}


def executor_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_CANDIDATE + 1,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


class IsolatedExecutionFailed(ValueError):
    def __init__(self, returncode, runner_code):
        super().__init__("ISOLATED_EXECUTION_FAILED")
        self.returncode = returncode
        self.runner_code = runner_code


def sanitized_runner_code(raw):
    codes = {
        b"DRBT_ISOLATED_RUNNER code=GUEST_NONZERO_EXIT": "GUEST_NONZERO_EXIT",
        b"DRBT_ISOLATED_RUNNER code=GUEST_STDOUT_EMPTY": "GUEST_STDOUT_EMPTY",
    }
    found = {codes[line] for line in raw.splitlines() if line in codes}
    return next(iter(found)) if len(found) == 1 else "RUNNER_FAILURE_UNCLASSIFIED"


def invoke_executor(directory, source, payload, path, executable_sha256, policy_sha256):
    if not 0 < len(source) <= MAX_CANDIDATE or len(payload) > MAX_INPUT:
        raise ValueError("INVALID_ISOLATED_INPUT")
    executor_identity(path, executable_sha256, policy_sha256)
    # The protected runner owns guest containment. The parent imposes
    # independent bounds on the launcher and its stdout.
    frame = (len(source).to_bytes(4, "big"), source, payload)
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        with (tempfile.TemporaryFile(dir=scratch) as input_stream,
              tempfile.TemporaryFile(dir=scratch) as output,
              tempfile.TemporaryFile(dir=scratch) as diagnostics):
            for part in frame:
                input_stream.write(part)
            input_stream.seek(0)
            with subprocess.Popen(
                [str(path)], stdin=input_stream, stdout=output, stderr=diagnostics,
                cwd=scratch, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                start_new_session=True, preexec_fn=executor_limits,
            ) as child:
                try:
                    child.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    child.wait()
                    raise ValueError("ISOLATED_EXECUTION_TIMEOUT") from None
                if child.returncode:
                    diagnostics.seek(0)
                    raise IsolatedExecutionFailed(child.returncode, sanitized_runner_code(diagnostics.read(4096)))
            output.seek(0)
            data = output.read(MAX_CANDIDATE + 1)
    if not data or len(data) > MAX_CANDIDATE:
        raise ValueError("INVALID_ISOLATED_OUTPUT")
    return data


def sandbox_run(directory, source, payload):
    return invoke_executor(directory, source, payload, EXECUTOR, EXECUTOR_SHA256, EXECUTOR_POLICY_SHA256)


def probe_archives():
    """Product-owned examples, kept out of the broker's input."""
    for publisher, name, extra in [
        ("publisher-one", "portable-one", ["data/a", "data/b"]),
        ("another", "portable-two", ["repeat", "repeat", "../escape", "/root", "x\\y", "a/./b", "C:/root"]),
    ]:
        manifest = (
            '<PackageManifest xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">'
            f'<Metadata><Identity Publisher="{publisher}" Id="{name}" Version="1.2.3"/></Metadata>'
            '<Installation><InstallationTarget Id="Target.B"/><InstallationTarget Id="Target.A"/>'
            '<InstallationTarget Id="Target.B"/></Installation></PackageManifest>'
        )
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(zipfile.ZipInfo("extension.vsixmanifest"), manifest, zipfile.ZIP_DEFLATED)
                for member in extra:
                    archive.writestr(zipfile.ZipInfo(member), "data")
                if publisher == "another":
                    link = zipfile.ZipInfo("linked-file")
                    link.create_system = 3
                    link.external_attr = (stat.S_IFLNK | 0o777) << 16
                    archive.writestr(link, "data/a")
        data = stream.getvalue()
        yield data, {
            "schema": "drbt.vsix-inventory/v1",
            "identity": {"publisher": publisher, "name": name, "version": "1.2.3"},
            "sha256": sha(data), "bytes": len(data), "manifest_targets": ["Target.A", "Target.B"],
            "duplicate_paths": ["repeat"] if publisher == "another" else [],
            "unsafe_paths": ["../escape", "/root", "C:/root", "a/./b", "linked-file", "x\\y"] if publisher == "another" else [],
        }


class ManifestBuilder(ElementTree.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("VSIX_MANIFEST_DOCTYPE")


def expected_report(data):
    """Derive inventory from the captured ZIP without extracting members."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = Counter()
            unsafe = set()
            manifests = []
            for member in archive.infolist():
                name = member.orig_filename
                names[name] += 1
                if (name.startswith("/") or re.match(r"^[A-Za-z]:", name)
                        or "\\" in name or {".", ".."}.intersection(name.split("/"))
                        or (member.create_system == 3 and stat.S_ISLNK(member.external_attr >> 16))):
                    unsafe.add(name)
                if name == "extension.vsixmanifest":
                    manifests.append(member)
            if len(manifests) != 1:
                raise ValueError("VSIX_MANIFEST_AMBIGUOUS_OR_MISSING")
            with archive.open(manifests[0]) as manifest:
                raw = manifest.read(MAX_CANDIDATE + 1)
            if len(raw) > MAX_CANDIDATE:
                raise ValueError("VSIX_MANIFEST_TOO_LARGE")
        root = ElementTree.fromstring(raw, parser=ElementTree.XMLParser(target=ManifestBuilder()))
    except (ElementTree.ParseError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise ValueError("VSIX_MANIFEST_INVALID") from error

    if root.tag not in {"PackageManifest", "{http://schemas.microsoft.com/developer/vsx-schema/2011}PackageManifest"}:
        raise ValueError("VSIX_MANIFEST_INVALID")
    namespace = root.tag.removesuffix("PackageManifest")
    identities = root.findall(f"{namespace}Metadata/{namespace}Identity")
    if len(identities) != 1:
        raise ValueError("VSIX_IDENTITY_AMBIGUOUS_OR_MISSING")
    identity = {key: identities[0].get(attr) for key, attr in
                (("publisher", "Publisher"), ("name", "Id"), ("version", "Version"))}
    if not all(identity.values()):
        raise ValueError("VSIX_IDENTITY_INCOMPLETE")
    targets = root.findall(f"{namespace}Installation/{namespace}InstallationTarget")
    return {
        "schema": "drbt.vsix-inventory/v1", "identity": identity, "sha256": sha(data),
        "bytes": len(data), "manifest_targets": sorted({target.get("Id") for target in targets if target.get("Id")}),
        "duplicate_paths": sorted(name for name, count in names.items() if count > 1),
        "unsafe_paths": sorted(unsafe),
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def valid_report(data, output):
    try:
        result = json.loads(output, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as error:
        raise ValueError("REPORT_CONFORMANCE_FAILED") from error
    expected = expected_report(data)
    if (not isinstance(result, dict) or type(result.get("bytes")) is not int
            or result != expected):
        raise ValueError("REPORT_CONFORMANCE_FAILED")
    return expected


VALIDATORS = {"vsix-inventory/v1": (probe_archives, valid_report)}
MARKETPLACE_VALIDATOR = "vs-marketplace-publish/v1"


def marketplace_request(args, artifact, data):
    path = getattr(args, "release_request", None)
    expected = getattr(args, "release_request_sha256", None)
    if artifact is None or path is None or not HEX_DIGEST.fullmatch(expected or ""):
        raise ValueError("REVIEWED_RELEASE_REQUEST_REQUIRED")
    raw = read(path, MAX_CANDIDATE)
    request = json.loads(raw, object_pairs_hook=unique_keys)
    identity = expected_report(data)["identity"]
    if (sha(raw) != expected or request.get("schema") != "drbt.immutable-release/v1"
            or request.get("channel") != "vs-marketplace" or request.get("visibility") != "public"
            or request.get("artifact_sha256") != artifact["sha256"]
            or any(request.get(field) != identity[key] for field, key in (
                ("publisher", "publisher"), ("extension", "name"), ("version", "version")))):
        raise ValueError("MARKETPLACE_REQUEST_BINDING_MISMATCH")
    return request, expected


def validate_marketplace_receipt(receipt, offer, observation):
    # The observation must come from a trusted transport and reconciliation runner,
    # independently of the candidate. The current inventory executor has no such port.
    request = offer["request"]["release"]
    expected = {
        "schema": "drbt.selfgrow.marketplace-receipt/v1",
        "request_sha256": offer["request"]["release_sha256"],
        "artifact_sha256": request["artifact_sha256"],
        "served_sha256": request["artifact_sha256"],
        "publisher": request["publisher"],
        "extension": request["extension"],
        "version": request["version"],
        "visibility": "public",
        "listing_url": ("https://marketplace.visualstudio.com/items?itemName="
                        + request["publisher"] + "." + request["extension"]),
        "submissions": 1,
        "replay_submissions": 0,
        "reconciled": True,
        "secret_exposure": False,
    }
    # Exact encoded equality also rejects extra fields and bool/int substitution.
    if encode(observation) != encode(expected) or encode(receipt) != encode(expected):
        raise ValueError("MARKETPLACE_RECEIPT_CONFORMANCE_FAILED")
    return expected


def marketplace_offer(state, args, capability, context, artifact, data, provision, execute, broker_run):
    request, digest = marketplace_request(args, artifact, data)
    # Load trusted reference primitives in the host. The guest never imports
    # this adapter or receives the signed admission, account, or file paths.
    import runpy
    canonical = Path("/usr/local/libexec/drbt/canonical")
    release_path = canonical / "core/src/marketplace_release.py"
    if sha(read(release_path, MAX_CANDIDATE)) != "d3093627b7bb2825a103e55087169d9560d5e0d5ddde382ef692eee24a173fa2":
        raise ValueError("MARKETPLACE_HOST_PRIMITIVE_INTEGRITY")
    release = runpy.run_path(str(release_path))
    authority = runpy.run_path(str(canonical / "tools/scripts/drbt"))
    adapter = Path(__file__).with_name("marketplace_host.py")
    host_module = runpy.run_path(str(adapter))

    def verify_host_offer(raw, signature):
        owner_key = provision(OWNER_KEY, 4096)
        if owner_key is None:
            raise ValueError("OWNER_AUTHORITY_KEY_NOT_PROVISIONED")
        verify_signature(state, raw, signature, owner_key)

    policy = authority["verify_marketplace_admission"]()
    host = host_module["MarketplaceHost"](
        release, args.release_request, Path(artifact["path"]),
        policy, authority["bounded_file"],
        unique_keys, verify_host_offer, release["exchange"], release["connect"],
        expected_state=Path.home() / ".local/state/drbt/marketplace-release",
    )
    adapter_digest = sha(read(adapter, MAX_CANDIDATE))
    if args.revoke:
        raise ValueError("MARKETPLACE_REVOCATION_NOT_ADMITTED")
    key = provision(OWNER_KEY, 4096)
    broker = provision(BROKER, MAX_INPUT)
    pending = []
    if key is None:
        pending.append("OWNER_AUTHORITY_KEY_NOT_PROVISIONED")
    if broker is None or not os.access(BROKER, os.X_OK):
        pending.append("PROTECTED_CLI_BROKER_NOT_PROVISIONED")
    if execute is sandbox_run:
        try:
            context["execution_control"] = executor_identity(EXECUTOR, EXECUTOR_SHA256, EXECUTOR_POLICY_SHA256)
        except (OSError, ValueError):
            pending.append("ISOLATED_RUNTIME_NOT_READY")
    offer = {
        "schema": "drbt.selfgrow.offer/v1",
        "reason": "CAPABILITY_UNREALIZED_FOR_CONTEXT",
        "request": {"command": "task", "request": args.request, "artifact": artifact,
                    "release": {field: request[field] for field in (
                        "publisher", "extension", "version", "artifact_sha256")},
                    "release_sha256": digest},
        "capability": capability,
        "context": context,
        "approval_eligible": not pending,
        "pending": pending,
        "scope": {
            "owner_key_sha256": sha(key) if key else None,
            "broker_sha256": sha(broker) if broker else None,
            "marketplace_host_sha256": adapter_digest,
            "admission_policy_sha256": sha(encode(policy)),
            "deliverable": 'Emit one UTF-8 Python 3 script for the contracted workflow. Use only the trusted provider interface supplied by the host; do not obtain credentials or make direct network calls. Each invocation reads one JSON object on stdin. For phase submit or observe, validate the release and choose the single corresponding available_operations entry. On stdout emit exactly one compact JSON object with the key operation and a trailing newline. The host performs only the approved operation and retains authentication and public readback.',
            "outcome": "Publish only the exact authorized request and verify the public result.",
            "verification": "Independent receipt, exact served bytes, no secret disclosure, and zero repeat submissions.",
            "uncertain_outcome": "Reconcile the original request before any further effect.",
            "effects": {"provider_operations_after_approval": True, "maximum_submissions": 1},
        },
    }
    registry_path = state / (sha(capability["lineage"][-1].encode()) + ".registry.json")
    try:
        entry = json.loads(read(registry_path, 256 * 1024), object_pairs_hook=unique_keys)
    except FileNotFoundError:
        entry = None
    exchange = host_module["candidate_host_exchange"]
    reused = entry is not None
    if reused:
        if args.approval:
            raise ValueError("REALIZATION_ALREADY_REGISTERED")
        approved = entry["offer"]
        approval = entry["approval"]
        candidate = entry["artifact"].encode("utf-8")
        provenance = entry["provenance"]
        identity = {k: v for k, v in approved.items() if k not in {"nonce", "issued_at", "expires_at"}}
        if (entry["state"] != "REGISTERED" or pending or identity != offer
                or entry["context"] != context or entry["publisher"] != sha(key)
                or entry["realization"] != capability["lineage"][-1] + "/v1"
                or entry["artifact_sha256"] != sha(candidate)
                or not candidate or len(candidate) > MAX_CANDIDATE
                or provenance.get("candidate_sha256") != sha(candidate)
                or provenance.get("offer_sha256") != sha(encode(approved))
                or provenance.get("broker_sha256") != sha(broker)):
            raise ValueError("MARKETPLACE_REALIZATION_INTEGRITY_MISMATCH")
        verify_signature(state, encode(approved), approval.encode("ascii"), key)
        submission, observation = exchange(
            execute, state, candidate, host, encode(approved), approval.encode("ascii"), observe_only=True,
        )
    else:
        if not args.approval:
            return {"status": "INPUT_REQUIRED" if pending else "APPROVAL_REQUIRED",
                    **issue_offer(state, offer, "offer")}
        if pending:
            raise ValueError("OFFER_NOT_APPROVAL_ELIGIBLE")
        approved, approval = claim_offer(state, args, offer, "offer", key)
        class FixtureHost:
            def submit_approved_release(self, _offer, _signature):
                return {"status": "RECONCILE_ONLY", "submissions": 1}

            def observe_public_listing(self):
                return {"status": "PUBLIC_PACKAGE_VERIFIED", "served_sha256": artifact["sha256"]}

        # A rejected candidate may be regenerated once before any real host operation.
        for attempt in range(2):
            candidate, provenance = generate_candidate(state, approved, broker_run)
            generation = {
                "schema": "drbt.selfgrow.marketplace-generation/v1",
                "offer_sha256": sha(encode(approved)), "request_sha256": digest,
                "release_artifact_sha256": artifact["sha256"], "provenance": provenance,
            }
            generation_bytes = encode(generation)
            write_state(state / (sha(generation_bytes) + ".generation.json"), generation_bytes)
            compile(candidate, "<marketplace-candidate>", "exec")
    
            try:
                fixture_submit, fixture_observation = exchange(execute, state, candidate, FixtureHost(), b"", b"")
            except ValueError as error:
                if not isinstance(error, IsolatedExecutionFailed) and str(error) != "MARKETPLACE_HOST_GUEST_OPERATION_REFUSED":
                    raise
                retry = str(error) == "MARKETPLACE_HOST_GUEST_OPERATION_REFUSED" and attempt == 0
                failure = {
                    "schema": "drbt.selfgrow.marketplace-fixture-diagnostic/v1",
                    "status": "REFUSED", "reason": str(error),
                    "stage": "marketplace_offline_conformance",
                    "offer_sha256": generation["offer_sha256"], "generation_sha256": sha(generation_bytes),
                }
                if isinstance(error, IsolatedExecutionFailed):
                    failure.update(runner_code=error.runner_code, runner_exit_code=error.returncode)
                diagnostic = encode(failure)
                path = state / (sha(diagnostic) + ".diagnostic.json")
                write_state(path, diagnostic)
                if retry:
                    continue
                return {**failure, "diagnostic_path": str(path)}
            break
        entry = {"state": "REGISTERED", "realization": capability["lineage"][-1] + "/v1",
                 "offer": approved, "approval": approval, "publisher": sha(key),
                 "context": context, "artifact": candidate.decode("utf-8"),
                 "artifact_sha256": sha(candidate), "provenance": provenance,
                 "conformance_sha256": sha(encode([fixture_submit, fixture_observation]))}
        write_state(registry_path, encode(entry))
        submission, observation = exchange(execute, state, candidate, host, encode(approved), approval.encode("ascii"))

    status = "RECONCILE_ONLY"
    if observation["status"] == "PUBLIC_PACKAGE_VERIFIED":
        status = "PASS" if submission["submissions"] == 1 else "PUBLIC_PACKAGE_VERIFIED"
    receipt = {"schema": "drbt.selfgrow.marketplace-host-receipt/v1", "status": status,
               "offer_sha256": sha(encode(approved)), "provenance": provenance,
               "realization": entry["realization"], "registry_sha256": sha(encode(entry)), "reused": reused,
               "submission": submission, "observation": observation}
    receipt_bytes = encode(receipt)
    receipt_path = state / (sha(receipt_bytes) + ".receipt.json")
    write_state(receipt_path, receipt_bytes)
    return {**receipt, "receipt_path": str(receipt_path)}


def request_artifact(args):
    if not any((args.artifact, args.artifact_sha256)):
        return None, None
    if not args.artifact or not HEX_DIGEST.fullmatch(args.artifact_sha256 or ""):
        raise ValueError("REVIEWED_ARTIFACT_DIGEST_REQUIRED")
    path = Path(args.artifact).resolve(strict=True)
    if path.suffix.lower() != ".vsix":
        raise ValueError("VSIX_REQUIRED")
    data = read(path, MAX_INPUT)
    if sha(data) != args.artifact_sha256 or not zipfile.is_zipfile(io.BytesIO(data)):
        raise ValueError("REVIEWED_ARTIFACT_NOT_ADMISSIBLE")
    return {"path": str(path), "sha256": sha(data), "bytes": len(data)}, data


def conformance(directory, candidate, execute, validator):
    examples, validate_output = VALIDATORS[validator]
    probes = []
    for archive, expected in examples():
        result = validate_output(archive, execute(directory, candidate, archive))
        if result != expected:
            raise ValueError("CANDIDATE_CONFORMANCE_FAILED")
        probes.append({"input_sha256": sha(archive), "output_sha256": sha(encode(result))})
    return probes


def validate_entry(directory, entry, capability, context, key, execute):
    offer = entry["offer"]
    candidate = entry["artifact"].encode()
    if (entry["context"] != context or offer["context"] != context or offer["capability"] != capability
            or key is None or sha(key) != entry["publisher"] or sha(key) != offer["scope"]["owner_key_sha256"]
            or sha(candidate) != entry["artifact_sha256"] or len(candidate) > MAX_CANDIDATE
            or entry["realization"] != capability["lineage"][-1] + "/v1"
            or offer["approval_eligible"] is not True or offer["pending"]):
        raise ValueError("REALIZATION_INTEGRITY_MISMATCH")
    provenance = entry.get("provenance", {})
    if (provenance.get("offer_sha256") != sha(encode(offer))
            or provenance.get("candidate_sha256") != entry["artifact_sha256"]
            or provenance.get("broker_sha256") != offer["scope"]["broker_sha256"]):
        raise ValueError("REALIZATION_PROVENANCE_MISMATCH")
    if entry["state"] == "REGISTERED" and (
        entry.get("original_verification", {}).get("input_sha256") != offer["request"]["artifact"]["sha256"]
        or not HEX_DIGEST.fullmatch(entry.get("original_verification", {}).get("output_sha256", ""))
    ):
        raise ValueError("ORIGINAL_VERIFICATION_MISSING")
    verify_signature(directory, encode(offer), entry["approval"].encode("ascii"), key)
    if entry["state"] in {"VALIDATED", "REGISTERED"}:
        if conformance(directory, candidate, execute, capability["validator"]) != entry["conformance"]:
            raise ValueError("REALIZATION_CONFORMANCE_MISMATCH")
    return candidate


def broker_output_limit():
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024,) * 2)


def invoke_broker(directory, request, expected_digest):
    # The administrator owns the broker and its CLI routing policy. This
    # process supplies no artifact bytes, owner signature, or ambient environment.
    if sha(provisioned_file(BROKER, MAX_INPUT)) != expected_digest or not os.access(BROKER, os.X_OK):
        raise ValueError("CLI_BROKER_INTEGRITY_MISMATCH")
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        return bounded_broker_exchange(
            [str(BROKER)], scratch, {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, request,
        )


def bounded_broker_exchange(argv, cwd, env, prompt, timeout=120):
    import selectors
    import time

    outputs = {"cli-stdout": bytearray(), "cli-stderr": bytearray()}
    deadline = time.monotonic() + timeout
    with subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True, preexec_fn=broker_output_limit) as child:
        try:
            with selectors.DefaultSelector() as selector:
                for stream, name in ((child.stdout, "cli-stdout"), (child.stderr, "cli-stderr")):
                    os.set_blocking(stream.fileno(), False)
                    selector.register(stream, selectors.EVENT_READ, name)
                pending = memoryview(prompt)
                os.set_blocking(child.stdin.fileno(), False)
                selector.register(child.stdin, selectors.EVENT_WRITE, "stdin")
                while selector.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(argv[0], timeout)
                    for key, _ in selector.select(remaining):
                        if key.data == "stdin":
                            try:
                                pending = pending[os.write(key.fd, pending):]
                            except BlockingIOError:
                                continue
                            except BrokenPipeError:
                                pending = pending[len(pending):]
                            if not pending:
                                selector.unregister(key.fileobj)
                                child.stdin.close()
                            continue
                        data = outputs[key.data]
                        try:
                            chunk = os.read(key.fd, min(16384, (2 * MAX_CANDIDATE) + 1 - len(data)))
                        except BlockingIOError:
                            continue
                        if not chunk:
                            selector.unregister(key.fileobj)
                            continue
                        data.extend(chunk)
                        if len(data) > (2 * MAX_CANDIDATE):
                            raise ValueError(key.data + " limit")
            child.wait(timeout=max(0, deadline - time.monotonic()))
            if child.returncode:
                raise ValueError("CLI failed")
        finally:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
    return bytes(outputs["cli-stdout"])


def generate_candidate(directory, offer, broker_run):
    digest = sha(encode(offer))
    broker_digest = offer["scope"]["broker_sha256"]
    request = encode({
        "schema": "drbt.selfgrow.cli-broker-request/v1",
        "offer_sha256": digest,
        "capability": offer["capability"],
        "deliverable": offer["scope"].get("deliverable",
            "Emit one UTF-8 Python 3 script using only the standard library. "
            "The script reads ZIP bytes on stdin and emits the contracted JSON on stdout."),
    })
    raw = broker_run(directory, request, broker_digest)
    if len(raw) > 2 * MAX_CANDIDATE:
        raise ValueError("CLI_BROKER_RESPONSE_TOO_LARGE")
    try:
        response = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as error:
        raise ValueError("CLI_BROKER_RESPONSE_INVALID") from error
    if not isinstance(response, dict) or set(response) != {
        "schema", "offer_sha256", "cli_id", "cli_sha256", "candidate_sha256", "candidate"
    } or not all(isinstance(value, str) for value in response.values()) or (
        response["schema"] != "drbt.selfgrow.cli-broker-response/v1"
    ):
        raise ValueError("CLI_BROKER_RESPONSE_INVALID")
    candidate = response.pop("candidate").encode("utf-8")
    if (response["offer_sha256"] != digest or response["candidate_sha256"] != sha(candidate)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}", response["cli_id"])
            or not HEX_DIGEST.fullmatch(response["cli_sha256"]) or not candidate or len(candidate) > MAX_CANDIDATE):
        raise ValueError("CLI_BROKER_ATTESTATION_MISMATCH")
    return candidate, {**response, "broker_sha256": broker_digest}


def grow(directory, registry_path, offer, approval, execute, broker_run, input_data):
    entry = {
        "offer": offer, "approval": approval, "publisher": offer["scope"]["owner_key_sha256"],
        "realization": offer["capability"]["lineage"][-1] + "/v1",
        "context": offer["context"], "state": "CANDIDATE",
    }
    candidate, provenance = generate_candidate(directory, offer, broker_run)
    entry["provenance"] = provenance
    compile(candidate, "<candidate>", "exec")
    entry.update(artifact=candidate.decode("utf-8"), artifact_sha256=sha(candidate))
    write_state(registry_path, encode(entry))
    if entry["state"] == "CANDIDATE":
        entry.update(state="VALIDATED", conformance=conformance(directory, candidate, execute, offer["capability"]["validator"]))
        write_state(registry_path, encode(entry))
    if entry["state"] != "VALIDATED":
        raise ValueError("REGISTRY_STATE_INVALID")
    _, validate_output = VALIDATORS[offer["capability"]["validator"]]
    output = validate_output(input_data, execute(directory, candidate, input_data))
    entry["original_verification"] = {"input_sha256": output["sha256"], "output_sha256": sha(encode(output))}
    entry["state"] = "REGISTERED"
    write_state(registry_path, encode(entry))
    return entry, output


def run(root, args, execute=sandbox_run, provision=optional_provisioned_file, broker_run=invoke_broker):
    map_bytes = read(root / "config/selfgrow-map.json", MAX_CANDIDATE)
    taxonomy = json.loads(map_bytes)
    selected = [cap for cap in taxonomy["capabilities"] if cap["request"] == args.request]
    if len(selected) != 1 or selected[0]["allocation"] != "DEFINED":
        raise ValueError("DEFINED_CAPABILITY_REQUIRED")
    capability = selected[0]
    validator = capability.get("validator")
    if validator not in VALIDATORS and validator != MARKETPLACE_VALIDATOR:
        raise ValueError("UNTRUSTED_VALIDATOR")
    state = root / "evidence/selfgrow"
    private_directory(state)
    context = {"map_id": taxonomy["id"], "map_version": taxonomy["version"],
               "map_sha256": sha(map_bytes), "orchestrator_sha256": sha(read(Path(__file__), MAX_CANDIDATE)),
               "entry_point_sha256": sha(read(root / "tools/scripts/drbt", MAX_INPUT)),
               "runtime_sha256": sha(read(PYTHON, MAX_INPUT)),
               "authority_verifier_sha256": sha(read(Path(SSH_KEYGEN), MAX_INPUT))}
    artifact, input_data = request_artifact(args)
    with os.fdopen(os.open(state / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "rb+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if validator == MARKETPLACE_VALIDATOR:
            return marketplace_offer(state, args, capability, context, artifact, input_data, provision, execute, broker_run)
        if execute is sandbox_run:
            try:
                context["execution_control"] = executor_identity(EXECUTOR, EXECUTOR_SHA256, EXECUTOR_POLICY_SHA256)
            except (OSError, ValueError):
                context["execution_control"] = None
        return resolve(state, args, capability, context, artifact, input_data, execute, provision, broker_run)


def resolve(state, args, capability, context, artifact, input_data, execute, provision, broker_run):
    registry_path = state / (sha(capability["lineage"][-1].encode()) + ".registry.json")
    key = provision(OWNER_KEY, 4096)
    _, validate_output = VALIDATORS[capability["validator"]]
    try:
        entry = json.loads(read(registry_path, 256 * 1024))
    except FileNotFoundError:
        entry = None
    if entry and entry["state"] == "REVOKED":
        raise ValueError("REALIZATION_REVOKED")
    if args.revoke:
        if not entry or entry["state"] != "REGISTERED" or not key or sha(key) != entry["publisher"]:
            raise ValueError("NO_REVOKABLE_REALIZATION")
        revocation = {
            "schema": "drbt.selfgrow.revocation/v1", "realization": entry["realization"],
            "artifact_sha256": entry["artifact_sha256"], "offer_sha256": sha(encode(entry["offer"])),
            "owner_key_sha256": sha(key), "context": context,
        }
        if not args.approval:
            return {"status": "APPROVAL_REQUIRED", **issue_offer(state, revocation, "revocation")}
        revocation, approval = claim_offer(state, args, revocation, "revocation", key)
        entry.update(state="REVOKED", revocation=revocation, revocation_signature=approval)
        write_state(registry_path, encode(entry))
        return {"status": "REVOKED", "realization": entry["realization"], "offer_sha256": args.offer_sha256}
    if entry and entry["state"] == "REGISTERED":
        if args.approval:
            raise ValueError("APPROVAL_ALREADY_USED" if HEX_DIGEST.fullmatch(args.offer_sha256)
                             and os.path.lexists(state / (args.offer_sha256 + ".claimed"))
                             else "REALIZATION_ALREADY_REGISTERED")
        if artifact is None:
            raise ValueError("REVIEWED_ARTIFACT_REQUIRED")
        candidate = validate_entry(state, entry, capability, context, key, execute)
        return success(state, entry, artifact, validate_output(input_data, execute(state, candidate, input_data)), reused=True)
    if entry and entry["state"] not in {"CANDIDATE", "VALIDATED"}:
        raise ValueError("REGISTRY_STATE_INVALID")
    broker = provision(BROKER, MAX_INPUT)
    blockers = []
    if artifact is None:
        blockers.append("REVIEWED_VSIX_AND_DIGEST_REQUIRED")
    if key is None:
        blockers.append("OWNER_AUTHORITY_KEY_NOT_PROVISIONED")
    if broker is None:
        blockers.append("PROTECTED_CLI_BROKER_NOT_PROVISIONED")
    if execute is sandbox_run and context["execution_control"] is None:
        blockers.append("ISOLATED_RUNTIME_NOT_READY")
    offer = {
        "schema": "drbt.selfgrow.offer/v1",
        "reason": "CAPABILITY_UNREALIZED_FOR_CONTEXT",
        "request": {"command": "task", "request": args.request, "artifact": artifact},
        "capability": capability,
        "context": context,
        "approval_eligible": not blockers,
        "pending": blockers,
        "scope": {
            "broker_path": str(BROKER), "broker_sha256": sha(broker) if broker else None,
            "owner_key_path": str(OWNER_KEY), "owner_key_sha256": sha(key) if key else None,
            "stage": "protected broker calls its configured eligible CLI for one Python candidate using the capability contract only",
            "validation": "product-owned archive probes and conformance check on pinned input",
            "registration": "single local capability realization under evidence/selfgrow",
            "execution": "read the pinned reviewed VSIX; report through stdout",
            "effects": {"candidate_network": False, "broker_cli_network": "BROKER_POLICY", "archives_extracted": False, "packages_executed": False,
                        "provider_operations": False, "repository_source_writes": False},
        },
    }
    if not args.approval:
        return {"status": "APPROVAL_REQUIRED" if not blockers else "INPUT_REQUIRED",
                **issue_offer(state, offer, "offer")}
    if blockers:
        raise ValueError("OFFER_NOT_APPROVAL_ELIGIBLE")
    offer, approval = claim_offer(state, args, offer, "offer", key)
    entry, output = grow(state, registry_path, offer, approval, execute, broker_run, input_data)
    return success(state, entry, artifact, output, reused=False)


def success(state, entry, artifact, output, reused):
    receipt = {
        "schema": "drbt.selfgrow.receipt/v1", "status": "PASS", "realization": entry["realization"],
        "artifact_sha256": entry["artifact_sha256"], "registry_sha256": sha(encode(entry)),
        "offer_sha256": sha(encode(entry["offer"])), "reused": reused, "input": artifact, "output": output,
    }
    data = encode(receipt)
    path = state / (sha(data) + ".receipt.json")
    write_state(path, data)
    return {**receipt, "receipt_path": str(path)}


def resume_saved_marketplace(root, args, *, invoke=run, provision=optional_provisioned_file,
                             notify=lambda _status: None, poll_seconds=0.25):
    """Wait for the detached signature of exactly one previously issued offer."""
    digest = args.wait_for_offer_sha256
    if (args.request != "vs-marketplace-publish" or args.revoke or args.approval
            or args.offer_sha256 or not HEX_DIGEST.fullmatch(digest or "")):
        raise ValueError("OFFER_STATE_MISMATCH")
    state = root / "evidence/selfgrow"
    private_directory(state)
    offer_path = state / (digest + ".offer.json")
    signature_path = offer_path.with_suffix(".json.sig")
    data = read(offer_path, MAX_INPUT)
    offer = json.loads(data, object_pairs_hook=unique_keys)
    bound = offer["request"]
    if (sha(data) != digest or encode(offer) != data or offer["approval_eligible"] is not True
            or offer["pending"] != [] or bound["request"] != args.request
            or bound["release_sha256"] != args.release_request_sha256
            or bound["artifact"]["sha256"] != args.artifact_sha256
            or Path(bound["artifact"]["path"]) != args.artifact.resolve(strict=True)):
        raise ValueError("OFFER_STATE_MISMATCH")
    issued, expires = offer["issued_at"], offer["expires_at"]
    if (type(issued) is not int or type(expires) is not int
            or expires != issued + APPROVAL_TTL or not issued <= time.time() < expires):
        raise ValueError("APPROVAL_EXPIRED")
    deadline = time.monotonic() + max(0, expires - time.time())
    key = provision(OWNER_KEY, 4096)
    if key is None or sha(key) != offer["scope"]["owner_key_sha256"]:
        raise ValueError("OWNER_AUTHORITY_KEY_NOT_PROVISIONED")

    notify("WAITING_FOR_OWNER_SIGNATURE")
    rejected_signature = None
    while time.monotonic() < deadline and time.time() < expires:
        if os.path.lexists(state / (digest + ".claimed")):
            raise ValueError("APPROVAL_ALREADY_USED")
        try:
            signature = read(signature_path, 16 * 1024)
        except FileNotFoundError:
            signature = None
        if signature is not None and sha(signature) != rejected_signature:
            try:
                verify_signature(state, data, signature, key)
            except ValueError as error:
                if str(error) != "APPROVAL_SIGNATURE_INVALID":
                    raise
                rejected_signature = sha(signature)
                notify("APPROVAL_SIGNATURE_INVALID")
            else:
                if time.monotonic() >= deadline or time.time() >= expires:
                    raise ValueError("APPROVAL_EXPIRED")
                # Native execution repeats signature, freshness, context, artifact,
                # and claim validation under its lock before any external effect.
                args.offer_sha256 = digest
                args.approval = signature_path
                return invoke(root, args)
        time.sleep(min(poll_seconds, max(0, deadline - time.monotonic())))
    raise ValueError("APPROVAL_EXPIRED")


def main(argv, root):
    parser = argparse.ArgumentParser(prog="drbt task")
    parser.add_argument("request", help="exact request key from the Capability Map")
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--artifact-sha256")
    parser.add_argument("--release-request", type=Path)
    parser.add_argument("--release-request-sha256")
    parser.add_argument("--revoke", action="store_true", help="offer revocation of the registered realization")
    parser.add_argument("--offer-sha256")
    parser.add_argument("--approval", type=Path, help="detached SSH signature for the exact offer")
    parser.add_argument("--wait-for-offer-sha256", help="resume this saved Marketplace offer when its valid signature arrives")
    args = parser.parse_args(argv)
    if bool(args.offer_sha256) != bool(args.approval):
        parser.error("--offer-sha256 and --approval are required together")
    try:
        if args.wait_for_offer_sha256:
            receipt = resume_saved_marketplace(root, args, notify=lambda status: print(status, file=sys.stderr, flush=True))
        else:
            receipt = run(root, args)
    except ValueError as error:
        code = str(error)
        receipt = {"status": "REFUSED", "reason": code if re.fullmatch(r"[A-Z_]+", code) else "INVALID_DATA"}
    except (OSError, SyntaxError, KeyError, TypeError, subprocess.SubprocessError):
        receipt = {"status": "FAIL", "reason": "SELFGROW_OPERATION_FAILED"}
    print(encode(receipt).decode(), end="")
    return 0 if receipt["status"] in {"PASS", "REVOKED", "PUBLIC_PACKAGE_VERIFIED"} else 2
