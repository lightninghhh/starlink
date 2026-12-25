import sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples

def check_counterexample():
    d=Path(__file__).resolve().parent;p=d/'Data/nonstarlink_periodic_tone.cf32';x=np.memmap(p,dtype='<c8',mode='r');state=create_detector(6000000,12075117187.5)
    for start in range(0,x.size,65536):block=x[start:start+65536];process_samples(state,block,block.size,6000000,12075117187.5)
    assert state['detected'],'known false-positive counterexample must remain visible'
    h=hashlib.sha256()
    with p.open('rb') as f:
        while True:
            chunk=f.read(1024*1024)
            if not chunk:break
            h.update(chunk)
    result=dict(file=p.name,sha256=h.hexdigest(),sample_rate_hz=6000000,center_frequency_hz=12075117187.5,sample_count=int(x.size),dtype='<c8',iq_order='I0,Q0,I1,Q1,...',feature_db=state['feature_db'],detected=True,true_identity='non-Starlink periodic tone; preserved original fixture',interpretation='known identity false positive; consistency does not remove this algorithmic boundary')
    (d/'counterexample.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':check_counterexample()
