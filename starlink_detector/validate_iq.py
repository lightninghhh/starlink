# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import numpy as np

def validate_iq(iq, sample_count):
    """Accept shape (N,) complex64, either byte order; normalize native C order."""
    if not isinstance(iq, np.ndarray):
        raise TypeError('iq must be a numpy.ndarray')
    if iq.ndim != 1 or iq.dtype.kind != 'c' or iq.dtype.itemsize != 8:
        raise TypeError('iq must have shape (N,) and complex64 dtype; real/IQ-matrix/complex128 rejected')
    if isinstance(sample_count, (bool, np.bool_)) or not isinstance(sample_count, (int, np.integer)) or sample_count != iq.size:
        raise ValueError('sample_count must equal iq.size')
    clean = np.array(iq, dtype=np.complex64, order='C', copy=True)
    clean[~np.isfinite(clean)] = 0  # Same policy as upstream feed().
    return clean
