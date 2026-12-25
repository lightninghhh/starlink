import sys,json,time
from pathlib import Path
import numpy as np
from scipy.stats import beta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_detector import create_detector
from starlink_detector.analyze_envelope import analyze_envelope

def check_statistics():
    d=Path(__file__).resolve().parent;rows=[];trials=100;rate=200000;n=65536;t0=time.perf_counter()
    # Independent seeds/trials; every trial has four independent IQ blocks.
    for depth in [0,.05,.1,.3]:
        found=0
        for seed in range(trials):
            rng=np.random.default_rng(100000+seed);state=create_detector(rate,0)
            for block in range(4):
                idx=block*n+np.arange(n)
                noise=(rng.normal(size=n)+1j*rng.normal(size=n)).astype(np.complex64)
                if depth:noise*=np.sqrt(1+depth*np.cos(2*np.pi*750*idx/rate)).astype(np.float32)
                envelope=noise.real*noise.real+noise.imag*noise.imag
                analyze_envelope(state,envelope)
            found+=int(state['detected'])
        lo=0 if found==0 else float(beta.ppf(.025,found,trials-found+1))
        hi=1 if found==trials else float(beta.ppf(.975,found+1,trials-found))
        rows.append(dict(amplitude_power_modulation_depth=depth,detected=found,trials=trials,rate=found/trials,clopper_pearson_95=[lo,hi],label='noise false-alarm rate' if depth==0 else 'synthetic periodic-structure detection rate'))
    # Previously observed non-Starlink periodic tone remains a known confounder.
    report=dict(test_unit='one independent four-window trial',sample_rate_hz=rate,threshold_db_effective=5,results=rows,wall_seconds=time.perf_counter()-t0,caveats=['not measured Starlink Pd/Pfa','trials at different modulation depths share paired seeds; not independent across depths','no real capture identity ground truth'])
    (d/'statistics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':check_statistics()
