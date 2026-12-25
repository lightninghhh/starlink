# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft

def plot_results(iq, sample_rate_hz, center_frequency_hz, detector, output_directory):
    """Export a bounded input preview's common STFT and the final detection spectrum."""
    out=Path(output_directory);x=np.asarray(iq,dtype=np.complex64)
    if x.size<2:return dict(plotted=False,reason='fewer than two preview samples',preview_samples=int(x.size))
    # Sanitization matches the receiver; preview is not an RF calibrated PSD.
    x=x.copy();x[~np.isfinite(x)]=0
    n=min(1024,x.size)
    f,t,z=stft(x,fs=sample_rate_hz,window='hann',nperseg=n,noverlap=n//2,return_onesided=False,boundary=None,padded=False)
    f=np.fft.fftshift(f);power=np.fft.fftshift(np.abs(z.astype(np.complex128))**2,axes=0)
    db=10*np.log10(np.maximum(power,1e-30));mean=power.mean(axis=1)
    ef=np.fft.fftfreq(65536,d=1/detector['envelope_rate_hz'])[:32768]
    es=detector['spectrum'][:32768]
    np.savez_compressed(out/'plot_data.npz',frequency_hz=f,time_seconds=t,stft_power=power,stft_db=db,mean_power=mean,center_frequency_hz=center_frequency_hz,preview_samples=x.size,period_frequency_hz=ef,period_power_scaled=es,spectrum_scale=detector.get('spectrum_scale',1.0))
    fig=plt.figure(figsize=(16,5))
    ax=fig.add_subplot(131);ax.plot(f/1e6,10*np.log10(np.maximum(mean,1e-30)));ax.set_xlabel('Baseband MHz');ax.set_ylabel('Relative power dB')
    ax=fig.add_subplot(132);ax.pcolormesh(f/1e6,t,db.T,shading='auto');ax.set_xlabel('Baseband MHz');ax.set_ylabel('Seconds from input start')
    ax=fig.add_subplot(133,projection='3d');ff,tt=np.meshgrid(f[::8]/1e6,t);ax.plot_surface(ff,tt,db[::8].T,cmap='viridis');ax.set_xlabel('Baseband MHz');ax.set_ylabel('Seconds');ax.set_zlabel('Relative dB')
    fig.suptitle(f'INPUT PREVIEW: Fs={sample_rate_hz:g} Hz; RF center label={center_frequency_hz:g} Hz; N={x.size}')
    fig.tight_layout();fig.savefig(out/'input_three_plots.png',dpi=130);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,4));ax.plot(ef,10*np.log10(np.maximum(es.astype(np.float64),1e-30)));ax.set_xlim(0,min(6500,detector['envelope_rate_hz']/2));ax.set_xlabel('Envelope periodicity frequency Hz');ax.set_ylabel('Accumulated scaled power dB');ax.set_title(f'OUTPUT: {detector["window_count"]} complete windows; not RF spectrum')
    fig.tight_layout();fig.savefig(out/'output_period_spectrum.png',dpi=130);plt.close(fig)
    return dict(plotted=True,preview_samples=int(x.size),stft_shape=list(power.shape),frequency_reference='baseband; RF coordinate = frequency_hz + center_frequency_hz',power_units='relative STFT power, not calibrated dBm/Hz',output_spectrum='accumulated envelope periodicity power, scaled',spectrum_scale=detector.get('spectrum_scale',1.0))
