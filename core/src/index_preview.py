"""Build one self-contained Chronos index fixture without provider access."""

import ctypes
import errno
import html
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote
from uuid import uuid4
from xml.etree import ElementTree

SCHEMA = "drbt.step2.index-preview/v1"
PLATFORMS = {
    "macos": "macOS", "windows": "Windows", "linux": "Linux",
    "ios": "iOS", "android": "Android",
}
TITLE = "Chronos | Index preview"
DESCRIPTION = "Offline Chronos index preview with synthetic platform routes."
MAX_INPUT = 16 * 1024
MAX_OUTPUT = 64 * 1024
EFFECTS = dict.fromkeys(
    ("network_requests", "provider_calls", "account_changes", "deployments",
     "uploads", "publications", "package_execution", "browser_launches"), 0
)


class Refusal(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def fields(value, *keys):
    require(type(value) is dict and value.keys() == set(keys), "INVALID_MANIFEST")


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "DUPLICATE_KEY")
    return result


def normalized(value):
    # Inspect common encodings without interpreting the value as executable markup.
    def escape(match):
        return chr(int(next(group for group in match.groups() if group), 16))

    for _ in range(8):
        decoded = html.unescape(unquote(value))
        decoded = re.sub(
            r"\\(?:u\{([0-9a-fA-F]{1,6})\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))",
            escape, decoded,
        ).replace(r"\/", "/")
        decoded = unicodedata.normalize("NFKC", decoded).casefold()
        if decoded == value:
            return decoded
        value = decoded
    raise Refusal("ENCODING_LIMIT")


def reject_private(value, blocked):
    if isinstance(value, str):
        normalized_value = normalized(value)
        require(not any(token in normalized_value for token in blocked), "PRIVATE_PACKAGE_EXPOSURE")
    elif isinstance(value, dict):
        for key, item in value.items():
            reject_private(key, blocked)
            reject_private(item, blocked)
    elif isinstance(value, list):
        for item in value:
            reject_private(item, blocked)


def validate(manifest, policy):
    fields(manifest, "schema", "product", "evaluation", "private_package",
           "metadata", "showcase", "routes")
    private = manifest["private_package"]
    fields(private, "url", "filename")
    name, url = private["filename"], private["url"]
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{7,199}", name)
            and isinstance(url, str) and len(url) <= 1024, "INVALID_PRIVATE_PACKAGE")
    require(re.fullmatch(r"https://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
                         r"(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*)+",
                         url) and url.rsplit("/", 1)[-1] == name, "INVALID_PRIVATE_PACKAGE")

    blocked = tuple(map(normalized, (url, name, Path(policy["package_member"]).name)))
    reject_private({key: value for key, value in manifest.items() if key != "private_package"}, blocked)
    expected_evaluation = {key: policy[key] for key in ("name", "version", "package_sha256")}
    require(manifest["schema"] == SCHEMA and manifest["product"] == "Chronos"
            and manifest["evaluation"] == expected_evaluation, "PRODUCT_METADATA_MISMATCH")
    showcase = manifest["showcase"]
    require(showcase is None or (isinstance(showcase, str) and 0 < len(showcase) <= 500
            and showcase.isprintable() and showcase.strip()), "INVALID_SHOWCASE")

    metadata = manifest["metadata"]
    fields(metadata, "title", "description", "canonical", "sitemap")
    require(metadata["title"] == TITLE and metadata["description"] == DESCRIPTION,
            "PAGE_METADATA_MISMATCH")
    canonical = metadata["canonical"]
    require(isinstance(canonical, str) and len(canonical) <= 256
            and re.fullmatch(r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.invalid/chronos/",
                             canonical), "INVALID_SYNTHETIC_CANONICAL")
    require(metadata["sitemap"] == [canonical], "SITEMAP_CANONICAL_MISMATCH")

    routes = manifest["routes"]
    require(type(routes) is dict and routes and routes.keys() <= PLATFORMS.keys()
            and all(route == "#fixture-" + platform for platform, route in routes.items()),
            "INVALID_FIXTURE_ROUTE")
    return blocked


def render(manifest, root, bounded_file):
    canonical = manifest["metadata"]["canonical"]
    routes = manifest["routes"]
    options = "\n".join(
        f'<option value="{key}" data-route="{routes[key]}">{label}</option>'
        for key, label in PLATFORMS.items() if key in routes
    )
    targets = "\n".join(
        f'<li id="fixture-{key}">{label} fixture destination</li>'
        for key, label in PLATFORMS.items() if key in routes
    )
    showcase = html.escape(manifest["showcase"] or "Approved showcase copy and artwork pending.")
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>{TITLE}</title>
  <meta name="description" content="{DESCRIPTION}">
  <link rel="canonical" href="{canonical}">
  <link rel="stylesheet" href="styles.css">
  <script src="platform.js" defer></script>
