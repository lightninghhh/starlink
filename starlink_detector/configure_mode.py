# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from .create_detector import create_detector
from .validate_scalar import validate_scalar

def configure_mode(mode,sample_rate_hz):
    """Rebuild processing state while keeping sequence, settings and requests."""
    rate=validate_scalar(sample_rate_hz,'sample_rate_hz',positive=True)
    with mode['lock']:
        detector=create_detector(rate,mode['center_frequency_hz'],mode['threshold_requested'])
        detector['detection_events']=0
        mode['detector']=detector
        mode['published']=None
