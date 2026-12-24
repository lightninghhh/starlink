# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from copy import deepcopy
import numpy as np

def read_telemetry(mode,last_seq=0):
    """Return new copied telemetry iff seq is nonzero and differs from last_seq."""
    if isinstance(last_seq,(bool,np.bool_)) or not isinstance(last_seq,(int,np.integer)) or last_seq<0 or last_seq>2**64-1:
        raise ValueError('last_seq must be an unsigned 64-bit integer')
    with mode['lock']:
        result=mode['published']
        if result is None or result['seq']==last_seq:return None
        return deepcopy(result)
