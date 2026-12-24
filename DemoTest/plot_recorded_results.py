import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from load_recorded_envelope import load_recorded_envelope

def plot_recorded_results():
    root=Path(__file__).resolve().parents[1];d=root/'DemoTest';records=json.loads((d/'recorded_envelopes.json').read_text())['records']
    fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    for i,r in enumerate(records):
        data=load_recorded_envelope(d/'RealData'/r['file']);f=data['freqs'];p=data['psd'];mask=(f>=650)&(f<=850)
        axes[0].plot(f[mask],10*np.log10(np.maximum(p[mask],1e-30)/np.max(p[mask])),label=f"R{i+1}: source peak {r['source_peak_hz']:.0f} Hz")
    axes[0].axvline(750,c='k',ls='--',label='OnAir search: 750 Hz +/- 0.045 Hz');axes[0].set(xlabel='Envelope frequency (Hz)',ylabel='PSD relative to local max (dB)',title='Source Welch spectra: real recorded envelopes');axes[0].legend(fontsize=7)
    axes[1].bar(np.arange(5),[r['final_feature_db'] for r in records]);axes[1].axhline(5,c='r',ls='--',label='Default decision threshold: 5 dB');axes[1].set(xticks=np.arange(5),xticklabels=['R1','R2','R3','R4','R5'],ylabel='OnAir-compatible feature (dB)',ylim=(0,6),title='All five: NOT detected by this algorithm');axes[1].legend(fontsize=8)
    fig.suptitle('5 x 30 s real envelopes at 10 kHz; envelope stage only; no independent identity truth');fig.tight_layout();out=root/'Doc/演示截图/公开实采包络验证.png';fig.savefig(out,dpi=150);plt.close(fig);print(out)

if __name__=='__main__':plot_recorded_results()
