import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.read_iq import read_iq

def plot_capture(stem='ut_structural_channel'):
    root=Path(__file__).resolve().parents[1]
    x,info=read_iq(root/('DemoTest/'+stem+'.sigmf-meta'))
    n=8192;fs=info['sample_rate_hz'];fc=info['center_frequency_hz']
    f,t,z=stft(x[:300000],fs=fs,window='hann',nperseg=n,noverlap=n//2,return_onesided=False,boundary=None,padded=False)
    f=np.fft.fftshift(f);power=np.fft.fftshift(np.abs(z)**2,axes=0)
    db=10*np.log10(np.maximum(power,1e-20))
    fig=plt.figure(figsize=(14,4))
    ax=fig.add_subplot(131);ax.plot(f/1e6,10*np.log10(np.maximum(power.mean(axis=1),1e-20)));ax.set_xlabel('Baseband frequency (MHz)');ax.set_ylabel('Relative spectral power (dB)')
    ax=fig.add_subplot(132);ax.pcolormesh(f[::8]/1e6,t*1000,db[::8].T,shading='auto');ax.set_xlabel('Baseband frequency (MHz)');ax.set_ylabel('Time (ms)')
    ax=fig.add_subplot(133,projection='3d');ff,tt=np.meshgrid(f[::64]/1e6,t[::2]*1000);ax.plot_surface(ff,tt,db[::64,::2].T,cmap='viridis',linewidth=0);ax.set_xlabel('MHz');ax.set_ylabel('ms');ax.set_zlabel('Relative dB')
    fig.suptitle('Synthetic channel IQ: Fs=6 Msps, RF center label=12.0751171875 GHz')
    fig.tight_layout();fig.savefig(root/('Doc/'+stem+'_输入三图.png'),dpi=140)

if __name__=='__main__':plot_capture(sys.argv[1] if len(sys.argv)>1 else 'ut_structural_channel')
