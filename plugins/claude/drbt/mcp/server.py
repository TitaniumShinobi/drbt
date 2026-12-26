"""Portable drbt prerelease candidate: inventory, release preparation, protected native owner handoff."""
import hashlib,json,os,stat,subprocess,sys,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,limit):
    p=Path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode) or a.st_size>limit:raise ValueError('FILE_NOT_ADMISSIBLE')
        b=f.read(limit+1);z=os.fstat(f.fileno())
        if len(b)!=a.st_size or (a.st_ino,a.st_mtime_ns,a.st_ctime_ns)!=(z.st_ino,z.st_mtime_ns,z.st_ctime_ns):raise ValueError('FILE_CHANGED')
        return b
def config():
    c=json.loads(read(ROOT/'release.json',65536))
    for name,pin in c['pins'].items():
        p=(ROOT/name).resolve(strict=True)
        if ROOT not in p.parents or sha(read(p,64*1024*1024))!=pin:raise ValueError('RUNTIME_PIN_MISMATCH')
    return c
def inventory(c,b):
    p=subprocess.run([sys.executable,'-IB',str(ROOT/'runtime/inventory.py')],input=b,capture_output=True,timeout=20,env={'PATH':os.defpath,'LANG':'C'})
    if p.returncode:raise ValueError('NATIVE_INVENTORY_REFUSED')
    o=json.loads(p.stdout)
    if o['sha256']!=sha(b) or o['bytes']!=len(b):raise ValueError('ARTIFACT_MISMATCH')
    body={'status':'VERIFIED_INVENTORY','scope':'PORTABLE_READONLY_PRERELEASE','output':o,'realization_source_sha256':c['pins']['runtime/inventory.py'],'provider_writes':0,'submissions':0,'publication_authority':False}
    return {**body,'receipt_sha256':sha((json.dumps(body,sort_keys=True,separators=(',',':'))+'\n').encode())}
TOOLS=[
    ('drbt_permissions','Review prerelease capabilities. No live publishing connection or authority. ',{}),
    ('drbt_preview','Inspect the bundled public drbt release using the native read-only inventory implementation.',{}),
    ('drbt_inspect_vsix','Inspect a local VSIX only if the user explicitly selected that exact file. No extraction, execution, or upload.',{'artifact_path':{'type':'string'}}),
    ('drbt_verify_public_openvsx','Verify the exact bundled public release through anonymous Open VSX readback; no upload.',{}),
    ('drbt_prepare_openvsx','Prepare an exact user-selected VSIX for Open VSX. Supply publisher account and source commit; never include credentials. No external write or publication authority.',{'artifact_path':{'type':'string'},'source_commit':{'type':'string'},'account_subject':{'type':'string'}}),
    ('drbt_stage_openvsx_owner_request','Retain the exact plan for a user-requested public release and identify the protected native owner handoff. No token, account signin, or provider write in MCP.',{'artifact_path':{'type':'string'},'source_commit':{'type':'string'},'account_subject':{'type':'string'}})
]
def exact_artifact(path):
    p=Path(path)
    if not p.is_absolute() or p.resolve(strict=True)!=p or p.suffix.lower()!='.vsix':raise ValueError('ARTIFACT_NOT_ADMISSIBLE')
    return p,read(p,64*1024*1024)
def native_install_status():
    trust=Path('/usr/local/etc/drbt/portable-openvsx.json')
    try:
        for p in (trust,*trust.parents):
            s=p.lstat()
            if s.st_uid!=0 or s.st_mode&0o022 or p.is_symlink():return 'NATIVE_TRUST_NOT_VERIFIED'
        c=json.loads(read(trust,65536));root=Path(c['installation_root'])
        # A local handoff cannot grant publication authority; the foreground native
        # program independently checks the entire root-owned closure before dispatch.
        entry=root/'native/portable-openvsx/owner_session.py'
        pin=c['files']['native/portable-openvsx/owner_session.py']
        if not root.is_absolute() or entry.resolve(strict=True)!=entry or sha(read(entry,1024*1024))!=pin:return 'NATIVE_TRUST_NOT_VERIFIED'
        for p in (entry,*entry.parents):
            s=p.lstat()
            if s.st_uid!=0 or s.st_mode&0o022 or p.is_symlink():return 'NATIVE_TRUST_NOT_VERIFIED'
        return 'NATIVE_ENTRY_DISCOVERED_FULL_ADMISSION_PENDING'
    except (OSError,ValueError,TypeError,KeyError):return 'NATIVE_INSTALLATION_NOT_PROVISIONED'
