"""Native Marketplace release realization. Transport injection is for Python tests."""
import base64
import hashlib
from http.client import HTTPException
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile


MARKET = "https://marketplace.visualstudio.com"
PROFILE = "https://app.vssps.visualstudio.com/_apis/profile/profiles/me?api-version=3.2-preview.3"
GALLERY = MARKET + "/_apis/gallery"
API = "?api-version=7.2-preview.2"
MAX_VSIX = 80 * 1024 * 1024
IDENTIFIER = r"[a-z0-9][a-z0-9-]{0,127}"
VERSION = r"(?:0|[1-9][0-9]{0,15})(?:\.(?:0|[1-9][0-9]{0,15})){2}"
GUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
XML_NS = "{http://schemas.microsoft.com/developer/vsx-schema/2011}"


class Refusal(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def private_directory(path):
    path = Path(path)
    info = path.stat()
    if (not path.is_absolute() or path.resolve(strict=True) != path
            or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise Refusal("PRIVATE_DIRECTORY_REQUIRED")
    return path


class RedirectPolicy(urllib.request.HTTPRedirectHandler):
    def __init__(self, public_package):
        self.public_package = public_package

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if (self.public_package and req.get_method() == "GET"
                and url.scheme == "https" and url.netloc == url.hostname and url.hostname
                and url.hostname.endswith(".vsassets.io")):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


def exchange(url, *, authorization=None, method="GET", body=None, package=False, query=None):
    headers = {"Accept": "application/octet-stream" if package else "application/json"}
    if authorization:
        headers["Authorization"] = authorization
    if body is not None:
        headers["Content-Type"] = "application/octet-stream"
    if query is not None:
        body = json.dumps(query).encode("utf-8")
        headers["Content-Type"] = "application/json"
        headers["Accept"] = "application/json;api-version=7.2-preview.1"
        method = "POST"
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), RedirectPolicy(package and not authorization))
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    with opener.open(request, timeout=30) as response:
        if body is not None and query is None:
            return response.status
        limit = MAX_VSIX if package else 2**20
        data = response.read(limit + 1)
        if len(data) > limit:
            raise Refusal("MARKETPLACE_RESPONSE_TOO_LARGE")
        return data if package else json.loads(data)


def pinned_executable(approval, key):
    path_value = approval.get(key)
    expected_hash = approval.get(key + "_sha256")
    expected_uid = approval.get(key + "_uid")
    if (not isinstance(path_value, str) or not Path(path_value).is_absolute()
            or not matches(r"[a-f0-9]{64}", expected_hash)
            or type(expected_uid) is not int or expected_uid < 0):
        raise Refusal("AZURE_CLI_RUNTIME_PIN_REQUIRED")
    path = Path(path_value)
    try:
        if path.resolve(strict=True) != path:
            raise Refusal("AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != expected_uid
                    or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
                    or not os.access(path, os.X_OK)):
                raise Refusal("AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH")
            actual_hash = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                actual_hash.update(chunk)
            if actual_hash.hexdigest() != expected_hash:
                raise Refusal("AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH")
    except (OSError, RuntimeError) as error:
        raise Refusal("AZURE_CLI_RUNTIME_INTEGRITY_MISMATCH") from error
    return path


