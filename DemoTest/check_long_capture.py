import argparse,csv,hashlib,json,os,subprocess,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.read_iq import read_iq

def check_long_capture(metadata_path,output_directory):
    """Compare a complete long synthetic SigMF stream against C++ at two block sizes."""
    d=Path(__file__).resolve().parent;mp=Path(metadata_path).resolve();out=Path(output_directory);out.mkdir(parents=True,exist_ok=False)
    x,info=read_iq(mp);fs=info['sample_rate_hz'];fc=info['center_frequency_hz'];n=x.size
    if n<4*65536*max(1,int(fs/200000)):raise ValueError('input too short for four complete windows')
    exe=d/'cpp-reference/starlink_test.exe'
    if not exe.exists():raise FileNotFoundError('Build C++ reference first')
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    h=hashlib.sha256();finite=0;power=0.;t0=time.perf_counter();records=[];saved_state=None
    for start in range(0,n,1048576):
        b=x[start:start+1048576];h.update(b.tobytes());finite+=np.count_nonzero(np.isfinite(b));power+=float(np.sum(b.real.astype(np.float64)**2+b.imag.astype(np.float64)**2))
    assert finite==n
    for block_size in [65536,3217]:
        with (out/('cpp_'+str(block_size)+'.csv')).open('w',encoding='utf-8') as f:
            subprocess.run([str(exe),mp.with_suffix('.sigmf-data').name,str(fs),str(block_size)],cwd=mp.parent,env=env,stdout=f,stderr=subprocess.PIPE,check=True)
        reference=list(csv.DictReader((out/('cpp_'+str(block_size)+'.csv')).open(encoding='utf-8')))
        state=create_detector(fs,fc);rows=[];begin=time.perf_counter()
        for start in range(0,n,block_size):
            b=x[start:start+block_size];snapshot=process_samples(state,b,b.size,fs,fc)
            if snapshot is not None:rows.append(snapshot)
        assert state['sample_count']==n and len(rows)==len(reference)
        errors=[abs(v['feature_db']-float(c['feature_db'])) for v,c in zip(rows,reference)]
        assert max(errors)<=.05 and all(v['detected']==bool(int(c['detected'])) for v,c in zip(rows,reference))
        assert all(v['sample_count']==int(c['samples']) for v,c in zip(rows,reference))
        assert all(v['window_count']==int(c['samples'])//state['decimation']//65536 for v,c in zip(rows,reference))
        assert all(abs(v['signal_seconds']-float(c['signal_seconds']))<=1/fs for v,c in zip(rows,reference))
        (out/('python_'+str(block_size)+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf-8')
        current=dict(spectrum=state['spectrum'].copy(),pending_power=state['pending_power'].copy(),pending_envelope=state['pending_envelope'].copy(),window_count=state['window_count'],feature_db=state['feature_db'],detected=bool(state['detected']))
        if saved_state is None:saved_state=current
        else:
            for key in ['spectrum','pending_power','pending_envelope']:assert np.array_equal(current[key],saved_state[key]),key
            for key in ['window_count','feature_db','detected']:assert current[key]==saved_state[key],key
        records.append(dict(block_size=block_size,processed_samples=n,published_snapshots=len(rows),complete_windows=state['window_count'],max_cpp_python_feature_error_db=max(errors),final_internal_feature_db=state['feature_db'],detected=bool(state['detected']),last_published=rows[-1],python_processing_seconds=time.perf_counter()-begin))
    result=dict(passed=True,input=info,seconds=n/fs,input_sha256=h.hexdigest(),finite_samples=int(finite),mean_power=power/n,cases=records,block_invariance_internal_arrays_exact=True,window_count_check='formula from C++ exported sample count; legacy CSV does not export a window counter',elapsed_seconds=time.perf_counter()-t0,scope='long generated input numerical/streaming agreement, not real recording or real-world accuracy')
    (out/'long_comparison.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=check_long_capture.__doc__);parser.add_argument('metadata');parser.add_argument('output');a=parser.parse_args();check_long_capture(a.metadata,a.output)
