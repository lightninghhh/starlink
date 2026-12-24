# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
import argparse,json,sys
from pathlib import Path
import numpy as np
from .read_iq import read_iq
from .create_mode import create_mode
from .feed_mode import feed_mode
from .read_telemetry import read_telemetry
from .format_summary import format_summary
from .create_generator import create_generator
from .generate_samples import generate_samples
from .plot_results import plot_results

def run_receiver(argv=None):
    """Run the independent mode from SigMF or a finite native-source stream."""
    parser=argparse.ArgumentParser(description=run_receiver.__doc__)
    src=parser.add_mutually_exclusive_group(required=True)
    src.add_argument('--input',type=Path,help='SigMF cf32_le metadata file')
    src.add_argument('--source',choices=['signal','noise'])
    parser.add_argument('--sample-rate',type=float)
    parser.add_argument('--center-frequency',type=float)
    parser.add_argument('--samples',type=int,help='exact generated complex sample count')
    parser.add_argument('--snr-db',type=float,default=10.0)
    parser.add_argument('--seed',type=int,default=77)
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--gain-model',action='store_true')
    parser.add_argument('--lna-db',type=float,default=32)
    parser.add_argument('--vga-db',type=float,default=30)
    parser.add_argument('--amp-on',action='store_true')
    parser.add_argument('--threshold-db',type=float,default=8)
    parser.add_argument('--block-size',type=int,default=65536)
    parser.add_argument('--preview-samples',type=int,default=65536)
    parser.add_argument('--output',type=Path,required=True,help='new output directory; existing directories are refused')
    args=parser.parse_args(argv)
    owned=False;processed=0;interrupted=False;preview=[];preview_count=0
    try:
        if args.block_size<1 or args.block_size>1048576:raise ValueError('block-size must be 1..1048576')
        if not 0<=args.preview_samples<=300000:raise ValueError('preview-samples must be 0..300000')
        if args.input:
            if args.sample_rate is not None or args.center_frequency is not None or args.samples is not None or args.raw or args.gain_model or args.amp_on or args.snr_db!=10 or args.seed!=77 or args.lna_db!=32 or args.vga_db!=30:raise ValueError('file mode reads metadata unchanged; generator options are not applicable')
            iq,info=read_iq(args.input);fs=info['sample_rate_hz'];fc=info['center_frequency_hz'];total=info['sample_count'];generator=None
        else:
            if args.sample_rate is None or args.center_frequency is None or args.samples is None or args.samples<0:raise ValueError('source requires sample-rate, center-frequency and nonnegative samples')
            fs=args.sample_rate;fc=args.center_frequency;total=args.samples
            generator=create_generator(fs,args.snr_db,args.source=='noise',args.seed,args.gain_model,args.lna_db,args.vga_db,args.amp_on)
            info=dict(sample_rate_hz=fs,center_frequency_hz=fc,sample_count=total,shape=[total],dtype='<c8',iq_order='I0,Q0,I1,Q1,...',byte_order='little',synthetic=True,source=args.source,seed=args.seed,quantized=not args.raw,generator_config=generator['config'])
        mode=create_mode(fs,fc,args.threshold_db)
        args.output.mkdir(parents=True,exist_ok=False);owned=True
        (args.output/'input_metadata.json').write_text(json.dumps(info,indent=2,allow_nan=False),encoding='utf-8')
        with (args.output/'telemetry.jsonl').open('w',encoding='utf-8') as log:
            try:
                while processed<total:
                    count=min(args.block_size,total-processed)
                    block=generate_samples(generator,count,not args.raw) if generator is not None else iq[processed:processed+count]
                    snapshot=feed_mode(mode,block,count);processed+=count
                    if preview_count<args.preview_samples:
                        part=np.asarray(block[:args.preview_samples-preview_count],dtype=np.complex64).copy();preview.append(part);preview_count+=part.size
                    if snapshot is not None:log.write(json.dumps(snapshot,allow_nan=False)+'\n')
            except KeyboardInterrupt:interrupted=True
        state=mode['detector'];last=read_telemetry(mode)
        plots=plot_results(np.concatenate(preview) if preview else np.empty(0,np.complex64),fs,fc,state,args.output)
        result=dict(status='interrupted' if interrupted else 'completed',requested_samples=total,processed_samples=processed,processed_seconds=processed/fs,eof=not interrupted and processed==total,padded_samples=0,complete_windows=state['window_count'],pending_power_samples=int(state['pending_power'].size),pending_envelope_samples=int(state['pending_envelope'].size),final_detector=dict(detected=bool(state['detected']),feature_db=float(state['feature_db']),measured_hz=float(state['measured_hz'])),last_published=last,summary=format_summary(last),plots=plots,identity_confirmed=False)
        (args.output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        print(json.dumps(dict(output=str(args.output.resolve()),**result),allow_nan=False))
        return 130 if interrupted else 0
    except (ValueError,OSError,FloatingPointError,MemoryError,OverflowError) as error:
        if owned:(args.output/'error.json').write_text(json.dumps(dict(status='failed',processed_samples=processed,error=str(error))),encoding='utf-8')
        print('ERROR: '+str(error),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(run_receiver())
