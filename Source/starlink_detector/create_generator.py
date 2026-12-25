# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import math
from threading import RLock
import numpy as np
from .validate_scalar import validate_scalar

def create_generator(sample_rate_hz,snr_db=30.0,noise_only=False,seed=77,gain_model=False,lna_db=32.0,vga_db=30.0,amp_on=False,cfo_hz=0.0,sro_ppm=0.0,echo_db=0.0,echo_delay=300):
    """Create the Starlink native-source model; NumPy random streams are not C++ bit replicas."""
    rate=validate_scalar(sample_rate_hz,'sample_rate_hz',positive=True)
    snr=validate_scalar(snr_db,'snr_db')
    values={name:validate_scalar(value,name) for name,value in [('lna_db',lna_db),('vga_db',vga_db),('cfo_hz',cfo_hz),('sro_ppm',sro_ppm),('echo_db',echo_db)]}
    if any(values[name] != 0 for name in ('cfo_hz','sro_ppm','echo_db')) or echo_delay != 300:
        raise ValueError('CFO, SRO and echo settings are unsupported by the native source')
    for name,value in [('noise_only',noise_only),('gain_model',gain_model),('amp_on',amp_on)]:
        if not isinstance(value,(bool,np.bool_)):raise ValueError(name+' must be boolean')
    if isinstance(seed,(bool,np.bool_)) or not isinstance(seed,(int,np.integer)) or not 0<=seed<=2**32-1:raise ValueError('seed must be uint32')
    if isinstance(echo_delay,(bool,np.bool_)) or not isinstance(echo_delay,(int,np.integer)) or echo_delay<0:raise ValueError('echo_delay must be a nonnegative integer')
    symbol_position=1056.0/240e6*rate
    symbol_samples=int(math.floor(symbol_position))
    symbol_samples+=int(symbol_position-symbol_samples>=0.5)
    if not noise_only and (symbol_samples<1 or symbol_samples>1048576):raise ValueError('signal source needs 1..1048576 samples per symbol; detector input range is separate')
    gain_db=values['lna_db']+values['vga_db']+(14.0 if amp_on else 0.0)
    try:
        amplitude=math.sqrt(10.0**(snr/10.0));gain=10.0**((gain_db-62.0)/20.0) if gain_model else 1.0
    except OverflowError as error:raise ValueError('source amplitude/gain outside numeric range') from error
    if not all(math.isfinite(v) for v in [amplitude,gain,gain_db]) or max(amplitude,gain)>np.finfo(np.float32).max:raise ValueError('source amplitude/gain outside float32 range')
    config=dict(sample_rate_hz=rate,snr_db=snr,noise_only=bool(noise_only),seed=int(seed),gain_model=bool(gain_model),amp_on=bool(amp_on),echo_delay=int(echo_delay),**values)
    return dict(lock=RLock(),config=config,symbol_samples=symbol_samples,batch_symbols=max(1,min(4096,65536//max(1,symbol_samples))),signal_rng=np.random.RandomState(int(seed)),noise_rng=np.random.RandomState(int(seed)^0x9e3779b9),symbols=np.empty(0,np.complex64),symbol_offset=0,frame_position=0.0,frame_period=rate/750.0,amplitude=np.float32(amplitude),gain=np.float32(gain),noise_amplitude=np.float32(.05),noise_scale=np.float32(.05)/np.sqrt(np.float32(2)),samples_generated=0,invalid=False)
