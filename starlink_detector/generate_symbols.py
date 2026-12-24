# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np
from .modulate_symbols import modulate_symbols

def generate_symbols(generator):
    """Internal fixed-size cache refill; no frame reset at a guard interval."""
    with generator['lock']:
        count=generator['batch_symbols']
        values=generator['signal_rng'].random_sample((count,32,2))
        coefficients=(np.where(values[:,:,0]<.5,1.,-1.)+1j*np.where(values[:,:,1]<.5,1.,-1.)).astype(np.complex64)
        return modulate_symbols(coefficients,generator['symbol_samples']).reshape(-1)
