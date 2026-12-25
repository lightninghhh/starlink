# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import math
import numpy as np

def validate_scalar(value, name, positive=False):
    """Validate public control values without accepting booleans or arrays."""
    try:
        valid=not isinstance(value,(bool,np.bool_)) and isinstance(value,(int,float,np.integer,np.floating)) and math.isfinite(value)
        result=float(value) if valid else float('nan')
    except (OverflowError,TypeError,ValueError):
        valid=False;result=float('nan')
    if not valid or not math.isfinite(result) or (positive and result<=0):
        raise ValueError(name+' must be a finite '+('positive ' if positive else '')+'real scalar')
    return result
