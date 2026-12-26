import sys,os,csv,json,hashlib,subprocess,time,math,shutil
from pathlib import Path
from resolve_reference import resolve_reference
import numpy as np
from build_generator_reference import build_generator_reference
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_generator import create_generator
from starlink_detector.configure_generator import configure_generator
from starlink_detector.generate_samples import generate_samples
from starlink_detector.quantize_samples import quantize_samples
from starlink_detector.modulate_symbols import modulate_symbols
from starlink_detector.create_mode import create_mode
from starlink_detector.feed_mode import feed_mode

def check_generator_contract(quick=False):
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';out=d/'内置源验证';out.mkdir(exist_ok=True);start=time.perf_counter()
    exe=d/'cpp-reference/starlink_generator_test.exe';trace=d/'cpp-reference/starlink_generator_trace.exe';ref=root/'Doc/参考文献';build_file=d/'generator_reference_build.json'
    archives={name:hashlib.sha256(resolve_reference(name).read_bytes()).hexdigest() for name in ['C++基准参考源码.zip','Starlink整模式源码基线.zip','内置源C++测试驱动.zip']};build=json.loads(build_file.read_text(encoding='utf-8')) if build_file.exists() else {}
    if not exe.exists() or not trace.exists() or build.get('archives')!=archives or any(hashlib.sha256(p.read_bytes()).hexdigest()!=build.get('executables',{}).get(p.name) for p in [exe,trace]):build_generator_reference()
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','');probes=[];chunk_cases=[]
    # Finite-value converter oracle: include all half-step neighborhoods and saturation.
    half=(np.arange(-130,131,dtype=np.float32)+np.float32(.5))/np.float32(128)
    values=np.concatenate([np.nextafter(half,np.float32(-np.inf)),half,np.nextafter(half,np.float32(np.inf)),np.array([0,-1,127/128,2,-2,np.finfo(np.float32).max,-np.finfo(np.float32).max],np.float32)])
    if values.size%2:values=np.append(values,np.float32(0))
    iq=values.view(np.complex64);iq.tofile(out/'quantizer_input.cf32');golden_count=0
    for gain in [0.,.5,1.,2.,-1.]:
        subprocess.run([str(exe),'quantize','quantizer_input.cf32',str(gain),'quantizer_cpp.cf32'],cwd=out,env=env,check=True)
        native=np.fromfile(out/'quantizer_cpp.cf32',dtype='<c8');actual=quantize_samples(iq,gain)
        assert actual.tobytes()==native.tobytes(),('quantizer',gain);golden_count+=native.size
    # Kernel coefficients and guard positions are observed inside original makeSymbol/ofdmGapSample.
    for fs in [250000,6000000,20000000,240000000]:
        n=max(65536,int(math.ceil(3*fs/750)));args=[str(fs),'0','0',str(n),'65536','0','0','32','30','0','0','0','0']
        original=subprocess.run([str(exe),*args,'original_probe.cf32','original_probe.csv'],cwd=out,env=env,capture_output=True,text=True,check=True)
        observed=subprocess.run([str(trace),*args,'observed_probe.cf32','observed_probe.csv'],cwd=out,env=env,capture_output=True,text=True,check=True)
        assert (out/'original_probe.cf32').read_bytes()==(out/'observed_probe.cf32').read_bytes(),'trace changed generator output'
        coefficients=np.fromfile(out/'native_coefficients.cf32',dtype='<c8').reshape(-1,32);ns=int(math.floor(1056/240e6*fs+.5));native=np.fromfile(out/'native_symbols.cf32',dtype='<c8').reshape(-1,ns)
        generated=modulate_symbols(coefficients,ns);error=float(np.max(np.abs(generated-native)));assert error<2e-6,(fs,error)
        np.save(out/('kernel_'+str(fs)+'.npy'),dict(coefficients=coefficients,cpp_symbols=native))
        guards=np.fromfile(out/'native_guards.u8',dtype=np.uint8).astype(bool);assert guards.size==n
        normal=create_generator(fs,snr_db=0);zero=create_generator(fs,snr_db=-10000)
        signal=generate_samples(normal,n,False);noise=generate_samples(zero,n,False)
        assert np.array_equal(signal[guards],noise[guards]),('guard_positions',fs)
        assert np.mean(np.abs(signal[~guards]-noise[~guards])**2)>0
        probes.append(dict(sample_rate_hz=fs,symbol_samples=ns,symbol_count=coefficients.shape[0],kernel_max_abs_error=error,guard_samples=int(guards.sum()),trace_unchanged=True))
        # Fixed internal cache and separate random streams must be independent of caller chunking.
        for noise_only in [False,True]:
            for quantized in [False,True]:
                a=create_generator(fs,snr_db=0,noise_only=noise_only);b=create_generator(fs,snr_db=0,noise_only=noise_only)
                total=100007;whole=generate_samples(a,total,quantized);parts=np.concatenate([generate_samples(b,k,quantized) for k in [1,30,10007,65536,total-75574]])
                np.testing.assert_array_equal(whole,parts);assert whole.dtype==np.complex64 and whole.shape==(total,)
                chunk_cases.append(dict(fs=fs,noise_only=noise_only,quantized=quantized,max_error=0.))
    # Original source rebuilds its generator on settings change, including Signal/Noise switching.
    state=create_generator(6000000,snr_db=0);initial=generate_samples(state,65536,False);configure_generator(state,noise_only=True);noise=generate_samples(state,65536,False)
    np.testing.assert_array_equal(noise,generate_samples(create_generator(6000000,snr_db=0,noise_only=True),65536,False))
    configure_generator(state,noise_only=False);np.testing.assert_array_equal(initial,generate_samples(state,65536,False))
    for option in (dict(cfo_hz=15000),dict(sro_ppm=100),dict(echo_db=12),dict(echo_delay=30)):
        with np.testing.assert_raises(ValueError):create_generator(6000000,**option)
    empty=create_generator(6000000,snr_db=0);assert generate_samples(empty,0).size==0 and empty['samples_generated']==0
    # Saturation/gain path must be the converter applied to exactly the same raw samples.
    gain_cases=0
    for gain_db in [42.,62.,76.]:
        a=create_generator(6000000,snr_db=0,gain_model=True,lna_db=gain_db,vga_db=0);b=create_generator(6000000,snr_db=0,gain_model=True,lna_db=gain_db,vga_db=0)
        np.testing.assert_array_equal(generate_samples(a,65536,True),quantize_samples(generate_samples(b,65536,False),np.float32(10**((gain_db-62)/20))));gain_cases+=1
    invalid=0
    for kwargs in [dict(sample_rate_hz=0),dict(sample_rate_hz=1000),dict(sample_rate_hz=True),dict(snr_db=float('nan')),dict(snr_db=10000),dict(seed=-1),dict(seed=True),dict(noise_only=1),dict(gain_model='yes'),dict(lna_db=float('inf')),dict(sample_rate_hz=1e300),dict(echo_delay=-1)]:
        config=dict(sample_rate_hz=6000000);config.update(kwargs)
        with np.testing.assert_raises(ValueError):create_generator(**config)
        invalid+=1
    for count in [-1,True,1.5]:
        with np.testing.assert_raises(ValueError):generate_samples(state,count)
        invalid+=1
    before=state['samples_generated']
    with np.testing.assert_raises(ValueError):configure_generator(state,noise_only='bad')
    assert state['samples_generated']==before
    assert generate_samples(create_generator(1000,noise_only=True),31,False).size==31
    statistics=[]
    settings=[(6000000,False,0.,False)] if quick else [(fs,noise,snr,q) for fs in [6000000,20000000] for noise,snr in [(False,-5.),(False,0.),(False,10.),(True,0.)] for q in [False,True]]
    for fs,noise_only,snr,quantized in settings:
        n=600000 if quick else int(2*fs);name=f"fs{fs}_{'noise' if noise_only else 'signal'}_snr{snr:g}_{'adc8' if quantized else 'raw'}";args=[str(fs),str(snr),str(int(noise_only)),str(n),'65536',str(int(quantized)),'0','32','30','0','0','0','0']
        proc=subprocess.run([str(exe),*args,'native_input.cf32','native_telemetry.csv'],cwd=out,env=env,capture_output=True,text=True,check=True);native_stats=json.loads(proc.stdout);native_rows=list(csv.DictReader((out/'native_telemetry.csv').open()));mode=create_mode(fs,11325e6);rows=[];h=hashlib.sha256();seen=0
        with (out/'native_input.cf32').open('rb') as f:
            while True:
                block=np.fromfile(f,dtype='<c8',count=65536)
                if not block.size:break
                if not seen:block.tofile(out/(name+'_cpp_prefix.cf32'))
                seen+=block.size;h.update(block.tobytes());result=feed_mode(mode,block,block.size)
                if result is not None:rows.append(result)
        assert seen==n and len(rows)==len(native_rows)
        max_error=max(abs(r['frames'][0]['levelDb']-float(c['feature_db'])) for r,c in zip(rows,native_rows))
        assert max_error<.05 and all(r['dataValid']==bool(int(c['detected'])) for r,c in zip(rows,native_rows))
        own=create_generator(fs,snr_db=snr,noise_only=noise_only);own_mode=create_mode(fs,11325e6);power=0.;count=0;first=None
        while count<n:
            block=generate_samples(own,min(65536,n-count),quantized)
            if first is None:first=block.copy();block.tofile(out/(name+'_python_prefix.cf32'))
            power+=float(np.sum(block.real*block.real+block.imag*block.imag,dtype=np.float64));feed_mode(own_mode,block,block.size);count+=block.size
        mean=power/n;error=abs(mean-native_stats['mean_power'])/native_stats['mean_power'];assert error<=.10,(name,error)
        if noise_only:
            expected=.05**2;assert abs(mean-expected)/expected<.05
            if not quick:assert not rows[-1]['dataValid'] and not own_mode['published']['dataValid']
        if not quick and not noise_only and snr==10:assert rows[-1]['dataValid'] and own_mode['published']['dataValid']
        (out/(name+'_cpp.csv')).write_text((out/'native_telemetry.csv').read_text(),encoding='utf-8')
        record=dict(case=name,sample_rate_hz=fs,center_frequency_label_hz=11325e6,samples=n,seconds=n/fs,datatype='cf32_le',shape=[n],cpp_mean_power=native_stats['mean_power'],python_mean_power=mean,power_relative_error=error,same_cpp_input_receiver_max_error_db=max_error,cpp_detected=rows[-1]['dataValid'],python_own_detected=own_mode['published']['dataValid'],cpp_feature_db=rows[-1]['frames'][0]['levelDb'],python_own_feature_db=own_mode['published']['frames'][0]['levelDb'],cpp_input_sha256=h.hexdigest())
        statistics.append(record);print(name,'power_error',round(error,6),'native_detected',record['cpp_detected'],'python_own_detected',record['python_own_detected'],flush=True)
        (out/'native_input.cf32').write_bytes(b'')
    for name in ['original_probe.cf32','observed_probe.cf32','native_coefficients.cf32','native_symbols.cf32','native_guards.u8']:
        (out/name).write_bytes(b'')
    report=dict(quick=quick,passed=True,kernel_probes=probes,chunk_invariance_cases=chunk_cases,quantizer_golden_complex_values=golden_count,gain_cases=gain_cases,invalid_parameter_rejections=invalid,switch_restarts_passed=True,unsupported_impairments_rejected=True,statistics=statistics,max_power_relative_error=max(r['power_relative_error'] for r in statistics),max_same_input_receiver_error_db=max(r['same_cpp_input_receiver_max_error_db'] for r in statistics),wall_seconds=time.perf_counter()-start,random_stream_caveat='separate NumPy MT19937 streams; statistically matched, not C++ random bit identity',scope='native-source functional/structure/numeric validation; no real Starlink accuracy claim')
    (d/('generator_quick.json' if quick else 'generator_contract.json')).write_text(json.dumps(report,indent=2),encoding='utf-8');print('GENERATOR_CONTRACT_PASSED',report['wall_seconds'],flush=True)

if __name__=='__main__':check_generator_contract('--quick' in sys.argv)