def connect(approval):
    tenant = approval.get("tenant_id")
    if not matches(GUID, tenant):
        raise Refusal("ENTRA_TENANT_PIN_REQUIRED")
    az = pinned_executable(approval, "azure_cli")
    python = pinned_executable(approval, "azure_python")
    root = private_directory(approval["connection_dir"])
    dirs = {name: private_directory(root / name)
            for name in ("home", "config", "tmp", "extensions")}
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(dirs["home"]),
        "TMPDIR": str(dirs["tmp"]),
        "AZURE_CONFIG_DIR": str(dirs["config"]),
        "AZURE_EXTENSION_DIR": str(dirs["extensions"]),
        "AZURE_CORE_COLLECT_TELEMETRY": "no",
        "AZURE_CORE_CHECK_VERSION": "false",
        "AZURE_EXTENSION_USE_DYNAMIC_INSTALL": "no",
        "AZ_PYTHON": str(python),
    }
    result = subprocess.run(
        [str(az), "account", "get-access-token", "--tenant", tenant, "--resource",
         "499b84ac-1321-427f-aa17-267ca6975798", "--query", "accessToken",
         "--output", "tsv", "--only-show-errors"],
        cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, timeout=30, check=False)
    token = result.stdout.strip()
    if result.returncode or not re.fullmatch(rb"[A-Za-z0-9._~-]{1,32768}", token):
        raise Refusal("ENTRA_TOKEN_UNAVAILABLE")
    return "Basic " + base64.b64encode(b"OAuth:" + token).decode("ascii")


def inspect_artifact(artifact, request, unique_object):
    if digest(artifact) != request["artifact_sha256"]:
        raise Refusal("VSIX_DIGEST_MISMATCH")
    with zipfile.ZipFile(io.BytesIO(artifact)) as archive:
        manifests = {}
        for name in ("extension/package.json", "extension.vsixmanifest"):
            entries = [entry for entry in archive.infolist()
                       if entry.filename.casefold().replace("\\", "/") == name]
            if len(entries) != 1 or entries[0].filename != name or entries[0].file_size > 2**20:
                raise Refusal("VSIX_MANIFEST_NOT_ADMISSIBLE")
            manifests[name] = archive.read(entries[0]).decode("utf-8-sig")
    package = json.loads(manifests["extension/package.json"], object_pairs_hook=unique_object)
    expected = (request["publisher"], request["extension"], request["version"])
    if tuple(package.get(key) for key in ("publisher", "name", "version")) != expected:
        raise Refusal("VSIX_MANIFEST_IDENTITY_MISMATCH")
    xml = manifests["extension.vsixmanifest"]
    if "<!" in xml:
        raise Refusal("VSIX_XML_DECLARATION_NOT_ADMISSIBLE")
    metadata = ET.fromstring(xml).findall(XML_NS + "Metadata")
    if len(metadata) != 1:
        raise Refusal("VSIX_MANIFEST_NOT_ADMISSIBLE")
    identity = metadata[0].findall(XML_NS + "Identity")
    if len(identity) != 1 or tuple(identity[0].get(key) for key in ("Publisher", "Id", "Version")) != expected:
        raise Refusal("VSIX_MANIFEST_IDENTITY_MISMATCH")
    flags = metadata[0].findall(XML_NS + "GalleryFlags")
    if len(flags) != 1 or "public" not in re.split(r"[\s,]+", (flags[0].text or "").lower()):
        raise Refusal("VSIX_PUBLIC_VISIBILITY_REQUIRED")
    target = identity[0].get("TargetPlatform", "universal")
    if target != "universal" and not matches(IDENTIFIER, target):
        raise Refusal("INVALID_VSIX_TARGET")
    return target


def verify_principal(http, authorization, publisher, expected):
    profile = http(PROFILE, authorization=authorization)
    principal = profile.get("id")
    if not matches(GUID, expected) or principal != expected:
        raise Refusal("ENTRA_PRINCIPAL_MISMATCH")
    assignments = http(
        MARKET + "/_apis/securityroles/scopes/gallery.publisher/roleassignments/resources/"
        + publisher + "?api-version=3.2-preview.1", authorization=authorization)
    if isinstance(assignments, dict):
        assignments = assignments["value"]
    for assignment in assignments:
        identity, role = assignment["identity"], assignment["role"]
        if (identity.get("id") == principal and identity.get("isDeletedInOrigin") is not True
                and role.get("scope") == "gallery.publisher"
                and role.get("name") in ("Owner", "Contributor")
                and str(role.get("denyPermissions", 0)) == "0"):
            return role["name"]
    raise Refusal("PUBLISHER_WRITE_ROLE_NOT_VERIFIED")


