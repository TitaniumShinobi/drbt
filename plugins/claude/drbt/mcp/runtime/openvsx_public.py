"""Anonymous fixed-origin Open VSX GET reader; never a publisher permission port."""
import hashlib
import http.client
import json
import math
import os
import re
import signal
import ssl
import threading
import time
import zlib

ORIGIN = "https://open-vsx.org"
MAX_METADATA = 512*1024
MAX_ARCHIVE = 64*1024*1024
DEADLINE_SECONDS = 15

class Refusal(ValueError): pass

def require(value, reason):
    if not value: raise Refusal(reason)

def sha(data): return hashlib.sha256(data).hexdigest()

def unique(pairs):
    result = {}
    for key,value in pairs:
        require(key not in result, "OPENVSX_PUBLIC_DUPLICATE_JSON")
        result[key] = value
    return result

class FixedHttpsGet:
    """Direct TLS, no proxy/session/credential state and one attempt per GET."""
    def __init__(self, allowed_paths):
        self.entries = 0; self.allowed_paths = frozenset(allowed_paths)
    def get(self, path, limit, deadline):
        require(path in self.allowed_paths and limit in (MAX_METADATA,MAX_ARCHIVE) and path.startswith("/api/") and "#" not in path and "\r" not in path and "\n" not in path,
                "OPENVSX_PUBLIC_PATH")
        require(not any(k in os.environ for k in ("SSLKEYLOGFILE","sslkeylogfile","SSL_CERT_FILE","SSL_CERT_DIR","HTTPS_PROXY","HTTP_PROXY","ALL_PROXY","https_proxy","http_proxy","all_proxy")),
                "OPENVSX_PUBLIC_AMBIENT_NETWORK_CONFIG")
        require(threading.current_thread() is threading.main_thread() and signal.getitimer(signal.ITIMER_REAL)[0] == 0,
                "OPENVSX_PUBLIC_DEADLINE_CONTEXT")
        remaining = deadline - time.monotonic()
        require(math.isfinite(remaining) and remaining > 0, "OPENVSX_PUBLIC_DEADLINE")
        previous = signal.getsignal(signal.SIGALRM)
        def expired(signum, frame): raise Refusal("OPENVSX_PUBLIC_DEADLINE")
        signal.signal(signal.SIGALRM, expired); signal.setitimer(signal.ITIMER_REAL, remaining)
        connection = None; response = None
        try:
            context = ssl.create_default_context()
            require(context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED, "OPENVSX_PUBLIC_TLS_REQUIRED")
            connection = http.client.HTTPSConnection("open-vsx.org", 443, timeout=remaining, context=context)
            self.entries += 1
            connection.request("GET", path, headers={"Accept":"application/json" if limit==MAX_METADATA else "application/octet-stream",
                "Accept-Encoding":"gzip, identity", "User-Agent":"drbt-anonymous-readback/1", "Connection":"close"})
            response = connection.getresponse()
            status = response.status
            require(type(status) is int, "OPENVSX_PUBLIC_HTTP_STATUS")
            if status != 200:
                return {"status":status, "body":b"", "entity_bytes":0, "entity_sha256":sha(b""), "encoding":"not-read"}
            headers = response.getheaders()
            enc = [v.strip().lower() for k,v in headers if k.lower()=="content-encoding"]
            lengths = [v.strip() for k,v in headers if k.lower()=="content-length"]
            require(len(enc)<=1 and (not enc or enc[0] in ("gzip","identity")), "OPENVSX_PUBLIC_ENCODING")
            require(len(lengths)<=1 and (not lengths or (lengths[0].isdigit() and int(lengths[0])<=limit)), "OPENVSX_PUBLIC_ENTITY_LIMIT")
            compressed = bool(enc and enc[0]=="gzip"); decoder = zlib.decompressobj(16+zlib.MAX_WBITS) if compressed else None
            body = bytearray(); entity = 0; entity_hash = hashlib.sha256()
            while True:
                require(time.monotonic()<deadline, "OPENVSX_PUBLIC_DEADLINE")
                part = response.read1(65536)
                if not part: break
                entity += len(part); require(entity<=limit, "OPENVSX_PUBLIC_ENTITY_LIMIT"); entity_hash.update(part)
                try: decoded = decoder.decompress(part, limit-len(body)+1) if decoder else part
                except zlib.error: raise Refusal("OPENVSX_PUBLIC_GZIP_INVALID") from None
                body.extend(decoded); require(len(body)<=limit, "OPENVSX_PUBLIC_DECODED_LIMIT")
                if decoder: require(not decoder.unused_data and not decoder.unconsumed_tail, "OPENVSX_PUBLIC_GZIP_TRAILING_OR_LIMIT")
            require(not lengths or int(lengths[0])==entity, "OPENVSX_PUBLIC_ENTITY_TRUNCATED")
            if decoder: require(decoder.eof and not decoder.unused_data, "OPENVSX_PUBLIC_GZIP_INCOMPLETE")
            return {"status":status,"body":bytes(body),"entity_bytes":entity,"entity_sha256":entity_hash.hexdigest(),"encoding":"gzip" if compressed else "identity"}
        finally:
            try:
                if response is not None: response.close()
            finally:
                try:
                    if connection is not None: connection.close()
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0); signal.signal(signal.SIGALRM, previous)

