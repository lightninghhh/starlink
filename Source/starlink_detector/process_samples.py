# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np
from .validate_iq import validate_iq
from .analyze_envelope import analyze_envelope

def process_samples(state, iq, sample_count, sample_rate_hz, center_frequency_hz):
    """Process one block. Parameters must agree with persistent stream state."""
    if state.get('invalid',False):raise FloatingPointError('state invalid after numerical failure; create a new detector')
    if any(isinstance(v,(bool,np.bool_)) or not isinstance(v,(int,float,np.integer,np.floating)) for v in [sample_rate_hz,center_frequency_hz]):
        raise ValueError('stream parameters must be real numeric scalars, not booleans')
    if sample_rate_hz != state['sample_rate_hz'] or center_frequency_hz != state['center_frequency_hz']:
        raise ValueError('stream parameters changed; create a new detector')
    x=validate_iq(iq,sample_count)
    if not x.size:
        return None
    try:
        with np.errstate(over='raise',invalid='raise'):
            power=x.real*x.real+x.imag*x.imag
        state['sample_count']+=x.size
        power=np.concatenate((state['pending_power'],power))
        d=state['decimation'];count=power.size//d
        if count:
            # Sequential float32 addition within each group matches upstream accumulation.
            with np.errstate(over='raise',invalid='raise'):
                sums=np.add.accumulate(power[:count*d].reshape(-1,d),axis=1,dtype=np.float32)[:,-1]
            env=sums/np.float32(d)
            buf=np.concatenate((state['pending_envelope'],env))
            end=(buf.size//65536)*65536
            for start in range(0,end,65536):
                analyze_envelope(state,buf[start:start+65536])
            state['pending_envelope']=buf[end:].copy()
        state['pending_power']=power[count*d:].copy()
        if state['sample_count']<state['next_publish']:
            return None
        signal_seconds=state['sample_count']/state['sample_rate_hz']
        if not np.isfinite(signal_seconds):raise FloatingPointError('signal time outside float64 range')
        state['next_publish']=state['sample_count']+int(0.25*state['sample_rate_hz'])
        return dict(sample_count=state['sample_count'],sample_rate_hz=state['sample_rate_hz'],center_frequency_hz=state['center_frequency_hz'],signal_seconds=signal_seconds,window_count=state['window_count'],detected=state['detected'],feature_db=state['feature_db'],measured_hz=state['measured_hz'])
    except FloatingPointError:
        state['invalid']=True
        raise
