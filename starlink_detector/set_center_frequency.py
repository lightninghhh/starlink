# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from .validate_scalar import validate_scalar

def set_center_frequency(mode,center_frequency_hz):
    """Change the RF label; existing published snapshots remain immutable."""
    value=validate_scalar(center_frequency_hz,'center_frequency_hz')
    with mode['lock']:
        mode['center_frequency_hz']=value
        if mode['detector'] is not None:mode['detector']['center_frequency_hz']=value