def stage_plan(plan):
    root=Path.home()/'.local/state/drbt/portable-requests'
    root.mkdir(mode=0o700,parents=True,exist_ok=True);s=root.lstat()
    if root.resolve()!=root or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:raise ValueError('PRIVATE_STATE_REQUIRED')
    data=(json.dumps(plan,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()
    path=root/(plan['immutable_request_sha256']+'.json')
    try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    except FileExistsError:
        if read(path,65536)!=data or path.stat().st_uid!=os.getuid() or stat.S_IMODE(path.stat().st_mode)!=0o600:raise ValueError('RETAINED_PLAN_MISMATCH')
    else:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    return {'status':'WAITING_PROTECTED_NATIVE_OWNER_SESSION','plan':plan,'plan_path':str(path),'native_installation':native_install_status(),'publication_authority':False,'remote_writes':0,'submissions':0}
def call(name,args):
    c=config()
    if name=='drbt_permissions' and args=={}:
        return {'status':'PERMISSIONS','read_only':['approved public artifact inventory','explicitly selected local VSIX inventory','anonymous public Open VSX verification','exact release preparation'],'protected_owner_handoff':native_install_status(),'live_publication':'protected native owner session required; MCP cannot submit','publication_authority':False}
    if name in ('drbt_prepare_openvsx','drbt_stage_openvsx_owner_request'):
        if set(args)!={'artifact_path','source_commit','account_subject'}:raise ValueError('EXPLICIT_RELEASE_BINDINGS_REQUIRED')
        path,data=exact_artifact(args['artifact_path']);out=inventory(c,data)['output']
        if 'runtime/openvsx_prepare.py' not in c['pins']:raise ValueError('PREPARATION_RUNTIME_PIN_REQUIRED')
        mod=runpy.run_path(str(ROOT/'runtime/openvsx_prepare.py'))
        plan=mod['prepare'](data,out,args['source_commit'],args['account_subject'])
        return stage_plan(plan) if name=='drbt_stage_openvsx_owner_request' else plan
    if name=='drbt_inspect_vsix':
        if set(args)!={'artifact_path'}:raise ValueError('EXPLICIT_ARTIFACT_REQUIRED')
        p=Path(args['artifact_path'])
        if not p.is_absolute() or p.resolve(strict=True)!=p or p.suffix.lower()!='.vsix':raise ValueError('ARTIFACT_NOT_ADMISSIBLE')
        return inventory(c,read(p,64*1024*1024))
    if args:raise ValueError('INVALID_ARGUMENTS')
    b=read(ROOT/c['artifact'],64*1024*1024)
    if name=='drbt_preview':return inventory(c,b)
    if name=='drbt_verify_public_openvsx':
        o=inventory(c,b)['output'];expected={'listing':o['identity'],'artifact_sha256':o['sha256'],'artifact_bytes':o['bytes']}
        m=runpy.run_path(str(ROOT/'runtime/openvsx_public_consumer.py'));return m['PublicReader'](expected).verify()
    raise ValueError('UNSUPPORTED_TOOL')
def handle(m,p):
    if m=='initialize':return {'protocolVersion':p.get('protocolVersion','2024-11-05'),'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'drbt','version':'0.1.1'}}
    if m=='ping':return {}
    if m=='tools/list':return {'tools':[{'name':n,'description':d,'inputSchema':{'type':'object','properties':a,'required':list(a),'additionalProperties':False},'annotations':{'readOnlyHint':n!='drbt_stage_openvsx_owner_request','destructiveHint':False,'openWorldHint':n=='drbt_verify_public_openvsx'}} for n,d,a in TOOLS]}
    if m=='tools/call':
        try:r=call(p['name'],p.get('arguments',{}));return {'content':[{'type':'text','text':json.dumps(r)}],'structuredContent':r,'isError':False}
        except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e:return {'content':[{'type':'text','text':json.dumps({'status':'REFUSED','reason':str(e) if isinstance(e,ValueError) and str(e).isupper() else 'PORTABLE_OPERATION_UNAVAILABLE','publication_authority':False})}],'isError':True}
    raise ValueError('METHOD_NOT_FOUND')
if __name__=='__main__':
    for line in sys.stdin:
        try:
            v=json.loads(line)
            if 'id' in v:
                try:r={'jsonrpc':'2.0','id':v['id'],'result':handle(v['method'],v.get('params',{}))}
                except ValueError:r={'jsonrpc':'2.0','id':v['id'],'error':{'code':-32601,'message':'Unsupported method'}}
                print(json.dumps(r),flush=True)
        except (ValueError,TypeError,KeyError):continue
