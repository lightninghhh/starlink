import hashlib,json,os,re,shutil,subprocess,tempfile,zipfile
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit


def resolve_reference(archive_name):
    """Restore a pinned, byte-verified test original to an external cache."""
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'DemoTest/reference_inputs.json').read_text(encoding='utf-8'))
    if archive_name not in manifest['archives']:raise ValueError('unknown reference input')
    item=manifest['archives'][archive_name];revision=manifest['revision']
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('reference revision must be pinned')
    cache=Path(os.environ.get('STARLINK_REFERENCE_CACHE',str(Path(tempfile.gettempdir())/'starlink_reference_archives'))).resolve()
    if cache.is_relative_to(root):raise ValueError('reference cache must be outside the project')
    target=cache/item['sha256']/archive_name
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('cached reference checksum mismatch')
        return target
    data=None
    if (root/'.git').exists():
        result=subprocess.run(['git','show',revision+':'+item['git_path']],cwd=root,capture_output=True)
        if result.returncode==0:data=result.stdout
    if data is None:
        agents=(root/'AGENTS.md').read_text(encoding='utf-8-sig')
        address=agents.split('## 工程地址\n',1)[1].split('\n## ',1)[0].strip()
        parts=urlsplit(address)
        if parts.scheme!='https' or parts.netloc!='github.com':raise ValueError('unsupported reference repository')
        repository=parts.path.removesuffix('.git').strip('/')
        url='https://codeload.github.com/'+repository+'/zip/'+revision
        cache.mkdir(parents=True,exist_ok=True)
        snapshot=cache/('snapshot-'+revision+'.zip')
        if not snapshot.exists():
            with tempfile.NamedTemporaryFile(dir=cache,delete=False,suffix='.zip') as handle:staged=Path(handle.name)
            try:
                try:
                    with urlopen(url,timeout=60) as response,staged.open('wb') as handle:shutil.copyfileobj(response,handle)
                except OSError:
                    curl=shutil.which('curl.exe') or shutil.which('curl')
                    if curl is None:raise
                    subprocess.run([curl,'--fail','--location','--retry','2','--connect-timeout','20','--max-time','120','--output',str(staged),url],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                with zipfile.ZipFile(staged) as z:
                    if z.comment.decode('ascii')!=revision:raise ValueError('snapshot revision mismatch')
                staged.replace(snapshot)
            finally:
                if staged.exists():staged.unlink()
        with zipfile.ZipFile(snapshot) as z:
            if z.comment.decode('ascii')!=revision:raise ValueError('cached snapshot revision mismatch')
            matches=[n for n in z.namelist() if n.split('/',1)[-1]==item['git_path']]
            if len(matches)!=1:raise ValueError('reference missing from pinned snapshot')
            data=z.read(matches[0])
    if hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('downloaded reference checksum mismatch')
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as handle:
        handle.write(data);staged=Path(handle.name)
    staged.replace(target)
    return target


if __name__=='__main__':
    import sys
    if len(sys.argv)>1:print(resolve_reference(sys.argv[1]))
    else:
        for name in json.loads((Path(__file__).parent/'reference_inputs.json').read_text(encoding='utf-8'))['archives']:
            print(resolve_reference(name))
