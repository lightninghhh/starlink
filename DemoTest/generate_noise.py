import argparse,json,math,sys
from pathlib import Path
import numpy as np

def generate_noise(output_directory,sample_count=60000000,sample_rate_hz=6000000,center_frequency_hz=12075117187.5,noise_power=.0002,seed=20261226):
    """Write finite complex Gaussian noise for a synthetic negative control."""
    if isinstance(sample_count,bool) or not isinstance(sample_count,int) or sample_count<0:raise ValueError('nonnegative integer sample_count required')
    if not math.isfinite(sample_rate_hz) or sample_rate_hz<=0 or not math.isfinite(center_frequency_hz) or not math.isfinite(noise_power) or noise_power<0:raise ValueError('finite stream parameters required')
    out=Path(output_directory);out.mkdir(parents=True,exist_ok=False);rng=np.random.RandomState(seed);count=0;power=0.
    with (out/'noise.sigmf-data').open('wb') as f:
        while count<sample_count:
            take=min(65536,sample_count-count);v=(rng.standard_normal((take,2))*math.sqrt(noise_power/2)).astype('<f4');x=v.view('<c8').reshape(-1);x.tofile(f);count+=take;power+=float(np.sum(v.astype(np.float64)**2))
    meta={'global':{'core:datatype':'cf32_le','core:sample_rate':sample_rate_hz,'core:version':'1.0.0','core:description':'Synthetic complex AWGN negative control, not real capture'},'captures':[{'core:sample_start':0,'core:frequency':center_frequency_hz}],'annotations':[]}
    (out/'noise.sigmf-meta').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    info=dict(synthetic=True,real_capture=False,seed=seed,samples=count,seconds=count/sample_rate_hz,noise_power=noise_power,measured_power=power/count if count else None,datatype='cf32_le',shape=[count],iq_order='I0,Q0,I1,Q1,...',byte_order='little')
    (out/'generation.json').write_text(json.dumps(info,indent=2),encoding='utf-8');print(json.dumps(info))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=generate_noise.__doc__);parser.add_argument('output');a=parser.parse_args();generate_noise(a.output)
