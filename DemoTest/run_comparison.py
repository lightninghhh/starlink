# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
import sys,json,csv,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.read_iq import read_iq

def run_comparison():
    root=Path(__file__).resolve().parents[2]
    out=Path(__file__).resolve().parent
    results=[]
    for name,stem in [('signal','starlink_framewise_6Msps'),('noise','noise_control_6Msps')]:
        x,info=read_iq(out/'Data'/(stem+'.sigmf-meta'))
        reference=list(csv.DictReader((out/'cpp-reference'/(name+'.csv')).open(encoding='utf-8-sig')))
        for block in [65536,10007]:
            state=create_detector(info['sample_rate_hz'],info['center_frequency_hz'])
            rows=[];t=time.perf_counter()
            for i in range(0,x.size,block):
                chunk=x[i:i+block]
                row=process_samples(state,chunk,chunk.size,info['sample_rate_hz'],info['center_frequency_hz'])
                if row is not None:rows.append(row)
            elapsed=time.perf_counter()-t
            if block==65536:
                assert len(rows)==len(reference)
                error=max(abs(row['feature_db']-float(ref['feature_db'])) for row,ref in zip(rows,reference) if row['window_count'])
                assert all(row['detected']==bool(int(ref['detected'])) for row,ref in zip(rows,reference))
                assert error<0.05,(name,error)
            else:error=None
            assert rows[-1]['detected']==(name=='signal')
            assert state['sample_count']==30000000
            results.append(dict(case=name,block=block,info=info,last_snapshot=rows[-1],window_count=state['window_count'],max_feature_error_db=error,wall_seconds=elapsed))
    (out/'comparison.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    run_comparison()
