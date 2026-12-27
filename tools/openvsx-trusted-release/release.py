#!/usr/bin/env python3
"""drbt bounded Open VSX successor release: one approved artifact, no rebuild."""
import hashlib, json, os, pathlib, subprocess, sys, tempfile, zipfile
from urllib.request import Request, urlopen
from urllib.error import HTTPError
IDENTITY = 'life-tech.drbt@0.4.5'
ARTIFACT_SHA = 'eec58bb8cd913b97d2d2e394880db1947cfe859c7e09c209e46ff3b835407329'
ICON_SHA = 'aa2cadb52c585176e5ff111cb357e24dc040cbaeeb77bed04483d6fffa2e4c45'
MS = 'https://life-tech.gallerycdn.vsassets.io/extensions/life-tech/drbt/0.4.5/1798386433021/Microsoft.VisualStudio.Services.VSIXPackage'
OVSX = 'https://open-vsx.org/api/life-tech/drbt/0.4.5'
ROOT = pathlib.Path(__file__).resolve().parent

def require(condition, reason):
    if not condition: raise RuntimeError(reason)

def digest(data): return hashlib.sha256(data).hexdigest()

def inspect(path):
    require(digest(path.read_bytes()) == ARTIFACT_SHA, 'VSIX_DIGEST_MISMATCH')
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('extension/package.json'))
        require((m['publisher'],m['name'],m['version'])==('life-tech','drbt','0.4.5'), 'IDENTITY_MISMATCH')
        require(digest(z.read('extension/'+m['icon'])) == ICON_SHA,'ICON_DIGEST_MISMATCH')

def verified_artifact(path):
    subprocess.run(['curl','--fail','--silent','--show-error','--compressed','--proto','=https','--max-time','30','--output',str(path),MS],check=True)
    inspect(path)

def check_first_attempt():
    require(os.environ.get('GITHUB_REPOSITORY')=='TitaniumShinobi/drbt', 'REPOSITORY_MISMATCH')
    require(os.environ.get('GITHUB_REF')=='refs/heads/main','REF_MISMATCH')
    require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','NO_REPEAT_ATTEMPT')
    raw=subprocess.check_output(['gh','api','repos/TitaniumShinobi/drbt/actions/workflows/drbt-openvsx-release.yml/runs?event=workflow_dispatch&per_page=100'])
    runs=json.loads(raw)
    require(runs['total_count']==1 and len(runs['workflow_runs'])==1 and str(runs['workflow_runs'][0]['id'])==os.environ.get('GITHUB_RUN_ID'),'PRIOR_RUN_RECONCILE_ONLY')
    try:
        with urlopen(Request(OVSX,headers={'Accept':'application/json'}),timeout=15):
            raise RuntimeError('EXACT_VERSION_EXISTS_RECONCILE_ONLY')
    except HTTPError as exc:
        require(exc.code==404 and json.loads(exc.read(65536)).get('error')=='Extension not found: life-tech.drbt 0.4.5','EXACT_VERSION_NOT_ESTABLISHED')

def main():
    require(sys.argv[1:] in (['verify'],['publish']), 'UNSUPPORTED_COMMAND')
    with tempfile.TemporaryDirectory(prefix='drbt-openvsx-') as tmp:
        path=pathlib.Path(tmp)/'drbt-0.4.5.vsix'
        verified_artifact(path)
        print(json.dumps({'identity':IDENTITY,'artifact_sha256':ARTIFACT_SHA,'icon_sha256':ICON_SHA,'artifact_verified':True}),flush=True)
        if sys.argv[1]=='verify': return
        check_first_attempt()
        # Provider issues a minutes-long extension-scoped token to this registered CI workflow.
        # No PAT, no credentials persisted, and never retry an uncertain provider write.
        executable=ROOT/'node_modules/.bin/ovsx'
        require(executable.exists(),'PINNED_CLI_NOT_INSTALLED')
        for key in ('OVSX_PAT','OVSX_ID_TOKEN','OVSX_REGISTRATION_CODE'):
            require(not os.environ.get(key),'UNEXPECTED_EXTERNAL_CREDENTIAL')
        print('NATIVE_RELEASE_SUBMISSION_STARTED',flush=True)
        transport_env={k:v for k,v in os.environ.items() if k not in ('GH_TOKEN','GITHUB_TOKEN')}
        subprocess.run([str(executable),'publish',str(path),'--trusted-publishing'],check=True,env=transport_env)
        print('NATIVE_RELEASE_SUBMISSION_RETURNED',flush=True)
if __name__=='__main__': main()
