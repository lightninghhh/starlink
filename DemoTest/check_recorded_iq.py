import sys,os,csv,json,subprocess,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.read_iq import read_iq

def check_recorded_iq():
    d=Path(__file__).resolve().parent;out=d/'RealData';records=[];env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    for stem in ['ut_real','ucsd_real']:
        x,info=read_iq(out/(stem+'.sigmf-meta'));fs=info['sample_rate_hz'];fc=info['center_frequency_hz'];state=create_detector(fs,fc)
        for start in range(0,x.size,65536):block=x[start:start+65536];process_samples(state,block,block.size,fs,fc)
        with (out/(stem+'_cpp.csv')).open('w') as f:subprocess.run([str(d/'cpp-reference/starlink_test.exe'),stem+'.sigmf-data',str(fs),'65536'],cwd=out,env=env,stdout=f,stderr=subprocess.PIPE,check=True)
        rows=list(csv.DictReader((out/(stem+'_cpp.csv')).open()));assert state['window_count']==0 and all(int(v['detected'])==0 for v in rows)
        h=hashlib.sha256()
        with (out/(stem+'.sigmf-data')).open('rb') as f:
            while True:
                chunk=f.read(1024*1024)
                if not chunk:break
                h.update(chunk)
        records.append(dict(name=stem,**info,duration_seconds=x.size/fs,required_seconds_for_four_windows=4*65536*state['decimation']/fs,window_count=state['window_count'],sha256=h.hexdigest(),status='insufficient_duration_not_a_negative_identity_result'))
    result=dict(records=records,scope='real IQ format/stream acceptance only; no complete envelope window, cannot estimate detection accuracy',passed=True)
    (d/'recorded_iq.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':check_recorded_iq()
