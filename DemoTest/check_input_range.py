import sys,os,csv,json,subprocess,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples

def check_input_range():
    d=Path(__file__).resolve().parent;env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','');records=[]
    for fs in [1000,6000,12000,48000,199999,200000,200001,399999.5,1000000,2048000,6000000,8000000,20000000,50000000,240000000]:
        state=create_detector(fs,0,0);assert state['threshold_db']==8
        count=5*65536*state['decimation']
        rng=np.random.default_rng(17);rows=[];python_seconds=0.0
        with (d/'range_input.cf32').open('wb') as f:
            for offset in range(0,count,65536):
                n=min(65536,count-offset);t=(offset+np.arange(n))/fs
                x=(np.sqrt(1+0.5*np.cos(2*np.pi*750*t))+.1*(rng.normal(size=n)+1j*rng.normal(size=n))).astype('<c8')
                x.tofile(f);start=time.perf_counter();row=process_samples(state,x,n,fs,0);python_seconds+=time.perf_counter()-start
                if row is not None:rows.append(row)
        start=time.perf_counter()
        with (d/'range_cpp.csv').open('w') as out:
            subprocess.run([str(d/'cpp-reference/starlink_test.exe'),'range_input.cf32',str(fs),'65536'],cwd=d,env=env,stdout=out,stderr=subprocess.DEVNULL,check=True)
        cpp_seconds=time.perf_counter()-start
        ref=list(csv.DictReader((d/'range_cpp.csv').open(encoding='utf-8-sig')))
        assert len(ref)==len(rows)
        errors=[abs(row['feature_db']-float(c['feature_db'])) for row,c in zip(rows,ref) if row['window_count']]
        assert all(row['detected']==bool(int(c['detected'])) for row,c in zip(rows,ref))
        error=max(errors) if errors else None
        if error is not None:assert error<.05,(fs,error)
        records.append(dict(sample_rate_hz=fs,center_frequency_hz=0,samples=count,python_processing_seconds=python_seconds,cpp_process_io_seconds=cpp_seconds,python_samples_per_second=count/python_seconds,python_realtime_ratio=(count/fs)/python_seconds,full_windows=state['window_count'],max_feature_error_db=error,kind='full_window_comparison' if errors else 'short_input_acceptance_only'))
        print(records[-1],flush=True)
    for center in [-1,0,10700000000,12700000000,15000000000]:
        state=create_detector(20000000,center);process_samples(state,np.ones(31,np.complex64),31,20000000,center)
    (d/'range_input.cf32').write_bytes(b'')  # Large temporary fixture is regenerated per test, not retained.
    (d/'input_range.json').write_text(json.dumps(dict(rates=records,center_labels_tested=[-1,0,10700000000,12700000000,15000000000],note='Synthetic AM-plus-noise interface test, not Starlink identity or true performance'),indent=2))

if __name__=='__main__':check_input_range()