class PublicReader:
    """R4-compatible read-only methods; injection is internal to deterministic tests."""
    def __init__(self, prepared, transport=None):
        listing = prepared["listing"]
        self.target = {"namespace":listing["publisher"],"name":listing["name"],"version":listing["version"]}
        require(all(isinstance(self.target[k],str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", self.target[k]) for k in ("namespace","name"))
                and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",self.target["version"]), "OPENVSX_PUBLIC_IDENTITY")
        self.expected_sha = prepared["artifact_sha256"]; self.expected_bytes = prepared["artifact_bytes"]
        self.path = "/api/"+"/".join(self.target.values())
        self.download = self.path+"/file/"+self.target["namespace"]+"."+self.target["name"]+"-"+self.target["version"]+".vsix"
        self.search_path="/api/-/search?query="+self.target["namespace"]+"."+self.target["name"]+"&size=20&offset=0&targetPlatform=universal"
        self.transport = transport if transport is not None else FixedHttpsGet((self.path,self.download,self.search_path))
        self.calls = 0; self.deadline = time.monotonic()+DEADLINE_SECONDS; self.current = None; self.last_archive = None
    def scope(self, value):
        require(all(value.get(k)==v for k,v in self.target.items()) and value.get("artifact_sha256")==self.expected_sha,
                "OPENVSX_PUBLIC_SCOPE")
    def get(self, path, limit):
        self.calls += 1
        result = self.transport.get(path, limit, self.deadline)
        require(type(result) is dict and type(result.get("status")) is int, "OPENVSX_PUBLIC_HTTP_RESULT")
        if 300<=result["status"]<400: raise Refusal("OPENVSX_PUBLIC_REDIRECT_NOT_ADMITTED")
        require(result["status"] in (200,404), "OPENVSX_PUBLIC_HTTP_NOT_OBSERVED")
        return result
    def json(self,path):
        result = self.get(path,MAX_METADATA)
        if result["status"]==404: return None
        require(type(result.get("body"))is bytes and len(result["body"])<=MAX_METADATA, "OPENVSX_PUBLIC_METADATA_LIMIT")
        def invalid(value): raise Refusal("OPENVSX_PUBLIC_JSON_NUMBER")
        value = json.loads(result["body"],object_pairs_hook=unique,parse_constant=invalid)
        require(type(value)is dict and "error"not in value, "OPENVSX_PUBLIC_METADATA")
        return value
    def lookup_exact(self, scope):
        self.scope(scope); data = self.json(self.path)
        if data is None: return {"status":"ABSENT_PUBLIC_ONLY",**self.target,"published":False}
        require(all(data.get(k)==v for k,v in self.target.items()) and data.get("targetPlatform") in (None,"universal"), "OPENVSX_PUBLIC_METADATA_IDENTITY")
        require(data.get("reviewStatus") in ("published","under_review","rejected"), "OPENVSX_PUBLIC_REVIEW_STATUS_UNKNOWN")
        require(type(data.get("files"))is dict and data["files"].get("download")==ORIGIN+self.download,
                "OPENVSX_PUBLIC_DOWNLOAD_NOT_ADMITTED")
        self.current={"status":"FOUND",**self.target,"published":data["reviewStatus"]=="published"and data.get("active")is not False and data.get("removed")is not True,
                      "archive_ref":sha((ORIGIN+self.download).encode())}
        return dict(self.current)
    def read_exact_archive(self, scope, listing):
        self.scope(scope); require(self.current is not None and listing==self.current and listing["published"]is True,"OPENVSX_PUBLIC_ARCHIVE_REFERENCE")
        result=self.get(self.download,MAX_ARCHIVE); require(result["status"]==200,"OPENVSX_PUBLIC_ARCHIVE_NOT_OBSERVED")
        require(type(result.get("body"))is bytes and len(result["body"])<=MAX_ARCHIVE,"OPENVSX_PUBLIC_ARCHIVE_LIMIT")
        self.last_archive={"entity_bytes":result["entity_bytes"],"entity_sha256":result["entity_sha256"],"content_encoding":result["encoding"],
                           "decoded_bytes":len(result["body"]),"decoded_sha256":sha(result["body"])}
        return result["body"]
    def observe_discovery(self,scope,listing):
        self.scope(scope); refreshed=self.lookup_exact(scope)
        require(refreshed==listing and refreshed.get("published")is True,"OPENVSX_PUBLIC_LISTING_CHANGED")
        result=self.json(self.search_path)
        require(result is not None and type(result.get("extensions"))is list and len(result["extensions"])<=20,"OPENVSX_PUBLIC_SEARCH_NOT_OBSERVED")
        found=[v for v in result["extensions"] if type(v)is dict and v.get("namespace")==self.target["namespace"]and v.get("name")==self.target["name"]]
        require(len(found)<=1,"OPENVSX_PUBLIC_SEARCH_AMBIGUOUS")
        if found: require(isinstance(found[0].get("version"),str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?",found[0]["version"])
                          and found[0].get("targetPlatform") in (None,"universal"),"OPENVSX_PUBLIC_SEARCH_IDENTITY")
        listed = bool(found and found[0]["version"]==self.target["version"])
        return {"listed":listed,"indexing_eligible":True if listed else None,"coverage":"FIRST_20_RESULTS_ONLY","observation":"EXACT_VERSION_FOUND_IN_WINDOW" if listed else "NOT_OBSERVED_IN_WINDOW","scope":"BOUNDED_REGISTRY_EXTENSION_SEARCH_ONLY","external_indexing":"NOT_OBSERVED","search_version":found[0]["version"]if found else None}
    def verify(self):
        record={"schema":"drbt.openvsx-public-readback/v1","status":"NOT_OBSERVED","identity":self.target,"expected_artifact_sha256":self.expected_sha,
                "publication_authorized":False,"production_authorized":False,"credential_disclosed":False,"remote_writes":0,"submissions":0,"publisher_permission":"NOT_VERIFIED"}
        scope={**self.target,"artifact_sha256":self.expected_sha}
        try:
            listing=self.lookup_exact(scope)
            if listing["status"]!="FOUND": record["reason"]="EXACT_VERSION_NOT_OBSERVED"
            elif not listing["published"]: record["reason"]="EXACT_VERSION_NOT_PUBLIC"
            else:
                data=self.read_exact_archive(scope,listing);record["archive"]=self.last_archive
                if sha(data)!=self.expected_sha or len(data)!=self.expected_bytes:
                    record.update(status="NOT_VERIFIED",reason="OPENVSX_PUBLIC_ARTIFACT_MISMATCH",exact_artifact_verified=False)
                else:
                    record["exact_artifact_verified"]=True;discovery=self.observe_discovery(scope,listing);record["discovery"]=discovery
                    record.update(status="PASS"if discovery["listed"]else"NOT_OBSERVED",reason="EXACT_PUBLIC_ARTIFACT_AND_REGISTRY_DISCOVERY"if discovery["listed"]else"REGISTRY_DISCOVERY_NOT_OBSERVED")
        except Exception as error:
            reason=str(error)if isinstance(error,Refusal)else"OPENVSX_PUBLIC_READ_NOT_VERIFIED"
            if not re.fullmatch(r"[A-Z_]{2,80}",reason):reason="OPENVSX_PUBLIC_READ_NOT_VERIFIED"
            record.update(status="NOT_VERIFIED",reason=reason)
        record["read_operations"]=self.calls;record["provider_calls"]=self.transport.entries;record["effects"]={"provider_calls":self.transport.entries,"remote_writes":0,"submissions":0,"credential_reads":0}
        return record
