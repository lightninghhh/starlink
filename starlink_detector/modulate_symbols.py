# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np

def modulate_symbols(coefficients,symbol_samples):
    """32 QPSK carriers k=-16..15, positive-phase sum /8; FFT evaluates the same sum."""
    if not isinstance(coefficients,np.ndarray) or coefficients.dtype!=np.complex64 or coefficients.ndim!=2 or coefficients.shape[1]!=32:raise TypeError('coefficients must be (B,32) complex64')
    if not np.all(np.abs(coefficients.real)==1) or not np.all(np.abs(coefficients.imag)==1):raise ValueError('QPSK components must be +/-1')
    if isinstance(symbol_samples,(bool,np.bool_)) or not isinstance(symbol_samples,(int,np.integer)) or not 1<=symbol_samples<=1048576:raise ValueError('invalid symbol_samples')
    count=coefficients.shape[0];n=int(symbol_samples)
    spectrum=np.zeros((count,n),np.complex128)
    bins=np.arange(-16,16)%n
    np.add.at(spectrum,(np.arange(count)[:,None],bins[None,:]),coefficients.astype(np.complex128))
    return (np.fft.ifft(spectrum,axis=1)*(n/8.0)).astype(np.complex64)
