# SPDX-License-Identifier: GPL-3.0-or-later
import os,json,sys,subprocess,tempfile,hashlib
from pathlib import Path
import numpy as np
from unittest.mock import patch
from scipy.signal import stft
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Source'))
from starlink_detector.create_generator import create_generator
from starlink_detector.generate_samples import generate_samples
from starlink_detector.create_mode import create_mode
from starlink_detector.feed_mode import feed_mode
from starlink_detector.read_telemetry import read_telemetry
from starlink_detector.run_receiver import run_receiver

def check_runner():
    root=Path(__file__).resolve().parents[1];records=[];env={**os.environ,'PYTHONPATH':str(root/'Source')}
    with tempfile.TemporaryDirectory(prefix='starlink_runner_') as folder:
        temp=Path(folder);fs=6000000;fc=11325000000;n=12000037;block_size=65536
        meta=temp/'fixture.sigmf-meta';data=temp/'fixture.sigmf-data'
        meta.write_text(json.dumps({'global':{'core:datatype':'cf32_le','core:version':'1.2.6','core:sample_rate':fs},'captures':[{'core:sample_start':0,'core:frequency':fc}],'annotations':[]}),encoding='utf-8')
        source=create_generator(fs,snr_db=10);mode=create_mode(fs,fc);snapshots=[];remaining=n;prefix=None
        with data.open('wb') as f:
            while remaining:
                iq=generate_samples(source,min(block_size,remaining));iq.astype('<c8').tofile(f)
                if prefix is None:prefix=iq.copy()
                snapshot=feed_mode(mode,iq,iq.size)
                if snapshot is not None:snapshots.append(snapshot)
                remaining-=iq.size
        common=['--block-size',str(block_size),'--preview-samples','65536']
        for kind,options in [('signal',['--source','signal','--sample-rate',str(fs),'--center-frequency',str(fc),'--samples',str(n)]),('file',['--input',str(meta)])]:
            out=temp/kind;proc=subprocess.run([sys.executable,"-m","starlink_detector.run_receiver",*options,*common,'--output',str(out)],env=env,capture_output=True,text=True,check=True,timeout=120)
            result=json.loads((out/'result.json').read_text());rows=[json.loads(line) for line in (out/'telemetry.jsonl').read_text().splitlines()]
            assert rows==snapshots and result['last_published']==read_telemetry(mode)
            assert result['processed_samples']==n and result['padded_samples']==0 and result['eof']
            assert result['pending_power_samples']==mode['detector']['pending_power'].size and result['pending_envelope_samples']==mode['detector']['pending_envelope'].size
            assert result['final_detector']['feature_db']==mode['detector']['feature_db']
            p=np.load(out/'plot_data.npz');freq,t,z=stft(prefix,fs=fs,window='hann',nperseg=1024,noverlap=512,return_onesided=False,boundary=None,padded=False)
            power=np.fft.fftshift(np.abs(z.astype(np.complex128))**2,axes=0)
            assert np.array_equal(p['stft_power'],power) and np.array_equal(p['mean_power'],power.mean(axis=1))
            assert np.array_equal(p['stft_db'],10*np.log10(np.maximum(power,1e-30)))
            assert np.array_equal(p['frequency_hz'],np.fft.fftshift(freq)) and np.array_equal(p['time_seconds'],t)
            assert np.array_equal(p['period_power_scaled'],mode['detector']['spectrum'][:32768])
            p.close()
            assert all((out/name).stat().st_size>1000 for name in ['input_three_plots.png','output_period_spectrum.png'])
            records.append(dict(case=kind,samples=n,tail_samples=n%block_size,snapshots=len(rows),api_exact=True,common_stft_exact=True,period_spectrum_exact=True))
        for count in [0,1,17]:
            out=temp/('short'+str(count));assert run_receiver(['--source','noise','--sample-rate','1000','--center-frequency','0','--samples',str(count),'--output',str(out)])==0
            result=json.loads((out/'result.json').read_text());assert result['processed_samples']==count and result['complete_windows']==0 and not result['final_detector']['detected']
            assert result['plots']['plotted']==(count>=2)
            records.append(dict(case='short',samples=count,passed=True))
        data.write_bytes(b'');out=temp/'empty_file';assert run_receiver(['--input',str(meta),'--output',str(out)])==0
        assert json.loads((out/'result.json').read_text())['processed_samples']==0;records.append(dict(case='empty_file',passed=True))
        original=(temp/'file/result.json').read_bytes()
        errors=[['--input',str(meta),'--output',str(temp/'file')],['--input',str(meta),'--sample-rate','1000','--output',str(temp/'bad_override')],['--source','signal','--samples','-1','--output',str(temp/'bad_count')],['--source','noise','--sample-rate','nan','--center-frequency','0','--samples','1','--output',str(temp/'bad_nan')],['--input',str(meta),'--block-size','0','--output',str(temp/'bad_block')],['--input',str(meta),'--preview-samples','300001','--output',str(temp/'bad_preview')]]
        for options in errors:
            proc=subprocess.run([sys.executable,"-m","starlink_detector.run_receiver",*options],env=env,capture_output=True,text=True);assert proc.returncode==2
        assert (temp/'file/result.json').read_bytes()==original
        data.write_bytes(b'123');assert run_receiver(['--input',str(meta),'--output',str(temp/'truncated')])==2
        huge=np.full(31,np.complex64(1e30+1e30j));huge.astype('<c8').tofile(data)
        assert run_receiver(['--input',str(meta),'--output',str(temp/'overflow')])==2
        assert json.loads((temp/'overflow/error.json').read_text())['status']=='failed' and not (temp/'overflow/result.json').exists()
        records.append(dict(case='invalid_inputs_and_overwrite',rejections=len(errors)+2,existing_output_unchanged=True))
        out=temp/'interrupted'
        with patch('starlink_detector.run_receiver.generate_samples',side_effect=[prefix,KeyboardInterrupt()]):
            assert run_receiver(['--source','signal','--sample-rate',str(fs),'--center-frequency',str(fc),'--samples',str(n),'--output',str(out)])==130
        result=json.loads((out/'result.json').read_text())
        assert result['status']=='interrupted' and result['processed_samples']==65536 and not result['eof']
        records.append(dict(case='interrupt_handler',processed_samples=65536,exit_code=130,passed=True))
    result=dict(passed=True,cases=records,source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'Source').rglob('*.py')},scope='standalone finite CLI contract, public API parity and plot matrices; not real accuracy',interrupt_note='KeyboardInterrupt injected at generation boundary; OS terminal signal dispatch not separately tested')
    (root/'DemoTest/runner_contract.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('RUNNER_CONTRACT_PASSED')

if __name__=='__main__':check_runner()
