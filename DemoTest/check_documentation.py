import ast,hashlib,json,re,zipfile
from pathlib import Path


def check_documentation():
    root=Path(__file__).resolve().parents[1];doc=root/'Doc'
    agents=(root/'AGENTS.md').read_text(encoding='utf-8-sig')
    design_path=doc/'星链周期特征检测模块_设计实施方案.md'
    report_path=doc/'星链周期特征检测模块_测试报告.md'
    design=design_path.read_text(encoding='utf-8-sig');report=report_path.read_text(encoding='utf-8-sig')
    docs=[root/'AGENTS.md',*doc.rglob('*.md')]
    assert [p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.name.lower()=='agents.md' and '.git' not in p.parts]==['AGENTS.md']
    assert '# GIT地址\n' in agents and '# 工程名称\n' in agents
    overview=design.split('## 功能概述\n',1)[1].split('\n## ',1)[0].strip()
    assert 0<len(overview)<=150
    for heading in ['功能概述','模块功能与性能','功能列表','目录结构']:
        count=sum(len(re.findall(r'^#{1,6}\s+'+heading+r'\s*$',p.read_text(encoding='utf-8-sig'),re.M)) for p in docs)
        assert count==1,(heading,count)
    for p in root.rglob('*.zip'):
        if '.git' in p.parts:continue
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None,p
            for item in z.namelist():
                assert Path(item).suffix.lower() not in {'.py','.m','.cpp','.h','.hpp','.md','.txt','.patch'},(p,item,'source/document archive must stay outside delivery')
    assert not list(doc.rglob('*.zip'))
    assert not list(doc.rglob('*.patch'))
    maintained={p.relative_to(root).as_posix() for name in ['Source','Doc','DemoTest','Script'] for p in [root/name,*[v for v in (root/name).rglob('*') if v.is_dir()]] if not any(v in {'__pycache__','build'} or v.endswith('.egg-info') for v in p.parts)}
    declared=set(re.findall(r'^\|((?:Source|Doc|DemoTest|Script)(?:/[^|]+)?)\|',agents,re.M))
    assert maintained==declared,{'missing':sorted(maintained-declared),'extra':sorted(declared-maintained)}
    f=design.split('### 功能列表\n',1)[1].split('### 性能项\n',1)[0]
    perf=design.split('### 性能项\n',1)[1].split('\n## ',1)[0]
    functions=re.findall(r'^(\d+)、(.+)$',f,re.M);performance=re.findall(r'^(\d+)\. (.+)$',perf,re.M)
    assert [int(n) for n,_ in functions]==list(range(1,len(functions)+1))
    assert [int(n) for n,_ in performance]==list(range(1,len(performance)+1))
    assert len(functions)==35 and len(performance)==12
    for _,text in functions:assert re.match(r'(支持|能够|具备)',text) and not re.search(r'\d',text),text
    for _,text in performance:assert re.search(r'不超过|不少于|不小于|不大于|大于|小于',text) and re.search(r'\d',text),text
    for kind,items in [('功能',functions),('性能',performance)]:
        for n,_ in items:assert len(re.findall(r'^\|'+kind+n+r'\|',report,re.M))==1,(kind,n)
    case_rows=re.findall(r'^\|(功能|性能)(\d+)\|([FP]\d+)\|([^|]+)\|',report,re.M)
    assert len(case_rows)==len(functions)+len(performance) and len({row[2] for row in case_rows})==len(case_rows)
    for kind,n,case,description in case_rows:
        assert case==('F' if kind=='功能' else 'P')+n.zfill(2) and '；' in description and len(description)>8
    own=[]
    verbs={'analyze','build','check','clear','configure','create','feed','format','generate','get','load','modulate','plot','prepare','process','quantize','query','read','reset','resolve','run','set','validate','verify'}
    for folder in ['Source','DemoTest']:
        for p in (root/folder).rglob('*.py'):
            tree=ast.parse(p.read_text(encoding='utf-8-sig'))
            names=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
            assert names==[p.stem] and re.fullmatch(r'[a-z]+(?:_[a-z0-9]+)+',p.stem),(p,names)
            assert p.stem.split('_')[0] in verbs,p
            assert not any(isinstance(n,ast.Lambda) for n in ast.walk(tree)),p
            own.append(p.relative_to(root).as_posix())
    for p in (root/'DemoTest').rglob('*.m'):
        headers=re.findall(r'^function\s+([^\n]+)',p.read_text(encoding='utf-8-sig'),re.M)
        assert len(headers)==1 and re.search(r'\b'+re.escape(p.stem)+r'\s*\(',headers[0]),p
        assert not re.search(r'@\s*\(',p.read_text(encoding='utf-8-sig')),('MATLAB anonymous function',p)
        assert p.stem.split('_')[0] in verbs and re.fullmatch(r'[a-z]+(?:_[a-z0-9]+)+',p.stem),p
    for p in (root/'Script').rglob('*.ps1'):
        names=re.findall(r'^function\s+([a-z_]+)\s*\{',p.read_text(encoding='utf-8-sig'),re.M)
        assert names==[p.stem] and p.stem.split('_')[0] in verbs,(p,names)
    address=agents.split('# GIT地址\n',1)[1].split('\n# ',1)[0].strip().removesuffix('.git')
    english=agents.split('## 英文名称\n',1)[1].split('\n',1)[0].strip()
    assert english==address.rsplit('/',1)[-1]
    address_key=address.removeprefix('https://').lower()
    occurrences=[];broken=[]
    for p in root.rglob('*'):
        if not p.is_file() or '.git' in p.parts or '__pycache__' in p.parts:continue
        if p.suffix not in {'.md','.txt','.py','.m','.ps1','.toml','.json','.jsonl','.csv','.patch'}:continue
        try:body=p.read_text(encoding='utf-8-sig')
        except UnicodeError:continue
        normalized=body.lower().replace('git@','').replace(':','/').replace('https///','').replace('http///','')
        if address_key in normalized:occurrences.append(p.relative_to(root).as_posix())
    assert occurrences==['AGENTS.md'],occurrences
    for p in docs:
        if p.name in {'CONTRIBUTORS.md','THIRD_PARTY.md','ADDITIONAL-TERMS.md'}:continue
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8-sig')):
            if '://' in link or link.startswith('#'):continue
            target=link.split('#',1)[0]
            if target and not (p.parent/target).exists():broken.append([p.name,target])
    assert not broken,broken
    for name in ['Signal_Simulator_2023.pdf','Signal_Structure_2023.pdf']:assert (doc/'参考文献'/name).read_bytes().startswith(b'%PDF-'),name
    for item in json.loads((doc/'参考文献/论文来源.json').read_text(encoding='utf-8')):
        assert hashlib.sha256((doc/'参考文献'/item['file']).read_bytes()).hexdigest()==item['sha256'],item['file']
    reproduction=json.loads((root/'DemoTest/clean_reproduction.json').read_text(encoding='utf-8'))
    sources={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'Source').rglob('*.py')}
    tests={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'DemoTest').rglob('*.py')}
    assert reproduction['passed'] and len(reproduction['tests'])==24 and all(x['exit_code']==0 for x in reproduction['tests'])
    migration=json.loads((root/'DemoTest/git_name_migration.json').read_text(encoding='utf-8'))
    assert migration['passed'] and migration['baseline_source_sha256']==reproduction['source_sha256'] and migration['baseline_test_sha256']==reproduction['test_sha256']
    assert sources==migration['current_source_sha256'] and tests==migration['current_test_sha256'],'migration review does not bind current code'
    review=json.loads((root/'DemoTest/remediation_results.json').read_text(encoding='utf-8'))
    current_docs={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in docs}
    assert review['passed'] and review['document_sha256']==current_docs,'manual review does not bind current documents'
    assert review['semantic_review']['unique_overview'] and review['semantic_review']['unique_requirement_list'] and review['semantic_review']['unique_directory_description']
    result=dict(passed=True,overview_characters=len(overview),functional_requirements=len(functions),performance_requirements=len(performance),own_python_file_count=len(own),all_requirements_have_test_rows=True,archive_contents_checked=True,unique_project_address=True,broken_markdown_links=broken,clean_directory_reproduced=True,semantic_review='human/agent review bound by document SHA256; headings alone do not prove meaning',not_claimed=['real_identity_accuracy','exhaustive_input_proof'])
    (root/'DemoTest/文档规范检查.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':check_documentation()
