import json,os,subprocess,tempfile,zipfile
from pathlib import Path
from unittest.mock import patch
from resolve_reference import resolve_reference


def check_reference_cache():
    """Reject corrupted caches and project-local originals instead of trusting them."""
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'DemoTest/reference_inputs.json').read_text(encoding='utf-8'))
    name=next(iter(manifest['archives']));entry=manifest['archives'][name]
    with tempfile.TemporaryDirectory(prefix='starlink_bad_cache_') as folder:
        bad=Path(folder)/entry['sha256']/name;bad.parent.mkdir();bad.write_bytes(b'invalid archive')
        with patch.dict(os.environ,{'STARLINK_REFERENCE_CACHE':folder}):
            try:resolve_reference(name)
            except ValueError as error:assert 'checksum' in str(error)
            else:raise AssertionError('corrupted reference accepted')
    with patch.dict(os.environ,{'STARLINK_REFERENCE_CACHE':str(root/'DemoTest/invalid-cache')}):
        try:resolve_reference(name)
        except ValueError as error:assert 'outside' in str(error)
        else:raise AssertionError('in-project reference cache accepted')
    with tempfile.TemporaryDirectory(prefix='starlink_bad_snapshot_') as folder:
        snapshot=Path(folder)/('snapshot-'+manifest['revision']+'.zip')
        with zipfile.ZipFile(snapshot,'w') as z:z.comment=b'incorrect-revision'
        with patch.dict(os.environ,{'STARLINK_REFERENCE_CACHE':folder}),patch('resolve_reference.subprocess.run',return_value=subprocess.CompletedProcess([],1,stdout=b'')):
            try:resolve_reference(name)
            except ValueError as error:assert 'revision' in str(error)
            else:raise AssertionError('wrong snapshot revision accepted')
    try:resolve_reference('unlisted.zip')
    except ValueError:pass
    else:raise AssertionError('unknown reference accepted')
    (root/'DemoTest/reference_cache.json').write_text(json.dumps(dict(passed=True,corrupt_cache_rejected=True,project_cache_rejected=True,wrong_snapshot_revision_rejected=True,unknown_input_rejected=True),indent=2),encoding='utf-8')
    print('REFERENCE_CACHE_PASSED')


if __name__=='__main__':check_reference_cache()
