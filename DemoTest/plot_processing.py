import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.io import loadmat
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.read_iq import read_iq
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples

def plot_processing():
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest'
    x,info=read_iq(d/'ut_matlab_stream.sigmf-meta')
    state=create_detector(info['sample_rate_hz'],info['center_frequency_hz'])
    for start in range(0,x.size,65536):
        block=x[start:start+65536];process_samples(state,block,block.size,info['sample_rate_hz'],info['center_frequency_hz'])
    mat=loadmat(d/'ut_matlab_stream_matlab_reference.mat');env=mat['first_envelope'].ravel();reports=mat['reports']
    fig,axes=plt.subplots(2,2,figsize=(13,8));n=8192
    blocks=x[:n*20].reshape(20,n);z=np.fft.fftshift(np.fft.fft(blocks*np.hanning(n),axis=1),axes=1)
    ps=np.mean(abs(z)**2,axis=0);ps/=ps.max();f=np.fft.fftshift(np.fft.fftfreq(n,1/info['sample_rate_hz']))
    axes[0,0].plot(f/1e6,10*np.log10(np.maximum(ps,1e-20)));axes[0,0].set(title='1. Input complex64 IQ spectrum',xlabel='Baseband frequency (MHz)',ylabel='Relative power (dB)')
    axes[0,1].plot(np.arange(1000)/state['envelope_rate_hz']*1000,env[:1000]);axes[0,1].set(title='2. Processed power envelope: average every 30 samples',xlabel='Time (ms)',ylabel='Mean I^2 + Q^2')
    freq=np.arange(65536)*state['envelope_rate_hz']/65536;spec=state['spectrum'];sel=(freq>=100)&(freq<=6500)
    axes[1,0].plot(freq[sel],10*np.log10(np.maximum(spec[sel]/spec.max(),1e-20)))
    for h in range(1,9):axes[1,0].axvline(750*h,color='orange',alpha=.4,ls='--')
    axes[1,0].set(title='3. Accumulated envelope spectrum (Python)',xlabel='Envelope frequency (Hz)',ylabel='Relative power (dB)')
    axes[1,1].plot(reports[:,0],reports[:,2],'o-',label='Independent MATLAB reference')
    axes[1,1].axhline(5,color='red',ls='--',label='Effective decision threshold')
    axes[1,1].axvspan(.5,3.5,color='grey',alpha=.1,label='Insufficient window count')
    axes[1,1].set(title='4. Feature/background statistic',xlabel='Completed envelope windows',ylabel='Feature ratio (dB)');axes[1,1].legend(fontsize=8)
    for ax in axes.ravel():ax.grid(alpha=.2)
    fig.suptitle('Actual processing stages: synthetic UT MATLAB frames, Fs=6 Msps, N=12,000,000')
    fig.tight_layout();out=root/'Doc/演示截图';out.mkdir(exist_ok=True);fig.savefig(out/'输入到输出_实际中间量.png',dpi=150)
    (d/'processing_demo.json').write_text(json.dumps(dict(input=info,final_complete_windows=state['window_count'],final_feature_db=state['feature_db'],detected=state['detected'],note='Intermediate envelope from independent MATLAB; spectrum from Python; same input, compared in existing numeric tests. GUI shows last published snapshot rather than final internal window.'),indent=2))
    print(state['feature_db'],state['detected'])

if __name__=='__main__':plot_processing()
