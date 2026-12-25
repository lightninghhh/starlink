import argparse,hashlib,json,math
from pathlib import Path

def check_recording(record):
    """Audit an explicit local raw-IQ descriptor; no synthesis or retiming is performed."""
    issues=[];required=['path','datatype','sample_rate_hz','center_frequency_hz','iq_order','shape','source_url','real_capture','continuous','target_family','declared_sample_count']
    missing=[key for key in required if key not in record]
    if missing:return dict(eligible=False,issues=['missing fields: '+', '.join(missing)])
    rate=record['sample_rate_hz'];center=record['center_frequency_hz'];declared=record['declared_sample_count']
    if isinstance(rate,bool) or not isinstance(rate,(int,float)) or not math.isfinite(rate) or rate<=0:raise ValueError('finite positive sample_rate_hz required')
    if isinstance(center,bool) or not isinstance(center,(int,float)) or not math.isfinite(center):raise ValueError('finite center_frequency_hz required')
    if isinstance(declared,bool) or not isinstance(declared,int) or declared<0:raise ValueError('declared_sample_count must be a nonnegative integer')
    widths={'cf32_le':8,'ci16_le':4}
    if record['datatype'] not in widths:return dict(eligible=False,issues=['unsupported or non-IQ datatype'])
    if record['iq_order']!='I0,Q0,I1,Q1,...':issues.append('IQ order is not explicitly supported')
    if record['real_capture'] is not True:issues.append('not established as real capture')
    if record['continuous'] is not True:issues.append('continuity not established')
    if record['target_family']!='starlink_ku_framegap':issues.append('not the target Ku FrameGap waveform')
    if not isinstance(record['source_url'],str) or not record['source_url'].startswith(('https://','http://')):issues.append('source URL absent')
    path=Path(record['path'])
    if not path.is_file():return dict(eligible=False,issues=issues+['local data file unavailable'])
    size=path.stat().st_size;width=widths[record['datatype']];count=size//width
    if size%width:issues.append('truncated complex sample')
    if count!=declared:issues.append('declared count differs from physical file count')
    if record['shape']!=[count]:issues.append('shape differs from one-dimensional physical count')
    decimation=max(1,int(rate/200000));required_count=4*65536*decimation
    if count<required_count:issues.append('fewer than four complete envelope windows')
    digest=hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk=f.read(1024*1024)
            if not chunk:break
            digest.update(chunk)
    return dict(eligible=not issues,issues=issues,path=str(path.resolve()),bytes=size,physical_sample_count=count,declared_sample_count=declared,shape=[count],datatype=record['datatype'],iq_order=record['iq_order'],byte_order='little',sample_rate_hz=rate,center_frequency_hz=center,duration_seconds=count/rate,required_samples_for_four_windows=required_count,required_seconds_for_four_windows=required_count/rate,complete_envelope_windows=count//decimation//65536,sha256=digest.hexdigest(),needs_complex64_conversion=record['datatype']!='cf32_le',independent_identity_verified=record.get('independent_identity_verified') is True,scope='format/count/duration/provenance declarations only; not signal identity or detection accuracy')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=check_recording.__doc__);parser.add_argument('descriptor',type=Path);args=parser.parse_args()
    print(json.dumps(check_recording(json.loads(args.descriptor.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2))
