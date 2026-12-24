# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import math
import numpy as np
from .generate_symbols import generate_symbols
from .quantize_samples import quantize_samples

def generate_samples(generator,sample_count,quantized=True):
    """Generate continuous raw ModeSynth or gain/ADC-quantized source IQ."""
    if isinstance(sample_count,(bool,np.bool_)) or not isinstance(sample_count,(int,np.integer)) or sample_count<0:raise ValueError('sample_count must be a nonnegative integer')
    if not isinstance(quantized,(bool,np.bool_)):raise ValueError('quantized must be boolean')
    n=int(sample_count)
    with generator['lock']:
        if generator['invalid']:raise FloatingPointError('generator invalid after numerical failure; reconfigure it')
        if not n:return np.empty(0,np.complex64)
        try:
            output=np.zeros(n,np.complex64)
            with np.errstate(over='raise',invalid='raise'):
                if not generator['config']['noise_only']:
                    offset=0;period=generator['frame_period'];active_limit=period*(302.0*1056.0/320000.0)
                    while offset<n:
                        position=generator['frame_position']
                        take=min(n-offset,int(math.ceil(period-position)))
                        active=min(take,max(0,int(math.ceil(active_limit-position))))
                        filled=0
                        while filled<active:
                            if generator['symbol_offset']>=generator['symbols'].size:
                                generator['symbols']=generate_symbols(generator);generator['symbol_offset']=0
                            start=generator['symbol_offset'];length=min(active-filled,generator['symbols'].size-start)
                            output[offset+filled:offset+filled+length]=generator['symbols'][start:start+length]*generator['amplitude']
                            generator['symbol_offset']+=length;filled+=length
                        position+=take
                        if position>=period:position-=period
                        generator['frame_position']=position;offset+=take
                output*=generator['noise_amplitude']
                noise=generator['noise_rng'].standard_normal((n,2)).astype(np.float32)*generator['noise_scale']
                output.real+=noise[:,0];output.imag+=noise[:,1]
                if not np.isfinite(output).all():raise FloatingPointError('non-finite source output')
                if quantized:output=quantize_samples(output,generator['gain'])
            generator['samples_generated']+=n
            return output
        except (FloatingPointError,MemoryError):
            generator['invalid']=True
            raise
