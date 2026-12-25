# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np
from .validate_iq import validate_iq
from .validate_scalar import validate_scalar

def quantize_samples(iq,gain=1.0):
    """Native 8-bit source conversion: half away from zero, saturation, output complex64."""
    value=validate_scalar(gain,'gain')
    if abs(value)>np.finfo(np.float32).max:raise ValueError('gain outside float32 range')
    x=validate_iq(iq,iq.size if isinstance(iq,np.ndarray) else 0)
    if not np.isfinite(iq).all():raise ValueError('quantizer requires finite IQ input')
    with np.errstate(over='ignore',invalid='raise'):
        scaled=x.view(np.float32)*np.float32(value)
        scaled=scaled*np.float32(128)
    scaled=np.clip(scaled,np.float32(-128),np.float32(127))
    whole=np.trunc(scaled)
    delta=scaled-whole
    result=(whole+(delta>=np.float32(.5)).astype(np.float32)-(delta<=np.float32(-.5)).astype(np.float32))*np.float32(1/128)
    return np.ascontiguousarray(result).view(np.complex64)
