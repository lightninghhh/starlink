# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from pathlib import Path
import json,math
import numpy as np

def read_iq(metadata_path):
    """Strict supported SigMF subset; reject malformed or unsupported layouts."""
    mp=Path(metadata_path)
    if not str(mp).endswith('.sigmf-meta'):raise ValueError('expected .sigmf-meta')
    try:meta=json.loads(mp.read_text(encoding='utf-8-sig'))
    except (ValueError,UnicodeError) as e:raise ValueError('invalid UTF-8 JSON metadata') from e
    if not isinstance(meta,dict) or not isinstance(meta.get('global'),dict):raise ValueError('global object required')
    g=meta['global'];caps=meta.get('captures')
    for value in [g.get('core:sample_rate'), *(c.get('core:frequency') for c in meta.get('captures',[]) if isinstance(c,dict))] if isinstance(meta.get('captures',[]),list) else [g.get('core:sample_rate')]:
        if isinstance(value,(int,float)):
            try:math.isfinite(value)
            except OverflowError as e:raise ValueError('numeric metadata outside float64 range') from e
    if g.get('core:datatype')!='cf32_le':raise ValueError('cf32_le required')
    if not isinstance(g.get('core:version'),str) or not g['core:version']:raise ValueError('core:version required')
    for key in ['core:sample_rate']:
        value=g.get(key)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:raise ValueError('invalid sample rate')
    for key,default in [('core:num_channels',1),('core:offset',0),('core:trailing_bytes',0)]:
        v=g.get(key,default)
        if isinstance(v,bool) or not isinstance(v,int) or v!=default:raise ValueError('unsupported layout field '+key)
    if not isinstance(caps,list) or len(caps)!=1 or not isinstance(caps[0],dict):raise ValueError('single capture required')
    cap=caps[0]
    for key in ['core:sample_start','core:header_bytes']:
        v=cap.get(key,0 if key=='core:header_bytes' else None)
        if isinstance(v,bool) or not isinstance(v,int) or v!=0:raise ValueError('invalid capture start/header')
    fc=cap.get('core:frequency')
    if isinstance(fc,bool) or not isinstance(fc,(int,float)) or not math.isfinite(fc):raise ValueError('finite center frequency required')
    anns=meta.get('annotations',[])
    if not isinstance(anns,list):raise ValueError('annotations must be a list')
    path=Path(str(mp)[:-11]+'.sigmf-data')
    size=path.stat().st_size
    if size%8:raise ValueError('truncated complex sample')
    n=size//8
    for ann in anns:
        if not isinstance(ann,dict):raise ValueError('annotation must be an object')
        start=ann.get('core:sample_start');count=ann.get('core:sample_count',0)
        if any(isinstance(v,bool) or not isinstance(v,int) or v<0 for v in [start,count]) or start>n or count>n-start:raise ValueError('invalid annotation extent')
    iq=np.memmap(path,dtype='<c8',mode='r') if size else np.empty(0,np.complex64)
    return iq,dict(sample_count=n,sample_rate_hz=g['core:sample_rate'],center_frequency_hz=fc,shape=list(iq.shape),dtype=iq.dtype.str,iq_order='I0,Q0,I1,Q1,...',byte_order='little')
