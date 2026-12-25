import sys,os,json,subprocess,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_generator import create_generator
from starlink_detector.configure_generator import configure_generator
from starlink_detector.generate_samples import generate_samples
from starlink_detector.quantize_samples import quantize_samples
from build_generator_reference import build_generator_reference

def check_generator_gain():
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';out=d/'内置源增益验证';out.mkdir(exist_ok=True);exe=d/'cpp-reference/starlink_generator_test.exe'
    if not exe.exists():exe=build_generator_reference()
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','');n=65536
    args=['6000000','0','0',str(n),'65536','0','0','32','30','0','0','0','0','raw.cf32','raw.csv']
    subprocess.run([str(exe),*args],cwd=out,env=env,check=True,stdout=subprocess.PIPE);raw=np.fromfile(out/'raw.cf32',dtype='<c8');cases=[]
    for gain_model,lna,vga,amp in [(False,100,100,True),(True,22,20,False),(True,32,30,True),(True,31.5,30.5,False),(True,40,40,False)]:
        args=['6000000','0','0',str(n),'65536','1',str(int(gain_model)),str(lna),str(vga),str(int(amp)),'0','0','0','adc.cf32','adc.csv']
        subprocess.run([str(exe),*args],cwd=out,env=env,check=True,stdout=subprocess.PIPE);native=np.fromfile(out/'adc.cf32',dtype='<c8')
        expected_gain=np.float32(10**((lna+vga+(14 if amp else 0)-62)/20)) if gain_model else np.float32(1)
        generator=create_generator(6000000,snr_db=0,gain_model=gain_model,lna_db=lna,vga_db=vga,amp_on=amp)
        assert generator['gain']==expected_gain
        actual=quantize_samples(raw,generator['gain']);assert actual.tobytes()==native.tobytes()
        cases.append(dict(gain_model=gain_model,lna_db=lna,vga_db=vga,amp_on=amp,gain=float(expected_gain),samples=n,exact=True))
    ignored_args=['6000000','0','0',str(n),'65536','0','0','32','30','0','15000','100','12','ignored.cf32','ignored.csv']
    subprocess.run([str(exe),*ignored_args],cwd=out,env=env,check=True,stdout=subprocess.PIPE)
    assert raw.tobytes()==(out/'ignored.cf32').read_bytes()
    rounding=[];boundary=.5/(1056.0/240e6)
    for fs in [float(np.nextafter(boundary,0)),boundary,float(np.nextafter(boundary,np.inf))]:
        args=[repr(fs),'0','0','1','1','0','0','32','30','0','0','0','0','rounded.cf32','rounded.csv']
        native=subprocess.run([str(exe),*args],cwd=out,env=env,capture_output=True)
        try:create_generator(fs,snr_db=0);accepted=True
        except ValueError:accepted=False
        assert accepted==(native.returncode==0)
        rounding.append(dict(sample_rate_hz=fs,accepted=accepted))
    # Safety extensions and reproducibility controls, separate from C++ random bit identity.
    for value in [complex(float('nan'),0),complex(0,float('inf'))]:
        with np.testing.assert_raises(ValueError):quantize_samples(np.array([value],np.complex64))
    a=create_generator(6000000,snr_db=0,seed=78);b=create_generator(6000000,snr_db=0,seed=78);np.testing.assert_array_equal(generate_samples(a,8192),generate_samples(b,8192))
    assert not np.array_equal(generate_samples(create_generator(6000000,snr_db=0,seed=78),8192),generate_samples(create_generator(6000000,snr_db=0,seed=77),8192))
    switched=create_generator(6000000,snr_db=0);generate_samples(switched,10007);configure_generator(switched,sample_rate_hz=20000000)
    np.testing.assert_array_equal(generate_samples(switched,10007),generate_samples(create_generator(20000000,snr_db=0),10007))
    result=dict(passed=True,cpp_ignored_impairments_exact=True,symbol_rounding_boundaries=rounding,cpp_source_gain_cases=cases,golden_complex_samples=n*len(cases),amp_14db_branch_verified=True,gain_disabled_ignored=True,nonfinite_quantizer_rejected=True,seed_repeatability_verified=True,rate_reconfiguration_verified=True,scope='native source gain/ADC layer, not receiver calibration')
    (d/'generator_gain.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))

if __name__=='__main__':check_generator_gain()
