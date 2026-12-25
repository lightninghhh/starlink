# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
def query_readiness(mode):
    """Numerical failure is an explicit safety extension to upstream ready()."""
    with mode['lock']:
        detector=mode['detector']
        return detector is not None and detector['sample_rate_hz']>0 and not detector.get('invalid',False)
