# SPDX-License-Identifier: GPL-3.0-or-later
import sys,json,csv,subprocess,os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.read_iq import read_iq
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples

def check_capture(stem='ut_structural_channel'):
    here=Path(__file__).resolve().parent
    root=here.parents[1]
    x,info=read_iq(here/(stem+'.sigmf-meta'))
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    # C++ opens a relative ASCII filename; cwd may contain Unicode on Windows.
    with (here/(stem+'_cpp.csv')).open('w') as out,(here/(stem+'_cpp.log')).open('w') as err:
        subprocess.run([str(here/'cpp-reference/starlink_test.exe'),stem+'.sigmf-data',str(info['sample_rate_hz']),'65536'],cwd=here,env=env,stdout=out,stderr=err,check=True)
    reference=list(csv.DictReader((here/(stem+'_cpp.csv')).open(encoding='utf-8-sig')))
    state=create_detector(info['sample_rate_hz'],info['center_frequency_hz']);rows=[]
    for i in range(0,x.size,65536):
        chunk=x[i:i+65536]
        result=process_samples(state,chunk,chunk.size,info['sample_rate_hz'],info['center_frequency_hz'])
        if result is not None:rows.append(result)
    assert len(rows)==len(reference)
    errors=[abs(row['feature_db']-float(ref['feature_db'])) for row,ref in zip(rows,reference) if row['window_count']]
    assert max(errors)<0.05
    assert all(row['detected']==bool(int(ref['detected'])) for row,ref in zip(rows,reference))
    assert rows[-1]['detected']
    (here/(stem+'_comparison.json')).write_text(json.dumps(dict(info=info,max_feature_error_db=max(errors),last_snapshot=rows[-1],total_samples=state['sample_count'],window_count=state['window_count']),indent=2))
    print((here/(stem+'_comparison.json')).read_text())

if __name__=='__main__':check_capture(sys.argv[1] if len(sys.argv)>1 else 'ut_structural_channel')
