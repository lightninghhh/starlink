# SPDX-License-Identifier: MIT
# UT-derived structural model; not a full MATLAB-equivalent port or real recording.
import json,hashlib,time
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly,lfilter
from generate_frame import generate_frame

def generate_capture():
    out=Path(__file__).resolve().parent
    rng=np.random.default_rng(20261224)
    fs=6000000;fc=12075117187.5;frames=1500
    state=[0,0,1,1,0,1,0];bits=[]
    for _ in range(127):
        v=state[2]^state[6];state=[v]+state[:-1];bits.append(v)
    seq=2*np.r_[0,bits[::-1]]-1
    seg=np.exp(-1j*np.pi/4-1j*np.pi/2*np.cumsum(seq))
    p=np.r_[-seg,np.tile(seg,7)];pss=np.r_[-p[-32:],p]
    s=np.fft.ifft(loadmat(out/'sssVec.mat')['sssVecFull'].ravel())*32
    sss=np.r_[s[-32:],s]
    previous=np.zeros(320000,np.complex128)
    current=generate_frame(rng,pss,sss)
    zi=np.zeros(2,np.complex128);count=0;sum_p=0;sum_n=0
    taps=np.array([1,0,0.25*np.exp(0.7j)])
    start=time.perf_counter()
    # Neighbor overlap exceeds resample_poly's FIR support: no per-frame zero reset.
    with (out/'ut_structural_channel.sigmf-data').open('wb') as f:
        for k in range(frames):
            following=generate_frame(rng,pss,sss) if k+1<frames else np.zeros(320000,np.complex128)
            x=resample_poly(np.r_[previous,current,following],1,40)[8000:16000]
            index=count+np.arange(x.size);t=index/fs
            x=x*(1+0.1*np.cos(2*np.pi*0.2*t))*np.exp(2j*np.pi*(15000*t+0.5*100*t*t))
            x,zi=lfilter(taps,[1],x,zi=zi)
            variance=0.0002
            noise=(rng.normal(size=x.size)+1j*rng.normal(size=x.size))*np.sqrt(variance/2)
            sum_p+=float(np.vdot(x,x).real);sum_n+=float(np.vdot(noise,noise).real)
            (x+noise).astype('<c8').tofile(f)
            count+=x.size;previous,current=current,following
    meta={'global':{'core:datatype':'cf32_le','core:sample_rate':fs,'core:version':'1.0.0','core:description':'UT-derived mixed-modulation structural simulation with continuous neighbor-overlap resampling and scenario channel; NOT real capture'},'captures':[{'core:sample_start':0,'core:frequency':fc}],'annotations':[]}
    (out/'ut_structural_channel.sigmf-meta').write_text(json.dumps(meta,indent=2))
    report={'samples':count,'seconds':count/fs,'sample_rate_hz':fs,'center_frequency_hz':fc,'frames':frames,'seed':20261224,'shape':[count],'dtype':'<c8','iq_order':'I0,Q0,I1,Q1,...','channel_scenario':{'cfo_hz':15000,'frequency_slope_hz_per_s':100,'amplitude_ripple':0.1,'ripple_hz':0.2,'echo_delay_samples':2,'echo_gain':0.25,'echo_phase_rad':0.7,'complex_noise_variance':0.0002},'model_snr_db':10*np.log10(sum_p/sum_n),'wall_seconds':time.perf_counter()-start,'caveats':['not calibrated to a particular real capture','no Doppler time-scaling','uniform random QAM distribution, not MATLAB symbol-by-symbol mapping','no independent MATLAB equivalence due local startup failure']}
    (out/'generation.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    generate_capture()
