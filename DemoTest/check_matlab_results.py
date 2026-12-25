import sys,json
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.fft import fft
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.analyze_envelope import analyze_envelope
from generate_frame import generate_frame

def check_matlab_results(stem='ut_structural_channel'):
    d=Path(__file__).resolve().parent
    m=loadmat(d/'ut_matlab_frame.mat');x=m['x'].ravel();p=m['p'].ravel();q=m['q'].ravel()
    py=generate_frame(np.random.default_rng(20261224),p,q)
    checks=[]
    for label,v in [('MATLAB',x),('Python',py)]:
        assert v.size==320000 and np.isfinite(v).all()
        assert np.all(v[-1088:]==0)
        np.testing.assert_array_equal(v[:1056],p);np.testing.assert_array_equal(v[1056:2112],q)
        symbols=v[2112:-1088].reshape(300,1056)
        cp_error=float(np.max(np.abs(symbols[:,:32]-symbols[:,-32:])))
        z=np.fft.fft(symbols[:,32:],axis=1)/32
        gutter=float(np.max(np.abs(z[:,[0,1,1022,1023]])))
        psk_error=float(np.max(np.abs(z[:4][np.abs(z[:4])>0.1]**4-1)))
        qam=z[4:8];active=np.ones(1024,bool);active[[0,1,1022,1023]]=False
        qam16_error=float(np.max(np.abs(np.abs(qam[:,active].real*np.sqrt(10))-np.round(np.abs(qam[:,active].real*np.sqrt(10))))))
        levels=np.array([-3.,-1.,1.,3.])
        grid=np.r_[qam[:,active].real.ravel(),qam[:,active].imag.ravel()]*np.sqrt(10)
        qam16_error=float(np.max(np.min(np.abs(grid[:,None]-levels),axis=1)))
        q4=z[8:,active]*np.sqrt(2)
        qam4_error=float(max(np.max(np.abs(np.abs(q4.real)-1)),np.max(np.abs(np.abs(q4.imag)-1))))
        assert qam4_error<1e-12
        assert cp_error<1e-12 and gutter<1e-12 and psk_error<1e-12 and qam16_error<1e-12
        checks.append(dict(implementation=label,samples=int(v.size),cp_max_error=cp_error,gutter_max= gutter,psk4_error=psk_error,qam16_grid_error=qam16_error,qam4_grid_error=qam4_error))
    ref=loadmat(d/(stem+'_matlab_reference.mat'));iq=np.memmap(d/(stem+'.sigmf-data'),dtype='<c8',mode='r')
    power=iq.real*iq.real+iq.imag*iq.imag
    groups=power[:power.size//30*30].reshape(-1,30)
    env=np.add.accumulate(groups,axis=1,dtype=np.float32)[:,-1]/np.float32(30)
    first=env[:65536];n=65536
    win=((first.astype(np.float64)-np.mean(first,dtype=np.float64))*(0.5-0.5*np.cos(2*np.pi*np.arange(n)/n))).astype(np.float32)
    z=fft(win.astype(np.complex64));fp=z.real*z.real+z.imag*z.imag
    errors={}
    for name,value in [('first_envelope',first),('first_window',win),('first_power',fp)]:
        truth=ref[name].ravel();err=float(np.linalg.norm(value.astype(np.float64)-truth)/max(np.linalg.norm(truth),1e-20));assert err<1e-5,(name,err);errors[name]=err
    state=create_detector(6000000,12075117187.5);rows=[]
    for k in range(env.size//n):
        analyze_envelope(state,env[k*n:(k+1)*n]);rows.append([state['feature_db'],state['detected']])
    measured=np.array(rows);truth=ref['reports']
    assert np.array_equal(measured[:,1],truth[:,3])
    db_error=float(np.max(np.abs(measured[:,0]-truth[:,2])));assert db_error<0.05
    spectral_error=float(np.linalg.norm(state['spectrum'].astype(np.float64)-ref['spectrum'].ravel())/np.linalg.norm(ref['spectrum']));assert spectral_error<1e-5
    result=dict(frame_checks=checks,relative_l2_errors=errors,spectrum_relative_l2_error=spectral_error,max_feature_error_db=db_error,window_count=len(rows),all_decisions_equal=True)
    (d/(stem+'_matlab_comparison.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':check_matlab_results(sys.argv[1] if len(sys.argv)>1 else 'ut_structural_channel')
