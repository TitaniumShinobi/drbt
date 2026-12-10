"""Read-only inspection of the admitted Chronos evaluation archive."""
from hashlib import sha256
from io import BytesIO
import json
import re
import tarfile


def digest(data):
    return sha256(data).hexdigest()


def member(tar, name, limit):
    entries = [m for m in tar.getmembers() if m.name == name]
    if len(entries) != 1 or not entries[0].isfile() or entries[0].size > limit:
        raise ValueError("INVALID_ARCHIVE_MEMBER")
    with tar.extractfile(entries[0]) as source:
        return source.read(limit + 1)


def verify_manifest(tar, root, count):
    manifest = member(tar, root + "/SHA256SUMS", 65536)
    sums = {}
    for line in manifest.decode("utf-8").splitlines():
        fields = line.split("  ", 1)
        if len(fields) != 2:
            raise ValueError("INVALID_MANIFEST_ENTRY")
        expected, name = fields
        if (not re.fullmatch(r"[0-9a-f]{64}", expected) or name in sums
                or any(part in ("", ".", "..") for part in name.split("/"))):
            raise ValueError("INVALID_MANIFEST_ENTRY")
        data = member(tar, root + "/" + name, 8 * 1024 * 1024)
        if digest(data) != expected:
            raise ValueError("MANIFEST_DIGEST_MISMATCH")
        sums[name] = expected
    if len(sums) != count:
        raise ValueError("MANIFEST_COUNT_MISMATCH")
    return sums


def verify(data, policy):
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as outer:
        outer_sums = verify_manifest(outer, "step6-review", policy["outer_count"])
        nested = member(outer, "step6-review/" + policy["package_member"], 2**21)
        download = member(outer, "step6-review/" + policy["download_member"], 2**16)
        if outer_sums[policy["package_member"]] != policy["package_sha256"]:
            raise ValueError("PACKAGE_DIGEST_MISMATCH")
        if outer_sums[policy["download_member"]] != digest(download):
            raise ValueError("DOWNLOAD_DIGEST_MISMATCH")
    with tarfile.open(fileobj=BytesIO(nested), mode="r:gz") as inner:
        inner_sums = verify_manifest(inner, "private-composer", policy["package_count"])
        if policy["metadata_member"] not in inner_sums:
            raise ValueError("UNSEALED_PACKAGE_METADATA")
        metadata = json.loads(member(inner, "private-composer/" + policy["metadata_member"], 2**16))
    if any(metadata.get(k) != policy[k] for k in ("name", "version")):
        raise ValueError("PACKAGE_IDENTITY_MISMATCH")
    return {
        "Distribution - Placement (metadata)": {
            "name": metadata["name"], "version": metadata["version"],
            "declared_visibility": policy["visibility"], "target": policy["target"],
            "bundle_sha256": digest(data), "package_sha256": digest(nested),
            "outer_manifest_verified": len(outer_sums), "inner_manifest_verified": len(inner_sums),
            "download": {"archive_member": "step6-review/" + policy["download_member"],
                         "sha256": digest(download), "instructions": download.decode("utf-8")},
        },
        "Discoverability - Ranking (SEO)": {
            "public_listing": "NOT_ASSESSED", "indexing": "NOT_APPLICABLE",
            "ranking": "NOT_APPLICABLE", "exposure": "NOT_PERFORMED",
        },
        "Orchestration - Synthesis (output)": {"verification": "VERIFIED_PRIVATE_PREVIEW"},
    }
