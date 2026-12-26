import sys,os,json,tempfile,shutil,subprocess,hashlib
from pathlib import Path
import numpy as np
import io,pickle
from resolve_numpy_class import resolve_numpy_class
from prepare_reference import prepare_reference
from load_recorded_envelope import load_recorded_envelope
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.analyze_envelope import analyze_envelope

def check_recorded_envelopes():
    restricted=type('RestrictedTestUnpickler',(pickle.Unpickler,),{'find_class':resolve_numpy_class})
    try:restricted(io.BytesIO(b'cos\nsystem\n.')).load()
    except ValueError:pass
    else:raise AssertionError('unsafe pickle global accepted')
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';out=d/'RealData';records=[]
    ref=prepare_reference('C++基准参考源码.zip');work=Path(tempfile.mkdtemp(prefix='starlink_real_'));shutil.copytree(ref,work,dirs_exist_ok=True)
    hp=work/'upstream/core/include/dect2/satmisc/satdetect_live.h'
    text=hp.read_text();assert 'private:' in text;hp.write_text(text.replace('private:','public:'))
    # Expose only the envelope stage in a temporary reference copy. No synthetic IQ reconstruction.
    main='''#include "upstream/core/src/satmisc/satdetect_live.cpp"
#include <fstream>
#include <iostream>
#include <iomanip>
int main(int argc,char**argv){dect2::SatDetectReceiver rx;for(auto &s:dect2::satmisc::satSystems())if(std::string(s.id)=="starlink"){rx.setSystem(s.stdMode);break;}rx.configure(10000);auto &m=*rx.p_;m.envRate=10000;std::ifstream f(argv[1],std::ios::binary);while(f.read((char*)m.env.data(),65536*4)){m.envBlock();std::cout<<m.envCount<<","<<std::setprecision(12)<<m.frame.levelDb<<","<<m.frame.measuredHz<<"\\n";}}
'''
    (work/'real.cpp').write_text(main)
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    units=['satmisc/satdetect_systems.cpp','satmisc/line_tracker.cpp','satmisc/sat_id.cpp','geo/passes.cpp','geo/doppler_fit.cpp','dsp/dsp_compat.cpp']
    cmd=['C:/msys64/ucrt64/bin/g++.exe','-std=c++17','-O2','-flto','-D_USE_MATH_DEFINES','-DDECT2_PORTABLE','-I'+str(work/'upstream/core/include'),str(work/'real.cpp')]+[str(work/'upstream/core/src'/v) for v in units]+['-o',str(work/'real.exe')]
    compiled=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True)
    if compiled.returncode:raise RuntimeError(compiled.stderr[-6000:])
    expected=json.loads((out/'sources.json').read_text(encoding='utf-8'))
    assert len(expected)==5,'expected five explicit real envelope fixtures'
    paths=[out/item['name'] for item in expected]
    for path,item in zip(paths,expected):
        assert path.is_file() and path.stat().st_size==item['bytes'],('missing real envelope',path)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'],('real envelope hash mismatch',path)
    for i,path in enumerate(paths):
        data=load_recorded_envelope(path);v=np.asarray(data['envelope'],dtype=np.float32);v.tofile(work/'input.f32')
        proc=subprocess.run([str(work/'real.exe'),'input.f32'],cwd=work,env=env,capture_output=True,text=True,check=True)
        (out/(path.stem+'_cpp.csv')).write_text(proc.stdout)
        cpp=np.loadtxt(proc.stdout.splitlines(),delimiter=',',ndmin=2);state=create_detector(10000,11575000000);levels=[]
        for start in range(0,len(v)-65535,65536):analyze_envelope(state,v[start:start+65536]);levels.append(state['feature_db'])
        error=float(np.max(np.abs(cpp[:,1]-levels)));assert error<0.0001
        records.append(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),envelope_sample_rate_hz=10000,sample_count=len(v),duration_seconds=len(v)/10000,full_windows=state['window_count'],tail_samples=len(v)%65536,final_feature_db=state['feature_db'],detected=bool(state['window_count']>=4 and state['feature_db']>5),source_z_score=float(data['z_score']),source_peak_hz=float(data['peak_freq_hz']),cpp_python_max_error_db=error))
    result=dict(records=records,total_seconds=sum(r['duration_seconds'] for r in records),scope='public author-labeled selected real envelopes; envelope stage only; not raw IQ, not independent ground truth, no real accuracy estimate',source='https://github.com/ece257b/starlink-passive-detection',passed=True)
    (d/'recorded_envelopes.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':check_recorded_envelopes()
