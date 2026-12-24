import hashlib,json,zipfile,time
from pathlib import Path

def build_delivery():
    root=Path(__file__).resolve().parents[1]
    out=root.parent/'deliveries'/('starlink-'+time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True,exist_ok=False)
    files={'source':[],'data':[]}
    for p in sorted(root.rglob('*')):
        if not p.is_file() or any(part in {'.git','__pycache__'} for part in p.relative_to(root).parts):continue
        if p.suffix.lower() in {'.exe','.dll','.pyc'}:continue
        group='data' if p.name.endswith('.sigmf-data') or p.suffix in {'.cf32','.f32','.npy'} or (p.suffix=='.mat' and p.name!='sssVec.mat') else 'source'
        files[group].append(p)
    archives=[];members=[]
    for group,paths in files.items():
        path=out/(group+'.zip')
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            for p in paths:
                rel='starlink-module/'+p.relative_to(root).as_posix()
                h=hashlib.sha256()
                with p.open('rb') as f:
                    for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
                members.append(dict(group=group,path=rel,bytes=p.stat().st_size,sha256=h.hexdigest()))
                archive.write(p,rel)
        with zipfile.ZipFile(path) as archive:assert archive.testzip() is None
        h=hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
        archives.append(dict(name=path.name,bytes=path.stat().st_size,sha256=h.hexdigest(),files=len(paths)))
    # Verify the archives reproduce each delivered member, including directory alignment.
    for group in files:
        with zipfile.ZipFile(out/(group+'.zip')) as archive:
            for record in [v for v in members if v['group']==group]:
                h=hashlib.sha256()
                with archive.open(record['path']) as f:
                    for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
                assert h.hexdigest()==record['sha256'],record['path']
    result=dict(archives=archives,members=members,scope='local release only; not uploaded; precompiled binaries excluded; source and data must be overlaid',integrity_verified=True)
    (out/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (root.parent/'latest-delivery.txt').write_text(str(out),encoding='utf-8')
    print(json.dumps(dict(output=str(out),archives=archives,integrity_verified=True),ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':build_delivery()
