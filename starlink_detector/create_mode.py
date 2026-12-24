# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from threading import RLock
from .get_mode_config import get_mode_config
from .validate_scalar import validate_scalar
from .configure_mode import configure_mode

def create_mode(sample_rate_hz=None,center_frequency_hz=0.0,threshold_db=0.0):
    """Create one selected Starlink instance; None rate leaves it unconfigured."""
    center=validate_scalar(center_frequency_hz,'center_frequency_hz')
    threshold=validate_scalar(threshold_db,'threshold_db')
    mode=dict(lock=RLock(),profile=get_mode_config(),detector=None,center_frequency_hz=center,threshold_requested=threshold,seq=0,published=None,reset_pending=False,clear_pending=False)
    if sample_rate_hz is not None:configure_mode(mode,sample_rate_hz)
    return mode
