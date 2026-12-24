# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
def format_summary(telemetry):
    """Starlink-reachable sdSummary text; feature dB is not calibrated RF SNR."""
    if telemetry is None or telemetry['state']==0:return 'waiting for samples'
    frames=telemetry.get('frames',[])
    if frames:
        for frame in frames:
            if frame['detected']:return frame['name']+' detected: '+format(frame['levelDb'],'.1f')+' dB'
        return 'no signature yet ('+format(telemetry['timeSec'],'.0f')+' s)'
    raise ValueError('Starlink running telemetry must contain its frame record')
