from pathlib import Path
import shutil,subprocess,sys,json,hashlib,time

def run_reproduction():
    source=Path(__file__).resolve().parents[1]
    target=source.parent/('starlink-clean-'+time.strftime('%Y%m%d-%H%M%S'))
    assert not target.exists() and target.parent.resolve()==source.parent.resolve()
    shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','.git','build','*.egg-info'))
    d=target/'DemoTest';records=[]
    # Remove copied derived evidence and generated fixtures only in this new checkout.
    names=['cpp-reference/starlink_test.exe','cpp-reference/starlink_mode_test.exe','mode_contract.json','mode_reference_build.json','cpp-reference/starlink_generator_test.exe','cpp-reference/starlink_generator_trace.exe','generator_reference_build.json','generator_contract.json','generator_gain.json','runner_contract.json','interface.json','comparison.json','channel_comparison.json','ut_structural_channel_comparison.json','ut_matlab_stream_comparison.json','ut_matlab_stream_matlab_comparison.json','文档规范检查.json','input_range.json','ut_matlab_frame.mat','ut_matlab_frame.cf32','ut_matlab_frame.json','ut_matlab_stream.sigmf-data','ut_matlab_stream.sigmf-meta','ut_matlab_stream_generation.json','ut_matlab_stream_matlab_reference.mat','ut_structural_channel.sigmf-data','ut_structural_channel.sigmf-meta','generation.json']
    removed=[]
    for name in names:
        p=d/name
        assert p.resolve().is_relative_to(target.resolve())
        if p.exists():p.unlink();removed.append(name)
    commands=[
      ('build_cpp',['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(d/'cpp-reference/build_reference.ps1')]),
      ('interface',[sys.executable,str(d/'check_interface.py')]),
      ('mode_build',[sys.executable,str(d/'build_mode_reference.py')]),
      ('mode_contract',[sys.executable,str(d/'check_mode_contract.py')]),
      ('generator_build',[sys.executable,str(d/'build_generator_reference.py')]),
      ('generator_contract',[sys.executable,str(d/'check_generator_contract.py')]),
      ('generator_gain',[sys.executable,str(d/'check_generator_gain.py')]),
      ('standalone_runner',[sys.executable,str(d/'check_runner.py')]),
      ('plot_mapping',[sys.executable,str(d/'check_plot_mapping.py')]),
      ('reference_cache',[sys.executable,str(d/'check_reference_cache.py')]),
      ('python_generator',[sys.executable,str(d/'generate_capture.py')]),
      ('matlab_generator_reference',[r'D:\matlab\bin\matlab.exe','-batch',"addpath('DemoTest');run_ut_frame;generate_ut_stream;verify_reference('ut_matlab_stream');"]),
      ('legacy_regression',[sys.executable,str(d/'run_comparison.py')]),
      ('python_capture',[sys.executable,str(d/'check_capture.py')]),
      ('matlab_capture',[sys.executable,str(d/'check_capture.py'),'ut_matlab_stream']),
      ('independent_matlab',[sys.executable,str(d/'check_matlab_results.py'),'ut_matlab_stream']),
      ('input_range',[sys.executable,str(d/'check_input_range.py')]),
      ('adversarial',[sys.executable,str(d/'check_adversarial.py')]),
      ('statistics',[sys.executable,str(d/'check_statistics.py')]),
      ('cpp_trace',[sys.executable,str(d/'check_cpp_trace.py')]),
      ('recorded_envelopes',[sys.executable,str(d/'check_recorded_envelopes.py')]),
      ('recorded_iq',[sys.executable,str(d/'check_recorded_iq.py')]),
      ('counterexample',[sys.executable,str(d/'check_counterexample.py')]),
      ('plots',[sys.executable,str(d/'plot_capture.py'),'ut_matlab_stream'])]
    t0=time.time()
    for label,cmd in commands:
        print('START',label,flush=True);start=time.time()
        with (d/('clean_'+label+'.log')).open('wb') as log:
            proc=subprocess.run(cmd,cwd=target,stdout=log,stderr=subprocess.STDOUT,timeout=600)
        records.append({'test':label,'exit_code':proc.returncode,'seconds':time.time()-start})
        (d/'clean_reproduction.json').write_text(json.dumps(dict(target=str(target),copied_from=str(source),removed_derived_files=removed,tests=records,source_sha256={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (target/'Source').rglob('*.py')},source_text_lf_sha256={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in (target/'Source').rglob('*.py')},test_sha256={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (target/'DemoTest').rglob('*.py')},hash_policy='raw bytes authoritative; separate UTF-8 text LF normalization hash for diagnosis only',passed=len(records)==24 and all(v['exit_code']==0 for v in records)),ensure_ascii=False,indent=2),encoding='utf-8')
        print('DONE',label,proc.returncode,round(time.time()-start,2),flush=True)
        if proc.returncode:print((d/('clean_'+label+'.log')).read_text(errors='replace')[-2500:],flush=True);raise SystemExit(proc.returncode)
    print('CLEAN_REPRODUCTION_OK',target,'seconds',round(time.time()-t0,2),flush=True)
    shutil.copy2(d/'clean_reproduction.json',source/'DemoTest/clean_reproduction.json')
    for name in ['mode_contract.json','mode_reference_build.json','generator_reference_build.json','generator_contract.json','generator_gain.json','runner_contract.json','plot_mapping.json','reference_cache.json','comparison.json','ut_structural_channel_comparison.json','ut_matlab_stream_comparison.json','ut_matlab_stream_matlab_comparison.json','input_range.json','adversarial.json','statistics.json','cpp_trace.json','recorded_envelopes.json','recorded_iq.json','counterexample.json']:
        shutil.copy2(d/name,source/'DemoTest'/name)
    (source.parent/'latest-clean-reproduction.txt').write_text(str(target),encoding='utf-8')

if __name__=='__main__':run_reproduction()
