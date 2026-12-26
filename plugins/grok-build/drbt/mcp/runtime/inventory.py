"""Read-only inventory of a reviewed VSIX; no extraction or execution."""
import collections, hashlib, io, json, re, stat, sys, zipfile
from xml.etree import ElementTree as ET
class SafeTree(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError('doctype not allowed')
data = sys.stdin.buffer.read(64*1024*1024+1)
if len(data) > 64*1024*1024:
    raise ValueError('oversize archive')
with zipfile.ZipFile(io.BytesIO(data)) as z:
    entries = z.infolist()
    counts = collections.Counter(x.orig_filename for x in entries)
    manifest = [x for x in entries if x.orig_filename == 'extension.vsixmanifest']
    if len(manifest) != 1:
        raise ValueError('ambiguous manifest')
    with z.open(manifest[0]) as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError('oversize manifest')
    root = ET.fromstring(raw, parser=ET.XMLParser(target=SafeTree()))
    ns = root.tag.removesuffix('PackageManifest')
    if ns not in ('','{http://schemas.microsoft.com/developer/vsx-schema/2011}'):
        raise ValueError('manifest namespace')
    ids = root.findall(f'{ns}Metadata/{ns}Identity')
    if len(ids) != 1: raise ValueError('manifest identity')
    identity = dict((k, ids[0].get(a)) for k,a in [('publisher','Publisher'),('name','Id'),('version','Version')])
    if not all(identity.values()): raise ValueError('missing identity')
    targets = sorted({x.get('Id') for x in root.findall(f'{ns}Installation/{ns}InstallationTarget') if x.get('Id')})
    unsafe = sorted({x.orig_filename for x in entries if x.orig_filename.startswith('/') or re.match(r'^[A-Za-z]:',x.orig_filename) or '\\' in x.orig_filename or set(x.orig_filename.split('/')) & {'.','..'} or (x.create_system == 3 and stat.S_ISLNK(x.external_attr >> 16))})
print(json.dumps(dict(schema='drbt.vsix-inventory/v1',identity=identity,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),manifest_targets=targets,duplicate_paths=sorted(k for k,n in counts.items() if n>1),unsafe_paths=unsafe),sort_keys=True,separators=(',',':')))
