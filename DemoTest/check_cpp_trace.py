import sys,os,json,tempfile,shutil,hashlib,subprocess
from pathlib import Path
import numpy as np
from scipy.fft import fft
from prepare_reference import prepare_reference
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples

def check_cpp_trace():
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';out=d/'扩展验证/code_trace';out.mkdir(parents=True,exist_ok=True)
    original=prepare_reference('C++基准参考源码.zip')
    work=Path(tempfile.mkdtemp(prefix='starlink_trace_'));shutil.copytree(original,work,dirs_exist_ok=True)
    p=work/'upstream/core/src/satmisc/satdetect_live.cpp';s=p.read_text();before=hashlib.sha256(p.read_bytes()).hexdigest()
    s=s.replace('#include <mutex>','#include <mutex>\n#include <fstream>')
    s=s.replace('    void frameGap(const cf32* x, size_t n) {', '    void frameGap(const cf32* x, size_t n) {\n        { std::vector<float> v(n); for(size_t j=0;j<n;j++)v[j]=std::norm(x[j]); std::ofstream f("cpp_power.f32",std::ios::binary|std::ios::app); f.write((char*)v.data(),v.size()*4); }')
    s=s.replace('            envAcc = 0; envSum = 0;', '            {static std::ofstream f("cpp_all_envelope.f32",std::ios::binary|std::ios::app);f.write((char*)&env[envFill-1],4); }\n            envAcc = 0; envSum = 0;')
    s=s.replace('        const size_t N = env.size();','        const size_t N = env.size();\n        {std::ofstream f("cpp_envelope.f32",std::ios::binary|std::ios::app);f.write((char*)env.data(),N*4);}')
    s=s.replace('        Fft f((int)N); f.forward(w.data());','        {std::ofstream f("cpp_window.cf32",std::ios::binary|std::ios::app);f.write((char*)w.data(),N*8); }\n        Fft f((int)N); f.forward(w.data());\n        {std::ofstream cf("cpp_fft.cf32",std::ios::binary|std::ios::app);cf.write((char*)w.data(),N*8);std::vector<float> v(N);for(size_t j=0;j<N;j++)v[j]=std::norm(w[j]);std::ofstream f("cpp_fft_power.f32",std::ios::binary|std::ios::app);f.write((char*)v.data(),N*4);}')
    s=s.replace('        envCount++;','        {std::ofstream f("cpp_accumulated.f32",std::ios::binary|std::ios::app);f.write((char*)envAvg.data(),N*4);}\n        envCount++;',1)
    s=s.replace('                sum += pk; ref += nb[nb.size() / 2];','                {std::ofstream f("cpp_harmonics.csv",std::ios::app);f.precision(17);f<<envCount<<","<<ppm<<","<<h<<","<<bi<<","<<pk<<","<<nb[nb.size()/2]<<"\\n";}\n                sum += pk; ref += nb[nb.size() / 2];')
    p.write_text(s);after=hashlib.sha256(p.read_bytes()).hexdigest()
    # Save instrumentation as reference patch, not production algorithm changes.
    import difflib
    (root/'DemoTest/扩展验证/code_trace/C++中间量插桩.patch').write_text(''.join(difflib.unified_diff((original/'upstream/core/src/satmisc/satdetect_live.cpp').read_text().splitlines(True),s.splitlines(True),fromfile='original',tofile='trace')),encoding='utf-8')
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    units=['satmisc/satdetect_live.cpp','satmisc/satdetect_systems.cpp','satmisc/line_tracker.cpp','satmisc/sat_id.cpp','geo/passes.cpp','geo/doppler_fit.cpp','dsp/dsp_compat.cpp']
    command=['C:/msys64/ucrt64/bin/g++.exe','-std=c++17','-O2','-flto','-D_USE_MATH_DEFINES','-DDECT2_PORTABLE','-I'+str(work/'upstream/core/include'),str(work/'main.cpp')]+[str(work/'upstream/core/src'/v) for v in units]+['-o',str(work/'trace.exe')]
    subprocess.run(command,cwd=work,env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    for name in ['cpp_power.f32','cpp_envelope.f32','cpp_all_envelope.f32','cpp_window.cf32','cpp_fft.cf32','cpp_fft_power.f32','cpp_accumulated.f32','cpp_harmonics.csv']:(out/name).write_bytes(b'')
    with (out/'cpp.csv').open('w') as f:subprocess.run([str(work/'trace.exe'),'../../ut_matlab_stream.sigmf-data','6000000','65536'],cwd=out,env=env,stdout=f,check=True)
    x=np.memmap(d/'ut_matlab_stream.sigmf-data',dtype='<c8',mode='r');power=x.real*x.real+x.imag*x.imag
    cpower=np.memmap(out/'cpp_power.f32',dtype='<f4',mode='r');assert cpower.size==power.size
    np.testing.assert_array_equal(power,cpower)
    envp=np.add.accumulate(power[:power.size//30*30].reshape(-1,30),axis=1,dtype=np.float32)[:,-1]/np.float32(30)
    ce=np.fromfile(out/'cpp_envelope.f32',dtype='<f4');np.testing.assert_array_equal(envp[:ce.size],ce)
    n=65536;first=envp[:n];w=((first.astype(np.float64)-first.mean(dtype=np.float64))*(.5-.5*np.cos(2*np.pi*np.arange(n)/n))).astype(np.complex64)
    all_w=np.fromfile(out/'cpp_window.cf32',dtype='<c8').reshape(-1,n)
    np.testing.assert_array_equal(w,all_w[0])
    np.testing.assert_array_equal(envp,np.fromfile(out/'cpp_all_envelope.f32',dtype='<f4'))
    for k in range(all_w.shape[0]):
        e=envp[k*n:(k+1)*n];expected=((e.astype(np.float64)-e.mean(dtype=np.float64))*(.5-.5*np.cos(2*np.pi*np.arange(n)/n))).astype(np.complex64)
        np.testing.assert_array_equal(expected,all_w[k])
    z=fft(w);pw=z.real*z.real+z.imag*z.imag;all_truth=np.fromfile(out/'cpp_fft_power.f32',dtype='<f4').reshape(-1,n);truth=all_truth[0]
    fft_complex=np.fromfile(out/'cpp_fft.cf32',dtype='<c8').reshape(-1,n)
    fft_error=float(np.linalg.norm(fft(all_w,axis=1).astype(np.complex128)-fft_complex)/np.linalg.norm(fft_complex));assert fft_error<1e-5
    error=float(np.linalg.norm(pw.astype(np.float64)-truth)/np.linalg.norm(truth));assert error<1e-5
    state=create_detector(6000000,12075117187.5)
    for i in range(0,x.size,65536):process_samples(state,x[i:i+65536],x[i:i+65536].size,6000000,12075117187.5)
    all_acc=np.fromfile(out/'cpp_accumulated.f32',dtype='<f4').reshape(-1,n);acc=all_acc[-1];err2=float(np.linalg.norm(state['spectrum'].astype(np.float64)-acc)/np.linalg.norm(acc));assert err2<1e-5
    harmonics=np.loadtxt(out/'cpp_harmonics.csv',delimiter=',')
    assert harmonics.shape==(6*31*8,6)
    ratios=[]
    for k in range(1,7):
        values=[]
        for ppm in range(-60,61,4):
            a=harmonics[(harmonics[:,0]==k)&(harmonics[:,1]==ppm)]
            values.append(a[:,4].sum()/a[:,5].sum())
        ratios.append(10*np.log10(max(values)))
    from starlink_detector.analyze_envelope import analyze_envelope
    check=create_detector(6000000,12075117187.5);levels=[]
    for start in range(0,ce.size,65536):
        analyze_envelope(check,ce[start:start+65536]);levels.append(check['feature_db'])
    expected_power=(fft(all_w,axis=1).real**2+fft(all_w,axis=1).imag**2).astype(np.float32)
    all_power_error=float(np.linalg.norm(expected_power.astype(np.float64)-all_truth)/np.linalg.norm(all_truth));assert all_power_error<1e-5
    trajectory_error=float(np.linalg.norm(np.cumsum(expected_power,axis=0,dtype=np.float32).astype(np.float64)-all_acc)/np.linalg.norm(all_acc));assert trajectory_error<1e-5
    harmonic_error=float(np.max(np.abs(np.array(ratios)-levels)));assert harmonic_error<0.0001
    assert (out/'cpp.csv').read_bytes()==(d/'ut_matlab_stream_cpp.csv').read_bytes(), 'instrumentation changed telemetry'
    result=dict(all_fft_power_relative_l2=all_power_error,instrumented_telemetry_exact_to_unmodified=True,exported_windows=int(all_w.shape[0]),all_group_envelope_points=int(envp.size),fft_complex_relative_l2=fft_error,accumulation_trajectory_relative_l2=trajectory_error,harmonic_records=int(harmonics.shape[0]),reconstructed_feature_error_db=harmonic_error,original_sha256=before,instrumented_sha256=after,power_samples=int(cpower.size),envelope_samples=int(ce.size),power_exact=True,envelope_exact=True,window_exact=True,fft_power_relative_l2=error,accumulated_relative_l2=err2,final_feature_db=state['feature_db'],scope='observability-only patch in temporary reference copy; complete arrays for this finite input, not all possible inputs')
    (d/'cpp_trace.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':check_cpp_trace()
