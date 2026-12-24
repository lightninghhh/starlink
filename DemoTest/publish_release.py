# SPDX-License-Identifier: GPL-3.0-or-later
import argparse,hashlib,json,os,re,subprocess,sys,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path

def publish_release():
    """Update main and create/resume a versioned release; never force-push or delete assets."""
    parser=argparse.ArgumentParser(description=publish_release.__doc__)
    parser.add_argument('--tag',required=True,help='New version, for example v0.1.1')
    parser.add_argument('--message',default=None,help='Git commit message')
    parser.add_argument('--proxy',help='Optional HTTP proxy, for example http://127.0.0.1:7897')
    parser.add_argument('--notes-file',type=Path,help='Optional UTF-8 release notes')
    parser.add_argument('--check-only',action='store_true',help='Validate local inputs; do not commit, push or upload')
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    if not re.fullmatch(r'v\d+\.\d+\.\d+',args.tag):raise ValueError('tag must be vMAJOR.MINOR.PATCH')
    if not (root/'.git').exists():raise ValueError('Run from a Git checkout, or initialize the repository first')
    remote=subprocess.check_output(['git','remote','get-url','origin'],cwd=root,text=True).strip()
    match=re.fullmatch(r'https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?',remote)
    if not match:raise ValueError('Expected an HTTPS GitHub origin without embedded credentials')
    owner,repo=match.groups();base='https://api.github.com/repos/'+owner+'/'+repo
    git=['git']+(['-c','http.proxy='+args.proxy] if args.proxy else [])
    env=os.environ.copy();env['GIT_TERMINAL_PROMPT']='0';env['GCM_INTERACTIVE']='never'
    subprocess.run([sys.executable,str(root/'DemoTest/check_documentation.py')],cwd=root,check=True)
    audit=json.loads((root/'DemoTest/文档规范检查.json').read_text(encoding='utf-8'))
    if not audit.get('clean_directory_reproduced'):raise ValueError('Source is not bound to successful reproduction; rerun affected tests first')
    status=subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True)
    print('LOCAL CHECK OK; tag='+args.tag+'; worktree_changes='+str(bool(status)),flush=True)
    if args.check_only:return
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()
    if branch!='main':raise ValueError('Publish from main only')
    subprocess.run(git+['fetch','origin','main'],cwd=root,env=env,check=True)
    subprocess.run(['git','merge-base','--is-ancestor','origin/main','HEAD'],cwd=root,check=True)
    old_tag=subprocess.run(['git','rev-parse','--verify','refs/tags/'+args.tag],cwd=root,capture_output=True,text=True)
    if old_tag.returncode==0 and status:raise ValueError('Existing tag plus local changes: use a new version instead')
    credential=subprocess.run(['git','credential','fill'],cwd=root,env=env,input='protocol=https\nhost=github.com\n\n',text=True,capture_output=True,check=True)
    values=dict(line.split('=',1) for line in credential.stdout.splitlines() if '=' in line)
    token=values.get('password')
    if not token:raise RuntimeError('Git Credential Manager has no usable GitHub credential; sign in to Git first')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'http':args.proxy,'https':args.proxy}) if args.proxy else urllib.request.ProxyHandler())
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'starlink-module-publisher'}
    with opener.open(urllib.request.Request(base,headers=headers),timeout=60) as res:permissions=json.load(res)
    if not permissions.get('permissions',{}).get('push'):raise PermissionError('The signed-in account lacks repository write access')
    subprocess.run(['git','add','--','AGENTS.md','README.md','.gitignore','Source','Doc','DemoTest'],cwd=root,check=True)
    staged=subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=root).decode('utf-8').split('\0')
    for rel in filter(None,staged):
        path=root/rel
        if path.exists() and path.stat().st_size>=100*1024*1024:raise ValueError('Large binary staged: '+rel)
    changed=subprocess.run(['git','diff','--cached','--quiet'],cwd=root).returncode
    if changed:subprocess.run(['git','commit','-m',args.message or ('Publish '+args.tag)],cwd=root,check=True)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    if old_tag.returncode==0:
        tag_commit=subprocess.check_output(['git','rev-list','-n','1',args.tag],cwd=root,text=True).strip()
        if tag_commit!=commit:raise ValueError('Version already names a different commit; choose a new version')
    else:subprocess.run(['git','tag',args.tag,commit],cwd=root,check=True)
    journal=root.parent/'publish-records';journal.mkdir(exist_ok=True)
    pending=journal/(args.tag+'-pending.json')
    if pending.exists():
        cached=json.loads(pending.read_text(encoding='utf-8'))
        if cached['commit']!=commit:raise ValueError('Pending version belongs to a different commit')
        delivery=Path(cached['local_delivery'])
    else:
        subprocess.run([sys.executable,str(root/'DemoTest/build_delivery.py')],cwd=root,check=True)
        delivery=Path((root.parent/'latest-delivery.txt').read_text(encoding='utf-8').strip())
        pending.write_text(json.dumps(dict(commit=commit,local_delivery=str(delivery)),indent=2),encoding='utf-8')
    manifest=json.loads((delivery/'manifest.json').read_text(encoding='utf-8'))
    for member in manifest['members']:
        rel=Path(member['path']).relative_to('starlink-module');p=root/rel
        digest=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
        if digest.hexdigest()!=member['sha256']:raise ValueError('Local file changed after packaging: '+str(rel))
    subprocess.run(git+['push','origin','HEAD:main','refs/tags/'+args.tag],cwd=root,env=env,check=True)
    notes=args.notes_file.read_text(encoding='utf-8-sig') if args.notes_file else ('Code, documentation and paired test data.\n\nDownload source.zip and data.zip, extract both to the same parent folder, then follow Doc instructions. manifest.json contains SHA256 checksums.\n\nScope: periodic feature detection; no payload decoder or independently validated real-world identification accuracy. Known non-Starlink counterexample is retained.\n\nCommit: '+commit)
    try:
        with opener.open(urllib.request.Request(base+'/releases/tags/'+urllib.parse.quote(args.tag),headers=headers),timeout=60) as res:release=json.load(res)
    except urllib.error.HTTPError as e:
        if e.code!=404:raise
        payload=json.dumps(dict(tag_name=args.tag,target_commitish=commit,name=args.tag,body=notes,draft=True,prerelease=False)).encode()
        with opener.open(urllib.request.Request(base+'/releases',data=payload,headers={**headers,'Content-Type':'application/json'},method='POST'),timeout=60) as res:release=json.load(res)
    asset_specs=[(delivery/v['name'],v['sha256']) for v in manifest['archives']]
    asset_specs.append((delivery/'manifest.json',hashlib.sha256((delivery/'manifest.json').read_bytes()).hexdigest()))
    uploaded=[]
    for path,digest in asset_specs:
        existing=next((v for v in release.get('assets',[]) if v['name']==path.name),None)
        if existing:
            if existing['size']!=path.stat().st_size or existing.get('digest')!='sha256:'+digest:raise ValueError('Existing asset differs; use a new tag rather than overwriting published evidence: '+path.name)
            asset=existing;print('RESUME: verified '+path.name,flush=True)
        else:
            url=release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name)
            for attempt in range(1,4):
                try:
                    print('UPLOADING '+path.name+' bytes='+str(path.stat().st_size)+' attempt='+str(attempt),flush=True)
                    with path.open('rb') as stream:
                        request=urllib.request.Request(url,data=stream,headers={**headers,'Content-Type':'application/zip' if path.suffix=='.zip' else 'application/json','Content-Length':str(path.stat().st_size)},method='POST')
                        with opener.open(request,timeout=3600) as res:asset=json.load(res)
                    break
                except (urllib.error.URLError,TimeoutError,ConnectionError) as error:
                    # Re-read server state before retry: a response may be lost after successful upload.
                    with opener.open(urllib.request.Request(base+'/releases/'+str(release['id']),headers=headers),timeout=60) as res:current=json.load(res)
                    found=next((v for v in current.get('assets',[]) if v['name']==path.name),None)
                    if found and found.get('state')=='uploaded' and found.get('digest')=='sha256:'+digest:asset=found;break
                    if found:raise RuntimeError('Incomplete or mismatching asset exists; inspect it or publish a new tag') from error
                    if attempt==3:raise
                    time.sleep(3)
        if asset.get('digest')!='sha256:'+digest or asset['size']!=path.stat().st_size:raise ValueError('Remote size or SHA256 does not match: '+path.name)
        uploaded.append(dict(name=path.name,bytes=asset['size'],sha256=digest,url=asset['browser_download_url']))
        print('VERIFIED '+path.name+' SHA256='+digest,flush=True)
    if release.get('draft'):
        payload=json.dumps({'draft':False}).encode()
        with opener.open(urllib.request.Request(base+'/releases/'+str(release['id']),data=payload,headers={**headers,'Content-Type':'application/json'},method='PATCH'),timeout=60) as res:release=json.load(res)
    remote_sha=subprocess.check_output(git+['ls-remote','origin','refs/heads/main'],cwd=root,env=env,text=True).split()[0]
    if remote_sha!=commit:raise ValueError('Remote main differs from published commit')
    journal=root.parent/'publish-records';journal.mkdir(exist_ok=True)
    record=dict(tag=args.tag,commit=commit,release_url=release['html_url'],assets=uploaded,local_delivery=str(delivery),published=True,remote_main_verified=True)
    (journal/(args.tag+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PUBLISHED '+release['html_url'],flush=True)

if __name__=='__main__':publish_release()
