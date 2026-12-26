import sys,os,csv,json,subprocess,time,hashlib
from pathlib import Path
from resolve_reference import resolve_reference
import numpy as np
from build_mode_reference import build_mode_reference
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_mode import create_mode
from starlink_detector.get_mode_config import get_mode_config
from starlink_detector.configure_mode import configure_mode
from starlink_detector.query_readiness import query_readiness
from starlink_detector.set_threshold import set_threshold
from starlink_detector.set_center_frequency import set_center_frequency
from starlink_detector.reset_receiver import reset_receiver
from starlink_detector.clear_results import clear_results
from starlink_detector.feed_mode import feed_mode
from starlink_detector.read_telemetry import read_telemetry
from starlink_detector.format_summary import format_summary

def check_mode_contract():
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';out=d/'模式级验证';out.mkdir(exist_ok=True);t0=time.perf_counter()
    exe=d/'cpp-reference/starlink_mode_test.exe'
    build_path=d/'mode_reference_build.json'
    current_archives={name:hashlib.sha256(resolve_reference(name).read_bytes()).hexdigest() for name in ['C++基准参考源码.zip','Starlink整模式源码基线.zip','模式级C++测试驱动.zip']}
    build=json.loads(build_path.read_text(encoding='utf-8')) if build_path.exists() else {}
    if not exe.exists() or build.get('archives')!=current_archives or build.get('executable_sha256')!=hashlib.sha256(exe.read_bytes()).hexdigest():exe=build_mode_reference()
    commands=['ready','read 0','feed 0','feed 31','threshold 12','centre 12075117187.5','configure 200000','ready','read 0','feed 31','read 1','read 0','read 999','feed 0','feed 1','feed 327680','threshold 100','read 0','feed 65536','threshold 0','feed 65536','threshold -1','centre 0','read 0','feed 65536','reset','read 0','feed 0','read 0','feed 1','clear','read 0','feed 31','reset','clear','feed 11','feed 0','read 0','feed 19','configure 6000000','feed 31','centre 15000000000','read 0','feed 1','feed 1600000','configure 20000000','feed 10007','feed 1','clear','feed 0','configure 200000','threshold 8','feed 393216','threshold 100','feed 131072','threshold 0','feed 131072','read 0','reset','feed 0','feed 0','feed 65536','configure 200000','feed 327680','read 1','read 999']
    count=sum(int(v.split()[1]) for v in commands if v.startswith('feed '));rng=np.random.default_rng(617);idx=np.arange(count,dtype=np.float64)
    x=(np.sqrt(1+.4*np.cos(2*np.pi*750*idx/200000))+.05*(rng.normal(size=count)+1j*rng.normal(size=count))).astype('<c8');x[100]=complex(float('nan'),0);x[101]=complex(0,float('inf'));x.tofile(out/'input.cf32')
    (out/'commands.txt').write_text('\n'.join(commands)+'\n',encoding='ascii');env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    with (out/'cpp.csv').open('w') as f:subprocess.run([str(exe),'input.cf32','commands.txt','profile.tsv'],cwd=out,env=env,stdout=f,check=True)
    cpp=list(csv.DictReader((out/'cpp.csv').open()));profile=get_mode_config();flat={'family':profile['family']}
    for section in ['system','tuning']:
        for key,value in profile[section].items():flat[section+'.'+key]=value
    reference_profile=dict(csv.reader((out/'profile.tsv').open(),delimiter='\t'));assert set(flat)==set(reference_profile)
    for key,value in flat.items():
        if key.endswith('.name'):
            assert reference_profile[key]==json.loads((d/'reference_inputs.json').read_text(encoding='utf-8'))['upstream_mode_name']
            assert value=='Starlink Periodic Feature Detector'
        elif isinstance(value,str):assert value==reference_profile[key],key
        else:assert float(value)==float(reference_profile[key]),key
    mode=create_mode();cursor=0;records=[];max_db=0.;max_time=0.;comparisons=0
    for i,(line,reference) in enumerate(zip(commands,cpp)):
        words=line.split();op=words[0];last=0
        if op=='configure':configure_mode(mode,float(words[1]))
        elif op=='centre':set_center_frequency(mode,float(words[1]))
        elif op=='threshold':set_threshold(mode,float(words[1]))
        elif op=='reset':reset_receiver(mode)
        elif op=='clear':clear_results(mode)
        elif op=='feed':
            n=int(words[1]);feed_mode(mode,x[cursor:cursor+n],n);cursor+=n
        elif op=='read':last=int(words[1])
        result=read_telemetry(mode,last)
        assert query_readiness(mode)==bool(int(reference['ready'])),(i,line,'ready')
        assert (result is not None)==bool(int(reference['has'])),(i,line,'has')
        if result is not None:
            for key in ['seq','standard','state','dataValid','blocksOk','blocksBad','catalog']:
                assert int(result[key])==int(reference[key]),(i,line,key,result[key],reference[key]);comparisons+=1
            for key in ['lines','channels','spectrum','frames']:assert len(result[key])==int(reference[key]),(i,line,key)
            for key in ['inputRate','centreHz','cfoHz','levelDb','binHz']:assert float(result[key])==float(reference[key]),(i,line,key)
            error=abs(result['timeSec']-float(reference['timeSec']));max_time=max(max_time,error);assert error<=1/result['inputRate']
            frame=result['frames'][0]
            for pykey,cppkey in [('rateHz','rateHz'),('measuredHz','measuredHz'),('levelDb','frameDb')]:
                error=abs(float(frame[pykey])-float(reference[cppkey]));assert error<(.05 if pykey=='levelDb' else 1e-9),(i,line,pykey,error)
                if pykey=='levelDb':max_db=max(max_db,error)
            assert frame['detected']==bool(int(reference['detected'])) and frame['name']=='Starlink Periodic Feature Detector' and reference['name']==json.loads((d/'reference_inputs.json').read_text(encoding='utf-8'))['upstream_mode_name']
            assert abs(result['snrDb']-float(reference['snrDb']))<.05
            expected_summary=reference['summary']
            if frame['detected']:
                original_name=json.loads((d/'reference_inputs.json').read_text(encoding='utf-8'))['upstream_mode_name']
                assert expected_summary.startswith(original_name+' detected: ')
                expected_summary='Starlink Periodic Feature Detector'+expected_summary[len(original_name):]
            assert format_summary(result)==expected_summary,(i,line,'summary')
        records.append(dict(event=i,command=line,ready=query_readiness(mode),has=result is not None,telemetry=result))
    assert len(cpp)==len(commands) and cursor==count
    # Explicit high-value checks, not merely "the programs both ran".
    both=commands.index('reset',commands.index('clear')+1);assert commands[both:both+4]==['reset','clear','feed 11','feed 0']
    assert records[both+2]['telemetry']['timeSec']==11/200000 and not records[both+3]['has']
    assert max(r['telemetry']['blocksOk'] for r in records if r['has'])>=2
    after_reset=commands.index('feed 0',commands.index('reset'));assert not records[after_reset]['has']
    assert records[after_reset+2]['telemetry']['seq']>1
    # Returned snapshots cannot modify shared receiver state.
    last=read_telemetry(mode);last['frames'][0]['name']='changed';assert read_telemetry(mode)['frames'][0]['name']=='Starlink Periodic Feature Detector'
    a=get_mode_config();a['system']['frameHz']=1;assert get_mode_config()['system']['frameHz']==750
    second=create_mode();assert not query_readiness(second) and read_telemetry(second) is None
    invalid_tests=0
    for bad in [True,float('nan'),float('inf'),'200000',np.array([200000]),10**1000]:
        for call in [(set_threshold,(mode,bad)),(set_center_frequency,(mode,bad)),(configure_mode,(mode,bad))]:
            with np.testing.assert_raises(ValueError):call[0](*call[1])
            invalid_tests+=1
    for rate in [0,-1]:
        with np.testing.assert_raises(ValueError):configure_mode(mode,rate)
        invalid_tests+=1
    for bad in [-1,True,2**64,np.array([1])]:
        with np.testing.assert_raises(ValueError):read_telemetry(mode,bad)
        invalid_tests+=1
    for bad in [np.zeros(1,np.float32),np.zeros((1,1),np.complex64),np.zeros(1,np.complex128)]:
        with np.testing.assert_raises(TypeError):feed_mode(mode,bad,bad.size)
        invalid_tests+=1
    with np.testing.assert_raises(ValueError):feed_mode(mode,np.zeros(1,np.complex64),2)
    broken=create_mode(200000,0);huge=np.full(3,np.finfo(np.float32).max,np.complex64)
    with np.testing.assert_raises(FloatingPointError):feed_mode(broken,huge,3)
    assert not query_readiness(broken);reset_receiver(broken);feed_mode(broken,np.zeros(1,np.complex64),1);assert query_readiness(broken)
    (out/'python.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    report=dict(upstream_commit='d411bcfdc2e2cef0ca376d21c677d8a267a1b671',commands=len(commands),input_samples=count,profile_fields=len(flat),discrete_field_comparisons=comparisons,max_feature_error_db=max_db,max_time_error_seconds=max_time,invalid_parameter_rejections=invalid_tests+1,reset_clear_short_circuit_matched=True,sequence_survives_reset=True,detection_event_counter_matched=True,copied_telemetry_isolated=True,numerical_failure_recovery_passed=True,scope='stage 2 receiver contracts; synthetic periodic control probe, not real identity validation',wall_seconds=time.perf_counter()-t0,passed=True)
    (d/'mode_contract.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':check_mode_contract()
