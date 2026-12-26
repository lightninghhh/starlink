function generate_ut_stream()
% Original UT frame generator plus an explicit stateful receiver-rate wrapper.
d=fileparts(mfilename('fullpath'));root=fileparts(d);
ref=prepare_reference('UT生成器参考源码.zip');
addpath(fullfile(ref,'utils'));rng(20261225);
fs=240e6;outfs=6e6;fc=12075117187.5;frames=1500;
b=fir1(800,1/40,kaiser(801,5));dec=dsp.FIRDecimator(40,b);
s=struct('SNRdB',NaN,'Fsr',fs,'Fcr',fc,'beta',0);
% First compare stateful decimator against a single uninterrupted FIR operation.
a=genStrlkFrame(s);v=genStrlkFrame(s);whole=filter(b,1,[a;v]);whole=whole(1:40:end);
pieces=[dec(a);dec(v)];err=max(abs(whole-pieces));assert(err<1e-10);reset(dec);
% Return to fixed seed so the verification does not consume generation draws.
rng(20261225);fid=fopen(fullfile(d,'ut_matlab_stream.sigmf-data'),'w','ieee-le');assert(fid>=0);
count=0;sp=0;npow=0;t0=tic;
try
for k=1:frames
 frame=genStrlkFrame(s);assert(numel(frame)==320000 && all(frame(end-1087:end)==0));
 y=dec(frame);assert(numel(y)==8000);
 t=(count+(0:numel(y)-1)')/outfs;
 y=y.*exp(1j*2*pi*(15000*t+50*t.^2));
 noise=sqrt(0.0002/2)*(randn(size(y))+1j*randn(size(y)));
 sp=sp+sum(abs(y).^2);npow=npow+sum(abs(noise).^2);
 y=y+noise;assert(all(isfinite(y)));
 iq=zeros(2,numel(y),'single');iq(1,:)=real(y);iq(2,:)=imag(y);
 fwrite(fid,iq,'single');count=count+numel(y);
 if mod(k,250)==0,fprintf('frames=%d/%d samples=%d elapsed=%.1fs\n',k,frames,count,toc(t0));end
end
catch caught_error
 fclose(fid);rethrow(caught_error);
end
assert(fclose(fid)==0);assert(count==12000000);
info=dir(fullfile(d,'ut_matlab_stream.sigmf-data'));assert(info.bytes==count*8);
meta=sprintf('{"global":{"core:datatype":"cf32_le","core:sample_rate":6000000,"core:version":"1.0.0","core:description":"Original UT MATLAB frames plus stateful FIR receiver wrapper, CFO slope and AWGN; synthetic, not real capture"},"captures":[{"core:sample_start":0,"core:frequency":%.15g}],"annotations":[]}',fc);
fid=fopen(fullfile(d,'ut_matlab_stream.sigmf-meta'),'w');fwrite(fid,meta);fclose(fid);
r=struct('frames',frames,'samples',count,'sample_rate_hz',outfs,'native_sample_rate_hz',fs,'center_frequency_hz',fc,'seconds',count/outfs,'dtype','cf32_le','shape',[count,1],'numpy_shape',count,'iq_order','I0,Q0,I1,Q1,...','fir_taps',801,'fir_group_delay_input_samples',400,'fir_group_delay_output_samples',10,'whole_vs_stream_max_error',err,'cfo_hz',15000,'frequency_slope_hz_per_s',100,'model_snr_db',10*log10(sp/npow),'elapsed_seconds',toc(t0));
fid=fopen(fullfile(d,'ut_matlab_stream_generation.json'),'w');fwrite(fid,jsonencode(r,PrettyPrint=true));fclose(fid);disp(r);
end
