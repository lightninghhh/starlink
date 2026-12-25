import sys,json,tempfile,copy,warnings,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.read_iq import read_iq
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.analyze_envelope import analyze_envelope

def check_adversarial():
    d=Path(__file__).resolve().parent;results=[]
    valid={'global':{'core:datatype':'cf32_le','core:version':'1.0.0','core:sample_rate':200000},'captures':[{'core:sample_start':0,'core:frequency':0}],'annotations':[]}
    cases=[('top_list',[],True),('global_missing',{},True),('global_list',{'global':[]},True)]
    for key,values in [('core:sample_rate',[None,True,'200000',0,-1,float('nan'),float('inf'),10**1000]),('core:num_channels',[0,2,True,'1']),('core:offset',[1,-1,True]),('core:trailing_bytes',[1,True]),('core:version',[None,1,'']),('core:datatype',['cf64_le','rf32_le','cf32_be'])]:
        for v in values:
            m=copy.deepcopy(valid);m['global'][key]=v;cases.append((key+repr(v),m,True))
    for key,values in [('core:sample_start',[None,True,-1,1,'0']),('core:frequency',[None,True,'0',float('nan'),float('inf'),10**1000]),('core:header_bytes',[1,True,-1])]:
        for v in values:
            m=copy.deepcopy(valid);m['captures'][0][key]=v;cases.append((key+repr(v),m,True))
    for value in [None,{},[],[None],[{},{}]]:
        m=copy.deepcopy(valid);m['captures']=value;cases.append(('captures'+repr(value),m,True))
    for value in [None,{},[None],[{'core:sample_start':-1}],[{'core:sample_start':100}],[{'core:sample_start':0,'core:sample_count':100}]]:
        m=copy.deepcopy(valid);m['annotations']=value;cases.append(('annotations'+repr(value),m,True))
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'test.sigmf-meta';data=Path(td)/'test.sigmf-data';np.ones(4,np.complex64).tofile(data)
        for label,meta,reject in cases:
            p.write_text(json.dumps(meta))
            with np.testing.assert_raises(ValueError):read_iq(p)
            results.append(label)
        p.write_text('{bad json')
        with np.testing.assert_raises(ValueError):read_iq(p)
        p.write_bytes(b'\xff\xfe\xff')
        with np.testing.assert_raises(ValueError):read_iq(p)
        for size in range(1,8):
            p.write_text(json.dumps(valid));data.write_bytes(bytes(size))
            with np.testing.assert_raises(ValueError):read_iq(p)
        data.write_bytes(b'');x,info=read_iq(p);assert x.size==0
    amplitudes=[]
    for amp in [0,1e-40,1e-20,1e-10,1,1e4,1e10,1e19,np.finfo(np.float32).max]:
        state=create_detector(200000,0);x=np.full(65536,amp,dtype=np.complex64)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error',RuntimeWarning);process_samples(state,x,x.size,200000,0)
            assert np.isfinite(state['spectrum']).all();amplitudes.append({'amplitude':float(amp),'result':'finite'})
        except FloatingPointError:
            assert state['invalid'];amplitudes.append({'amplitude':float(amp),'result':'explicit_error_and_state_invalidated'})
            with np.testing.assert_raises(FloatingPointError):process_samples(state,np.zeros(1,np.complex64),1,200000,0)
    varied=[]
    for amp in [1e-20,1,1e4,1e10,1e19]:
        state=create_detector(200000,0);x=(amp*(1+.1*np.cos(2*np.pi*750*np.arange(65536)/200000))).astype(np.complex64)
        try:
            process_samples(state,x,x.size,200000,0);assert np.isfinite(state['spectrum']).all();result='finite'
        except FloatingPointError:
            assert state['invalid'];result='explicit_error_and_state_invalidated'
        varied.append(dict(amplitude=amp,result=result))
    for fs in [1e-300,1e308]:
        state=create_detector(fs,0);process_samples(state,np.ones(1,np.complex64),1,fs,0)
    with np.testing.assert_raises(ValueError):create_detector(10**1000,0)
    tiny=float(np.nextafter(0.,1.));state=create_detector(tiny,0)
    with np.testing.assert_raises(FloatingPointError):process_samples(state,np.ones(1,np.complex64),1,tiny,0)
    # Long-window repeated calculation plus accelerated accumulation-overflow boundary.
    t=time.perf_counter();state=create_detector(200000,0);n=np.arange(65536);env=(1+.1*np.cos(2*np.pi*750*n/200000)).astype(np.float32)
    for k in range(1000):analyze_envelope(state,env)
    assert state['window_count']==1000 and np.isfinite(state['spectrum']).all()
    forced=create_detector(200000,0);forced['spectrum'][:]=np.finfo(np.float32).max/3
    analyze_envelope(forced,env)
    assert forced['spectrum_scale']>1 and np.isfinite(forced['spectrum']).all()
    report=dict(metadata_rejections=len(cases)+2+7,metadata_cases=results,amplitude_tests=amplitudes,varied_amplitude_tests=varied,extreme_rate_checks_passed=True,long_window_count=1000,equivalent_envelope_seconds=1000*65536/200000,long_test_wall_seconds=time.perf_counter()-t,forced_overflow_scale=forced['spectrum_scale'],scope='finite adversarial suite; long accumulation tested directly, not infinite-time proof')
    (d/'adversarial.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':check_adversarial()
