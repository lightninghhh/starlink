import json,tempfile
from pathlib import Path
from check_recording import check_recording

def check_admission():
    """Test audit arithmetic and rejection with sparse byte fixtures, not RF captures."""
    cases=[]
    with tempfile.TemporaryDirectory(prefix='starlink_admission_') as folder:
        p=Path(folder)/'fixture.cf32'
        with p.open('wb') as f:f.truncate(4*65536*8)
        descriptor=dict(path=str(p),datatype='cf32_le',sample_rate_hz=200000,center_frequency_hz=11325000000,iq_order='I0,Q0,I1,Q1,...',shape=[262144],source_url='https://example.invalid/test-fixture',real_capture=True,continuous=True,target_family='starlink_ku_framegap',declared_sample_count=262144)
        result=check_recording(descriptor);assert result['eligible'] and result['duration_seconds']==1.31072 and not result['independent_identity_verified'];cases.append('four_window_boundary_arithmetic')
        for changes,expected in [({'declared_sample_count':262145},'declared count differs'),({'continuous':None},'continuity not established'),({'target_family':'starlink_dtc_lte'},'not the target'),({'real_capture':False},'not established as real'),({'shape':[1,262144]},'shape differs'),({'iq_order':'Q0,I0'},'IQ order')]:
            result=check_recording({**descriptor,**changes});assert not result['eligible'] and any(expected in x for x in result['issues']);cases.append(expected)
        with p.open('wb') as f:f.truncate((262144-1)*8)
        result=check_recording({**descriptor,'shape':[262143],'declared_sample_count':262143});assert not result['eligible'] and result['complete_envelope_windows']==3;cases.append('one_sample_short_rejected')
        with p.open('ab') as f:f.write(b'x')
        result=check_recording(descriptor);assert not result['eligible'] and 'truncated complex sample' in result['issues'];cases.append('truncated_complex_rejected')
        assert not check_recording({})['eligible'];cases.append('missing_metadata_rejected')
        result=check_recording({**descriptor,'path':str(Path(folder)/'missing')});assert not result['eligible'];cases.append('missing_file_rejected')
    result=dict(passed=True,cases=cases,scope='audit utility tests only; sparse byte fixtures are not real signals and do not validate detector accuracy')
    (Path(__file__).parent/'admission_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('ADMISSION_CHECKS_PASSED',len(cases))

if __name__=='__main__':check_admission()
