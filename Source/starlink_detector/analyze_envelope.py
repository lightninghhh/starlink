# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np
from scipy.fft import fft

def analyze_envelope(state, envelope):
    """Port of upstream envBlock(), periodic Hann and upper median included."""
    n=65536
    mean=np.sum(envelope,dtype=np.float64)/n
    window=0.5-0.5*np.cos(2*np.pi*np.arange(n,dtype=np.float64)/n)
    w=((envelope.astype(np.float64)-mean)*window).astype(np.complex64)
    z=fft(w)
    with np.errstate(over='raise',invalid='raise'):
        power=z.real*z.real+z.imag*z.imag
    if not np.isfinite(power).all():raise FloatingPointError('non-finite FFT power; scale IQ input')
    scale=state.get('spectrum_scale',1.0)
    new_power=power.astype(np.float64)/scale
    limit=np.finfo(np.float32).max/4
    while np.max(state['spectrum'].astype(np.float64)+new_power)>limit:
        if not np.isfinite(scale*2):raise FloatingPointError('accumulation scale exhausted; reset state')
        state['spectrum']*=np.float32(0.5);new_power*=0.5;scale*=2
    state['spectrum_scale']=scale
    state['spectrum'] += new_power.astype(np.float32)
    state['window_count'] += 1
    bin_hz=state['envelope_rate_hz']/n
    best_ratio=0.0;best_rate=0.0
    for ppm in range(-60,61,4):
        rate=750*(1+ppm*1e-6)
        total=0.0;ref=0.0
        for h in range(1,9):
            if rate*h >= state['envelope_rate_hz']/2:continue
            bi=int(np.floor(rate*h/bin_hz+0.5))
            if bi+40>=n//2 or bi<45:
                continue
            total+=float(np.max(state['spectrum'][bi-1:bi+2]))
            offsets=np.arange(10,41)
            neighbors=np.concatenate((state['spectrum'][bi+offsets],state['spectrum'][bi-offsets]))
            ref+=float(np.partition(neighbors,neighbors.size//2)[neighbors.size//2])
        if ref>0 and total/ref>best_ratio:
            best_ratio=total/ref;best_rate=rate
    state['feature_db']=float(np.float32(10*np.log10(max(best_ratio,1e-6))))
    state['measured_hz']=best_rate
    if state['window_count']>=4:
        detected=state['feature_db']>state['threshold_db']-3
        if detected and not state['detected']:state['detection_events']=state.get('detection_events',0)+1
        state['detected']=detected
