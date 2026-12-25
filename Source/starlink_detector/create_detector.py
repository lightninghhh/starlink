# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import math
import numpy as np

def create_detector(sample_rate_hz, center_frequency_hz, threshold_db=8.0):
    """Allocate stream state. RF frequency labels the capture, not identity proof."""
    values = (sample_rate_hz, center_frequency_hz, threshold_db)
    try:
        invalid = any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int,float,np.integer,np.floating)) or not math.isfinite(v) for v in values)
    except (OverflowError, TypeError):
        invalid = True
    if invalid:
        raise ValueError('parameters must be finite real numbers')
    if sample_rate_hz <= 0:
        raise ValueError('sample_rate_hz must be positive')
    threshold_db = threshold_db if threshold_db > 0 else 8.0
    decim=max(1,int(sample_rate_hz/200000))
    return dict(sample_rate_hz=float(sample_rate_hz),center_frequency_hz=float(center_frequency_hz),threshold_db=float(threshold_db),decimation=decim,envelope_rate_hz=sample_rate_hz/decim,pending_power=np.empty(0,np.float32),pending_envelope=np.empty(0,np.float32),spectrum=np.zeros(65536,np.float32),window_count=0,sample_count=0,next_publish=0,detected=False,feature_db=0.0,measured_hz=0.0)
