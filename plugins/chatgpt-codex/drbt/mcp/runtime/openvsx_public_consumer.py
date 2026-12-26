"""Anonymous consumer-only extension of the pinned publication reader.
Recognizes actual public downloadable metadata and the official exact Eclipse CDN
redirect. No publishing authority, credentials, proxy or arbitrary redirect.
"""
import hashlib, http.client, os, pathlib, runpy, signal, ssl, time, urllib.parse
BASE=pathlib.Path(__file__).with_name("openvsx_public.py")
PIN="e71aa456420fe1bcd2dabfee7ee843b512e453202ad39d0457c743e41839b693"
source=BASE.read_bytes()
if hashlib.sha256(source).hexdigest()!=PIN:raise ValueError("OPENVSX_PUBLIC_BASE_PIN_MISMATCH")
base={"__file__":str(BASE),"__name__":"pinned_openvsx_public"};exec(compile(source,str(BASE),"exec"),base)
require=base["require"];sha=base["sha"];ORIGIN=base["ORIGIN"];MAX_ARCHIVE=base["MAX_ARCHIVE"]
Refusal=base["Refusal"]
CDN="openvsx.eclipsecontent.org"

def exact_cdn(location,target):
    u=urllib.parse.urlsplit(location or "")
    expected="/"+"/".join(target[k] for k in ("namespace","name","version"))+"/"+target["namespace"]+"."+target["name"]+"-"+target["version"]+".vsix"
    require(u.scheme=="https" and u.netloc==CDN and u.path==expected and not u.query and not u.fragment,
            "OPENVSX_PUBLIC_CDN_REDIRECT_NOT_ADMITTED")
    return expected

class PublicReader(base["PublicReader"]):
    def lookup_exact(self, scope):
        self.scope(scope);data=self.json(self.path)
        if data is None:return {"status":"ABSENT_PUBLIC_ONLY",**self.target,"published":False}
        require(all(data.get(k)==v for k,v in self.target.items()) and data.get("targetPlatform") in (None,"universal"),"OPENVSX_PUBLIC_METADATA_IDENTITY")
        require(type(data.get("files")) is dict and data["files"].get("download")==ORIGIN+self.download,"OPENVSX_PUBLIC_DOWNLOAD_NOT_ADMITTED")
        review=data.get("reviewStatus")
        require(review in (None,"published","under_review","rejected"),"OPENVSX_PUBLIC_REVIEW_STATUS_UNKNOWN")
        # This only establishes signed-out consumer visibility, never private reviewer approval.
        visible=(data.get("downloadable") is True and data.get("verified") is True and
                 review in (None,"published") and data.get("active") is not False and data.get("removed") is not True)
        self.current={"status":"FOUND",**self.target,"published":visible,"archive_ref":sha((ORIGIN+self.download).encode()),
                      "review_status_observed":review}
        return dict(self.current)
    def read_exact_archive(self,scope,listing):
        self.scope(scope);require(self.current is not None and listing==self.current and listing["published"] is True,"OPENVSX_PUBLIC_ARCHIVE_REFERENCE")
        # Injected synthetic transports retain the original fixed reader seam and cannot access the live CDN.
        if type(self.transport) is not base["FixedHttpsGet"]:
            return super().read_exact_archive(scope,listing)
        require(not any(k in os.environ for k in ("SSLKEYLOGFILE","sslkeylogfile","SSL_CERT_FILE","SSL_CERT_DIR","HTTPS_PROXY","HTTP_PROXY","ALL_PROXY","https_proxy","http_proxy","all_proxy")),"OPENVSX_PUBLIC_AMBIENT_NETWORK_CONFIG")
        remaining=self.deadline-time.monotonic();require(remaining>0 and signal.getitimer(signal.ITIMER_REAL)[0]==0,"OPENVSX_PUBLIC_DEADLINE_CONTEXT")
        previous=signal.getsignal(signal.SIGALRM)
        def expired(*args):raise Refusal("OPENVSX_PUBLIC_DEADLINE")
        signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,remaining)
        connection=None;response=None
        try:
            context=ssl.create_default_context();require(context.check_hostname and context.verify_mode==ssl.CERT_REQUIRED,"OPENVSX_PUBLIC_TLS_REQUIRED")
            def get(host,path):
                nonlocal connection,response
                if response is not None:response.close()
                if connection is not None:connection.close()
                timeout=self.deadline-time.monotonic();require(timeout>0,"OPENVSX_PUBLIC_DEADLINE")
                connection=http.client.HTTPSConnection(host,443,timeout=timeout,context=context)
                self.calls+=1;self.transport.entries+=1
                connection.request("GET",path,headers={"Accept":"application/octet-stream","Accept-Encoding":"identity","Connection":"close"})
                response=connection.getresponse()
            get("open-vsx.org",self.download)
            if response.status==302:
                locations=[v for k,v in response.getheaders() if k.lower()=="location"]
                require(len(locations)==1,"OPENVSX_PUBLIC_CDN_REDIRECT_NOT_ADMITTED")
                path=exact_cdn(locations[0],self.target);get(CDN,path)
            require(response.status==200,"OPENVSX_PUBLIC_ARCHIVE_NOT_OBSERVED")
            require(response.getheader("Content-Encoding","identity")=="identity","OPENVSX_PUBLIC_ENCODING")
            raw=response.read(self.expected_bytes+1)
            require(len(raw)==self.expected_bytes,"OPENVSX_PUBLIC_ARCHIVE_LIMIT")
            self.last_archive={"entity_bytes":len(raw),"entity_sha256":sha(raw),"content_encoding":"identity","decoded_bytes":len(raw),"decoded_sha256":sha(raw)}
            return raw
        finally:
            try:
                if response:response.close()
                if connection:connection.close()
            finally:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)
