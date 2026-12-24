# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from .validate_scalar import validate_scalar

def set_threshold(mode,threshold_db):
    """Apply to the next completed envelope window, without resetting history."""
    value=validate_scalar(threshold_db,'threshold_db')
    with mode['lock']:
        mode['threshold_requested']=value
        if mode['detector'] is not None:mode['detector']['threshold_db']=value if value>0 else mode['profile']['system']['thresholdDb']
