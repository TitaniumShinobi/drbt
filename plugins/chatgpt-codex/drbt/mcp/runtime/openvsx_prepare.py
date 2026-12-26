"""Portable release preparation derived from the native drbt-openvsx package validator.

No credentials or connection authority; prepares the exact immutable request for
the protected native publishing engine. The source commit is a supplied binding,
not a claim that repository provenance has been validated.
"""
import hashlib, io, json, re, zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree
METADATA_LIMIT=65536
NAMESPACE="http://schemas.microsoft.com/developer/vsx-schema/2011"
NAMESPACE="{"+NAMESPACE+"}"
MAX_BYTES=64*1024*1024
def unique_object(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("DUPLICATE_JSON_FIELD")
        d[k]=v
    return d
def enc(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def text_metadata(package, key, limit):
    value = package.get(key)
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(character) < 32 or ord(character) == 127 for character in value)):
        raise ValueError("LISTING_METADATA_NOT_ADMISSIBLE")
    return value

def member_bytes(archive, name):
    with archive.open(name) as member:
        data = member.read(METADATA_LIMIT + 1)
    if not data or len(data) > METADATA_LIMIT:
        raise ValueError("LISTING_MEMBER_NOT_ADMISSIBLE")
    return data

def manifest_text(metadata, key):
    items = metadata.findall(NAMESPACE + key)
    if len(items) != 1 or len(items[0]):
        raise ValueError("LISTING_MANIFEST_MISMATCH")
    return items[0].text

def inspect_package(data, identity, inventory, duplicate_keys):
    if (inventory["identity"] != identity or inventory["duplicate_paths"] or inventory["unsafe_paths"]
            or inventory["manifest_targets"] != ["Microsoft.VisualStudio.Code"]):
        raise ValueError("VSIX_IDENTITY_OR_INVENTORY_MISMATCH")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest = ElementTree.fromstring(member_bytes(archive, "extension.vsixmanifest"))
        metadata = manifest.find(NAMESPACE + "Metadata")
        package = json.loads(member_bytes(archive, "extension/package.json"), object_pairs_hook=duplicate_keys)
        if not isinstance(package, dict) or any(package.get(key) != value for key, value in identity.items()):
            raise ValueError("LISTING_PACKAGE_IDENTITY_MISMATCH")
        display = text_metadata(package, "displayName", 256)
        description = text_metadata(package, "description", 1024)
        license_id = text_metadata(package, "license", 128)
        if (display != manifest_text(metadata, "DisplayName")
                or description != manifest_text(metadata, "Description")
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+-]{0,127}", license_id)):
            raise ValueError("LISTING_MANIFEST_MISMATCH")
        license_path = manifest_text(metadata, "License")
        if not isinstance(license_path, str) or not re.fullmatch(r"extension/[A-Za-z0-9._-]+", license_path):
            raise ValueError("LISTING_LICENSE_PATH_NOT_ADMISSIBLE")
        license_digest = sha(member_bytes(archive, license_path))
        engines = package.get("engines")
        if not isinstance(engines, dict):
            raise ValueError("LISTING_METADATA_NOT_ADMISSIBLE")
        engine = text_metadata(engines, "vscode", 128)
        entry = PurePosixPath(text_metadata(package, "main", 256))
        if entry.is_absolute() or ".." in entry.parts or not entry.parts:
            raise ValueError("VSIX_ENTRY_NOT_ADMISSIBLE")
        entry_info = archive.getinfo("extension/" + str(entry))
        if entry_info.is_dir() or entry_info.file_size == 0:
            raise ValueError("VSIX_ENTRY_NOT_ADMISSIBLE")
    return {"display_name": display, "description": description, "license": license_id,
            "license_sha256": license_digest, "vscode_engine": engine}

def prepare(data, inventory, source_commit, account_subject):
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_BYTES or not re.fullmatch(r"[a-f0-9]{40}",source_commit) or not re.fullmatch(r"github:[A-Za-z0-9-]{1,39}",account_subject):
        raise ValueError("INVALID_RELEASE_BINDING")
    identity=inventory["identity"]
    if not isinstance(identity,dict) or set(identity)!={"publisher","name","version"} or any(not isinstance(v,str) for v in identity.values()):
        raise ValueError("INVALID_RELEASE_IDENTITY")
    if not all(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}",identity[k]) for k in ("publisher","name")) or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",identity["version"]):
        raise ValueError("INVALID_RELEASE_IDENTITY")
    if inventory["sha256"]!=sha(data) or inventory["bytes"]!=len(data):
        raise ValueError("ARTIFACT_CHANGED")
    listing=inspect_package(data,identity,inventory,unique_object)
    base={"schema":"drbt.immutable-release/v1","publisher":identity["publisher"],"extension":identity["name"],"version":identity["version"],"artifact_sha256":sha(data),"channel":"open-vsx","visibility":"public","source_commit":source_commit}
    req={**base,"operation_id":"drbt-"+sha(enc(base))[:48]}
    out={"schema":"drbt.portable-openvsx-plan/v1","status":"PREPARED","destination":"open-vsx.org","listing":{**identity,**listing},"artifact_sha256":sha(data),"artifact_bytes":len(data),"account_subject":account_subject,"immutable_request":req,"immutable_request_sha256":sha(enc(req)),"source_provenance":"NOT_VERIFIED","publisher_connection":"NOT_VERIFIED","publication_authorized":False,"effects":{"provider_calls":0,"submissions":0,"remote_writes":0}}
    return {**out,"receipt_sha256":sha(enc(out))}
