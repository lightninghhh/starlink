import ast,json,re,hashlib
from pathlib import Path

def check_documentation():
    root=Path(__file__).resolve().parents[1];doc=root/'Doc'
    design=(doc/'星链周期特征检测模块_设计实施方案.md').read_text(encoding='utf-8-sig')
    report=(doc/'星链周期特征检测模块_测试报告.md').read_text(encoding='utf-8-sig')
    overview=design.split('## 功能概述\n',1)[1].split('\n## ',1)[0].strip()
    assert len(overview)<=150
    assert [str(p.relative_to(root)) for p in root.rglob('AGENTS.md')]==['AGENTS.md']
    all_docs=list(root.rglob('*.md'))
    assert sum(len(re.findall(r'^## 功能概述$',p.read_text(encoding='utf-8-sig'),re.M)) for p in all_docs)==1
    assert sum(len(re.findall(r'^## 模块功能与性能$',p.read_text(encoding='utf-8-sig'),re.M)) for p in all_docs)==1
    assert sum(len(re.findall(r'^## (?:存储)?目录结构$',p.read_text(encoding='utf-8-sig'),re.M)) for p in all_docs)==1
    agents=(root/'AGENTS.md').read_text(encoding='utf-8-sig')
    address=agents.split('## 工程地址',1)[1].split('## ',1)[0].strip()
    from urllib.parse import urlsplit
    canonical=urlsplit(address if '://' in address else 'https://'+address)
    repo=canonical.netloc.lower()+canonical.path.removesuffix('.git').rstrip('/')
    addresses=[]
    for folder in [root,root/'Source',root/'Doc',root/'DemoTest']:
        files=folder.iterdir() if folder==root else folder.rglob('*')
        for candidate in files:
            if not candidate.is_file() or any(part in {'__pycache__','build','.git'} or part.endswith('.egg-info') for part in candidate.parts):continue
            if candidate.suffix not in {'.py','.md','.json','.m','.ps1','.toml','.txt','.csv','.patch'}:continue
            try:body=candidate.read_text(encoding='utf-8-sig')
            except UnicodeError:continue
            # Covers HTTPS, HTTP, protocol-free and Git SSH forms; branch suffixes retain the same repository prefix.
            normalized=body.lower().replace('git@','').replace(':','/').replace('https///','').replace('http///','').replace('ssh///','')
            if repo.lower() in normalized:addresses.append(str(candidate.relative_to(root)))
    assert addresses==['AGENTS.md'],addresses
    maintained={base.relative_to(root).as_posix() for name in ['Source','Doc','DemoTest'] for base in [root/name,*[p for p in (root/name).rglob('*') if p.is_dir()]] if not any(part in {'__pycache__','build'} or part.endswith('.egg-info') for part in base.parts)}
    declared=set(re.findall(r'^\|((?:Source|Doc|DemoTest)(?:/[^|]+)?)\|',agents,re.M))
    assert maintained==declared,{'missing':sorted(maintained-declared),'extra':sorted(declared-maintained)}
    f=design.split('### 功能项',1)[1].split('### 性能项',1)[0]
    perf=design.split('### 性能项',1)[1].split('\n## ',1)[0]
    fn=[int(n) for n in re.findall(r'^(\d+)\.',f,re.M)]
    pn=[int(n) for n in re.findall(r'^(\d+)\.',perf,re.M)]
    assert fn==list(range(1,len(fn)+1)) and pn==list(range(1,len(pn)+1))
    for kind,nums in [('功能',fn),('性能',pn)]:
        for n in nums:assert len(re.findall(r'^\|'+kind+str(n)+r'\|',report,re.M))==1
    missing=[]
    for p in all_docs:
        if p.name in {'ADDITIONAL-TERMS.md','CONTRIBUTORS.md','THIRD_PARTY.md'}:continue
        text=p.read_text(encoding='utf-8-sig')
        for link in re.findall(r'\]\(([^)]+)\)',text):
            if '://' in link or link.startswith('#'):continue
            target=link.split('#',1)[0]
            if target and not (p.parent/target).exists():missing.append((p.name,target))
    assert not missing,missing
    own=[]
    for p in list((root/'Source').rglob('*.py'))+list((root/'DemoTest').rglob('*.py')):
        tree=ast.parse(p.read_text(encoding='utf-8-sig'))
        funcs=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        assert not any(isinstance(n,ast.Lambda) for n in ast.walk(tree)),p
        assert funcs==[p.stem] and re.fullmatch('[a-z]+(_[a-z0-9]+)+',p.stem),(p,funcs)
        own.append(str(p.relative_to(root)))
    assert not (root/'Source/starlink_detector/__init__.py').exists()
    for p in (root/'DemoTest').rglob('*.m'):
        headers=re.findall(r'^function\s+([^\n]+)',p.read_text(encoding='utf-8-sig'),re.M)
        assert len(headers)==1 and re.search(r'\b'+re.escape(p.stem)+r'\s*\(',headers[0]),p
    evidence=set(re.findall(r'(?:[A-Za-z0-9_.-]+|交付边界检查|文档规范检查)\.json',report))
    for name in evidence:
        if name!='文档规范检查.json':assert list(root.rglob(name)),name
    reproduction=root/'DemoTest/clean_reproduction.json'
    reproduced=reproduction.exists() and json.loads(reproduction.read_text(encoding='utf-8')).get('passed',False)
    if reproduced:
        record=json.loads(reproduction.read_text(encoding='utf-8'))
        current_sources={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'Source').rglob('*.py')}
        current_tests={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'DemoTest').rglob('*.py')}
        reproduced=len(record.get('tests',[]))==22 and current_sources==record.get('source_sha256',{}) and current_tests==record.get('test_sha256',{}) and all(item.get('exit_code')==0 for item in record.get('tests',[]))
    pending=['independently_labeled_long_real_iq_accuracy','unbounded_or_exhaustive_input_proof_not_claimed']
    if not reproduced:pending.insert(0,'clean_directory_reproduction')
    scope_path=root/'DemoTest/mode_scope.json'
    scope=json.loads(scope_path.read_text(encoding='utf-8')) if scope_path.exists() else {}
    mode_pending=re.findall(r'^\|((?:功能|性能)\d+)\|[^\n]*待实现/待测试',report,re.M)
    mode_ready=bool(scope.get('complete_mode_ready',False)) and not mode_pending and reproduced
    pending.extend(mode_pending)
    result=dict(complete_mode_ready=mode_ready,pending_mode_requirements=mode_pending,clean_directory_reproduced=reproduced,overview_characters=len(overview),functional_requirements=len(fn),performance_requirements=len(pn),all_requirements_have_test_rows=True,unique_agents=True,unique_headings=True,unique_project_address=True,broken_markdown_links=missing,own_python_file_count=len(own),evidence_files=sorted(evidence),manual_review=['Historical statuses replaced by current results; old versions archived','Test result claims restricted to observed cases','Directory and project identity definitions remain in AGENTS only'],not_completed=pending)
    (root/'DemoTest/文档规范检查.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not mode_ready:raise SystemExit(1)

if __name__=='__main__':check_documentation()
