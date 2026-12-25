# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from copy import deepcopy
from .validate_iq import validate_iq
from .configure_mode import configure_mode
from .process_samples import process_samples

def feed_mode(mode,iq,sample_count):
    """Feed complex64 to the configured stream; return a copied new snapshot."""
    clean=validate_iq(iq,sample_count)
    with mode['lock']:
        reset=False
        if mode['reset_pending']:
            mode['reset_pending']=False;reset=True
        elif mode['clear_pending']:
            mode['clear_pending']=False;reset=True
        if reset:
            if mode['detector'] is not None:configure_mode(mode,mode['detector']['sample_rate_hz'])
            else:mode['published']=None
        detector=mode['detector']
        if detector is None:return None
        if detector.get('invalid',False):raise FloatingPointError('mode processing state invalid; reconfigure or request reset')
        if not clean.size:return None
        result=process_samples(detector,clean,clean.size,detector['sample_rate_hz'],mode['center_frequency_hz'])
        if result is None:return None
        mode['seq']+=1
        frame=dict(rateHz=750.0,measuredHz=detector['measured_hz'],levelDb=detector['feature_db'],detected=detector['detected'],name=mode['profile']['system']['name'])
        mode['published']=dict(seq=mode['seq'],state=2 if frame['detected'] else 1,cfoHz=0.0,snrDb=frame['levelDb'],levelDb=-200.0,dataValid=frame['detected'],blocksOk=detector.get('detection_events',0),blocksBad=0,standard=555,timeSec=result['signal_seconds'],inputRate=detector['sample_rate_hz'],binHz=0.0,centreHz=mode['center_frequency_hz'],catalog=0,lines=[],channels=[],frames=[frame],spectrum=[])
        return deepcopy(mode['published'])