</head>
<body>
<main>
  <header>
    <h1>Chronos</h1>
    <p>Private offline preview. Platform choices lead to synthetic fixtures only.</p>
  </header>
  <div class="layout">
    <section class="panel" aria-labelledby="showcase">
      <h2 id="showcase">Showcase</h2>
      <p>{showcase}</p>
    </section>
    <section class="panel" aria-labelledby="routes">
      <h2 id="routes">Platform routes</h2>
      <label for="platform">Choose a platform</label>
      <select id="platform" aria-describedby="platform-status">
        <option value="">Select a platform</option>
        {options}
      </select>
      <p id="platform-status" role="status">Choose a platform to inspect its fixture route.</p>
      <a id="platform-route" hidden></a>
      <ul class="fixture-list">{targets}</ul>
    </section>
  </div>
</main>
</body>
</html>
"""
    sitemap = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    ElementTree.SubElement(ElementTree.SubElement(sitemap, "url"), "loc").text = canonical
    assets = root / "core/public/index-preview"
    return {
        "index.html": page.encode(),
        "styles.css": bounded_file(assets / "styles.css", MAX_INPUT),
        "platform.js": bounded_file(assets / "platform.js", MAX_INPUT),
        "sitemap-candidate.xml": ElementTree.tostring(sitemap, encoding="utf-8", xml_declaration=True),
    }


def exclusive_rename():
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "darwin":
        return libc.renameatx_np, 4  # RENAME_EXCL
    if sys.platform == "linux" and hasattr(libc, "renameat2"):
        return libc.renameat2, 1  # RENAME_NOREPLACE
    raise Refusal("ATOMIC_OUTPUT_UNAVAILABLE")


def write_bundle(output, files):
    rename, flags = exclusive_rename()
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int

    path = Path(output)
    require(path.name and ".." not in path.parts and len(os.fsencode(output)) <= 4096,
            "INVALID_OUTPUT_PATH")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent = os.open(path.anchor or ".", directory_flags)
    try:
        for part in path.parent.parts[1 if path.is_absolute() else 0:]:
            child = os.open(part, directory_flags, dir_fd=parent)
            os.close(parent)
            parent = child
        try:
            os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise Refusal("OUTPUT_EXISTS")

        stage = ".drbt-index-" + uuid4().hex
        os.mkdir(stage, 0o700, dir_fd=parent)
        published = False
        try:
            directory = os.open(stage, directory_flags, dir_fd=parent)
            try:
                for name, data in files.items():
                    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
                    with os.fdopen(fd, "wb") as out:
                        out.write(data)
                        out.flush()
                        os.fsync(out.fileno())
                os.fsync(directory)
                if rename(parent, os.fsencode(stage), parent, os.fsencode(path.name), flags):
                    code = ctypes.get_errno()
                    if code in (errno.EEXIST, errno.ENOTEMPTY):
                        raise Refusal("OUTPUT_EXISTS")
                    raise OSError(code, os.strerror(code))
                published = True
            finally:
                try:
                    if not published:
                        for name in os.listdir(directory):
                            os.unlink(name, dir_fd=directory)
                finally:
                    os.close(directory)
        finally:
            if not published:
                os.rmdir(stage, dir_fd=parent)
    finally:
        os.close(parent)


def prepare(root, manifest_path, output, policy, bounded_file, encode, sha):
    raw = bounded_file(manifest_path, MAX_INPUT)
    try:
        manifest = json.loads(raw, object_pairs_hook=unique_object)
        blocked = validate(manifest, policy)
        files = render(manifest, root, bounded_file)
        rules = {"destinations": "local fixture fragments", "routes": manifest["routes"]}
        receipt = {
            "schema": "drbt.step2.index-preview.receipt/v1",
            "status": "PASS",
            "scope": "OFFLINE_FIXTURE",
            "authority": None,
            "integrations": {"AUTH": "UNAVAILABLE_NOT_INTEGRATED", "AUTO": "UNAVAILABLE_NOT_INTEGRATED"},
            "effects": EFFECTS,
            "manifest_sha256": sha(raw),
            "route_rules": rules,
            "route_rules_sha256": sha(encode(rules)),
            "output_sha256": {name: sha(data) for name, data in files.items()},
        }
        receipt["receipt_sha256"] = sha(encode(receipt))
        files["receipt.json"] = encode(receipt)
        require(sum(map(len, files.values())) <= MAX_OUTPUT, "OUTPUT_LIMIT")
        for data in files.values():
            reject_private(data.decode(), blocked)
    except Refusal:
        raise
    except (ValueError, RecursionError) as error:
        raise Refusal("INVALID_MANIFEST_OR_ASSET") from error
    write_bundle(output, files)
    return receipt
