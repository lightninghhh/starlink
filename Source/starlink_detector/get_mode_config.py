# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
def get_mode_config():
    """Return an independent copy of the frozen Starlink system/tuning profile."""
    return dict(family=554,system=dict(stdMode=556,id='starlink',name='Starlink Periodic Feature Detector',defMhz=11325.0,minMhz=10700.0,maxMhz=12700.0,sampleRate=20000000.0,method='FrameGap',binHz=0.0,thresholdDb=8.0,frameHz=750.0,channelHz=0.0,numChannels=0,tleMatch=False,note="Starlink's Ku downlink has no public specification. The 750 Hz frame rate is from published reverse engineering (Humphreys et al.). Detects the frame gap only; needs an LNB and a dish."),tuning=dict(stdMode=556,id='starlink',name='Starlink Periodic Feature Detector',defMhz=11325.0,minMhz=10700.0,maxMhz=12700.0,sampleRate=20000000.0,basebandHz=0.0,bandwidthMhz=18.0,minSampleRate=250000.0,tuneOffsetHz=0.0,carrierAtCentre=False,notCircular=False))