def lookup(http, endpoint, authorization):
    url = endpoint + API + "&flags=1"
    try:
        return http(url, authorization=authorization)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def listing_versions(listing, request, expected_id):
    if (listing["publisher"]["publisherName"] != request["publisher"]
            or listing["extensionName"] != request["extension"]
            or not matches(GUID, listing["extensionId"])
            or (expected_id and listing["extensionId"] != expected_id)):
        raise Refusal("DESTINATION_IDENTITY_MISMATCH")
    flags = listing["flags"]
    if type(flags) is int:
        public = bool(flags & 256) and not (flags & (1 | 4096 | 32768))
    else:
        names = set(re.split(r"[\s,]+", flags.lower()))
        public = "public" in names and not names.intersection({"disabled", "unpublished", "hidden"})
    if not public:
        raise Refusal("DESTINATION_NOT_PUBLIC")
    versions = listing["versions"]
    if not isinstance(versions, list) or not versions or any(
            not matches(VERSION, entry["version"]) for entry in versions):
        raise Refusal("DESTINATION_VERSIONS_NOT_VERIFIED")
    return versions


def claim_once(path, record):
    fd, temp = tempfile.mkstemp(prefix=".marketplace-claim-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(record, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            return False
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.unlink(temp)
    return True


def readback(http, request, target, expected_id, record):
    publisher, extension = request["publisher"], request["extension"]
    public_gallery = MARKET + "/_apis/public/gallery"
    result = http(public_gallery + "/extensionquery", query={
        "filters": [{"criteria": [{"filterType": 7, "value": f"{publisher}.{extension}"}],
                     "pageNumber": 1, "pageSize": 1}],
        "flags": 1,
    })
    listings = result["results"][0]["extensions"]
    if len(listings) == 1:
        listing = listings[0]
        versions = listing_versions(listing, request, expected_id)
        exact = [entry for entry in versions if entry["version"] == request["version"]
                 and (entry.get("targetPlatform") or "universal") == target]
        if len(exact) == 1:
            url = f"{public_gallery}/publishers/{publisher}/vsextensions/{extension}/{request['version']}/vspackage"
            if target != "universal":
                url += "?targetPlatform=" + target
            served_digest = digest(http(url, package=True))
            record["served_artifact_sha256"] = served_digest
            if served_digest == request["artifact_sha256"]:
                record.update(status="PUBLIC_PACKAGE_VERIFIED", reason="EXACT_PUBLIC_VERSION_AND_DIGEST",
                              extension_id=listing["extensionId"])
                return
            record.update(status="RECONCILE_ONLY", reason="PUBLIC_PACKAGE_DIGEST_MISMATCH")
            return
    record.update(status="RECONCILE_ONLY", reason="EXACT_PUBLIC_VERSION_NOT_OBSERVED")


def run(args, policy, record, bounded_file, unique_object, *, http=exchange, connection=connect):
    raw = bounded_file(args.release_request, 65536)
    request = json.loads(raw, object_pairs_hook=unique_object)
    if (not isinstance(request, dict) or request.get("schema") != "drbt.immutable-release/v1"
            or request.get("channel") != args.channel or request.get("visibility") != args.visibility
            or not matches(IDENTIFIER, request.get("publisher"))
            or not matches(IDENTIFIER, request.get("extension"))
            or not matches(VERSION, request.get("version"))
            or not matches(r"[a-f0-9]{64}", request.get("artifact_sha256"))
            or not matches(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", request.get("operation_id"))):
        raise Refusal("INVALID_IMMUTABLE_RELEASE_REQUEST")
    publisher, extension, version = (request[key] for key in ("publisher", "extension", "version"))
    connected_readiness = getattr(args, "connected_readiness", False)
    if (publisher, extension, version) == ("life-tech", "drbt", "0.1.0") and not (
            args.reconcile_only or args.dry_preflight or connected_readiness):
        raise Refusal("HISTORICAL_RELEASE_WRITE_PROHIBITED")
    request_digest = digest(raw)
    approval = policy["approvals"].get(request_digest)
    if approval is None:
        raise Refusal("IMMUTABLE_REQUEST_NOT_ADMITTED")
    operation = approval["operation"]
    expected_id = approval.get("extension_id")
    if not ((operation == "create" and expected_id is None)
            or (operation == "update" and matches(GUID, expected_id))):
        raise Refusal("INVALID_DESTINATION_APPROVAL")
    artifact = bounded_file(args.artifact, MAX_VSIX)
    target = inspect_artifact(artifact, request, unique_object)
    state = private_directory(policy["state_dir"])
    subject = f"{publisher}.{extension}@{version}"
    claim_path = state / (digest(subject.encode("ascii")) + ".claim.json")
    record.update(request_admitted=True, request_sha256=request_digest, subject=subject,
                  operation_id=request["operation_id"], operation=operation, target=target,
                  artifact_sha256=request["artifact_sha256"], artifact_bytes=len(artifact),
                  listing_url=MARKET + "/items?itemName=" + publisher + "." + extension)
    endpoint = GALLERY + f"/publishers/{publisher}/extensions/{extension}"
    existing_claim = os.path.lexists(claim_path)
    if existing_claim:
        record["claim"] = str(claim_path)
    if args.dry_preflight:
        record.update(status="PREFLIGHT_PASSED", reason="LOCAL_ADMISSION_VERIFIED")
        return
    if args.reconcile_only or (existing_claim and not connected_readiness):
        record.update(status="RECONCILE_ONLY", reason="READBACK_PENDING")
        readback(http, request, target, expected_id, record)
        return
    authorization = connection(approval)
    role = verify_principal(http, authorization, publisher, approval["principal_id"])
    record.update(publisher_write_verified=True, publisher_role=role)
    listing = lookup(http, endpoint, authorization)
    if operation == "create":
        if listing is not None:
            raise Refusal("EXTENSION_ALREADY_EXISTS")
        method, url = "POST", GALLERY + "/extensions" + API
    else:
        if listing is None:
            raise Refusal("UPDATE_DESTINATION_MISSING")
        versions = listing_versions(listing, request, expected_id)
        proposed = tuple(map(int, version.split(".")))
        if any(proposed <= tuple(map(int, entry["version"].split("."))) for entry in versions):
            raise Refusal("UPDATE_REQUIRES_NEWER_VERSION")
        method, url = "PUT", endpoint + API

    if connected_readiness:
        if os.path.lexists(claim_path):
            record["claim"] = str(claim_path)
            raise Refusal("RELEASE_ALREADY_CLAIMED")
        record.update(status="CONNECTED_READINESS_PASSED", reason="PUBLISHER_AND_DESTINATION_VERIFIED")
        return

    claim = {**record, "schema": "drbt.marketplace-claim/v1", "status": "CLAIMED",
             "principal_id": approval["principal_id"], "method": method, "endpoint": url}
    if not claim_once(claim_path, claim):
        record.update(claim=str(claim_path), status="RECONCILE_ONLY", reason="READBACK_PENDING")
        readback(http, request, target, expected_id, record)
        return
    record.update(claim=str(claim_path), submissions=1, status="RECONCILE_ONLY",
                  reason="UPLOAD_OUTCOME_UNKNOWN", upload_outcome="UNKNOWN")
    try:
        status = http(url, authorization=authorization, method=method, body=artifact)
        record["upload_http_status"] = status
        if status in (200, 201, 202, 204):
            record["upload_outcome"] = "ACKNOWLEDGED"
    except urllib.error.HTTPError as error:
        record["upload_http_status"] = error.code
    except (OSError, HTTPException):
        pass
    readback(http, request, target, expected_id, record)
