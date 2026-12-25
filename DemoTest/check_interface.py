# SPDX-License-Identifier: GPL-3.0-or-later
import sys,json,tempfile,ast
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.validate_iq import validate_iq
from starlink_detector.create_detector import create_detector
from starlink_detector.process_samples import process_samples
from starlink_detector.analyze_envelope import analyze_envelope
from starlink_detector.read_iq import read_iq

def check_interface():
    passed=[]
    constant=create_detector(6000000,12075117187.5)
    for _ in range(4):analyze_envelope(constant,np.ones(65536,np.float32))
    assert not constant['detected'] and constant['feature_db']==-60.0
    np.testing.assert_array_equal(constant['spectrum'],np.zeros(65536,np.float32))
    passed.append('constant_envelope_analytic_zero_spectrum')
    tiny_state=create_detector(1,0)
    for fs,fc in [(True,0),(1,False),(np.array([1]),0)]:
        with np.testing.assert_raises(ValueError):process_samples(tiny_state,np.zeros(1,np.complex64),1,fs,fc)
    passed.append('reject_boolean_or_array_stream_parameters')
    for label,x in [('native',np.array([1+2j,3-4j],np.complex64)),('big_endian',np.array([1+2j,3-4j],dtype='>c8')),('strided',np.array([1+2j,0j,3-4j,0j],np.complex64)[::2])]:
        y=validate_iq(x,2);np.testing.assert_array_equal(y,[1+2j,3-4j]);assert y.dtype==np.complex64 and y.flags.c_contiguous
        passed.append(label)
    for x in [np.zeros(3,np.float32),np.zeros((3,2),np.float32),np.zeros((3,1),np.complex64),np.zeros(3,np.complex128)]:
        with np.testing.assert_raises(TypeError):validate_iq(x,x.size)
    with np.testing.assert_raises(ValueError):validate_iq(np.zeros(3,np.complex64),2)
    with np.testing.assert_raises(ValueError):create_detector(float('nan'),1)
    with np.testing.assert_raises(ValueError):create_detector(0,12075117187.5)
    a=create_detector(6000000,12075117187.5)
    with np.testing.assert_raises(ValueError):process_samples(a,np.zeros(2,np.complex64),2,6000001,12075117187.5)
    assert process_samples(a,np.empty(0,np.complex64),0,6000000,12075117187.5) is None
    bad=np.array([complex(float('nan'),0),complex(0,float('inf'))],np.complex64)
    np.testing.assert_array_equal(validate_iq(bad,2),[0j,0j])
    rng=np.random.default_rng(1);x=(rng.normal(size=2200000)+1j*rng.normal(size=2200000)).astype(np.complex64)
    a=create_detector(6000000,12075117187.5);b=create_detector(6000000,12075117187.5)
    process_samples(a,x,x.size,6000000,12075117187.5)
    for i in range(0,x.size,10007):process_samples(b,x[i:i+10007],x[i:i+10007].size,6000000,12075117187.5)
    np.testing.assert_array_equal(a['spectrum'],b['spectrum'])
    np.testing.assert_array_equal(a['pending_power'],b['pending_power'])
    np.testing.assert_array_equal(a['pending_envelope'],b['pending_envelope'])
    passed+=['reject_wrong_dtype_shape_count','reject_invalid_parameters','reject_stream_parameter_change','empty_input','sanitize_nonfinite','chunk_invariance_internal_spectrum','reset_by_recreate']
    assert a['pending_envelope'].size<=65535 and a['pending_power'].size<a['decimation']
    for path in (Path(__file__).resolve().parents[1]/'Source').rglob('*.py'):
        tree=ast.parse(path.read_text(encoding='utf-8'))
        functions=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        assert len(functions)==1 and functions[0].name==path.stem
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)/'case'
        meta={'global':{'core:datatype':'cf32_le','core:sample_rate':6000000,'core:version':'1.0.0'},'captures':[{'core:sample_start':0,'core:frequency':12075117187.5}]}
        mp=base.with_suffix('.sigmf-meta');dp=base.with_suffix('.sigmf-data')
        mp.write_text(json.dumps(meta));dp.write_bytes(b'123')
        with np.testing.assert_raises(ValueError):read_iq(mp)
        dp.write_bytes(b'')
        empty,info=read_iq(mp);assert empty.size==0
        meta['global']['core:datatype']='rf32_le';mp.write_text(json.dumps(meta))
        with np.testing.assert_raises(ValueError):read_iq(mp)
        meta['global']['core:datatype']='cf32_le';meta['global']['core:num_channels']=2;mp.write_text(json.dumps(meta))
        with np.testing.assert_raises(ValueError):read_iq(mp)
        meta['global']['core:num_channels']=1;meta['captures'][0]['core:header_bytes']=16;mp.write_text(json.dumps(meta))
        with np.testing.assert_raises(ValueError):read_iq(mp)
        meta['captures'][0]['core:header_bytes']=0;meta['captures'].append(meta['captures'][0]);mp.write_text(json.dumps(meta))
        with np.testing.assert_raises(ValueError):read_iq(mp)
    passed+=['buffer_bounds','one_function_per_source_file','truncated_file_rejected','real_file_rejected','multiple_captures_rejected','empty_file','multichannel_rejected','capture_header_rejected']
    (Path(__file__).resolve().parent/'interface.json').write_text(json.dumps({'passed':passed},indent=2))
    print('PASS',passed)

if __name__=='__main__':check_interface()
