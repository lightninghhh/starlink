function generate_long_stream(seconds,output_directory)
% Original UT genStrlkFrame plus stateful FIR wrapper; synthetic IQ only.
if nargin<1,seconds=10;end
if nargin<2,output_directory=fullfile(fileparts(mfilename('fullpath')),['ut_long_' datestr(now,'yyyymmdd_HHMMSS')]);end
assert(isscalar(seconds)&&isfinite(seconds)&&seconds>=2&&abs(seconds*750-round(seconds*750))<1e-9,'Use >=2 seconds and a whole number of frames.');
assert(~isfolder(output_directory)&&~isfile(output_directory),'Output must not exist.');
d=fileparts(mfilename('fullpath'));root=fileparts(d);
archive='UT生成器参考源码.zip';
ref=prepare_reference(archive);addpath(fullfile(ref,'utils'));rng(20261225);
fs=240e6;outfs=6e6;fc=12075117187.5;frames=round(seconds*750);
b=fir1(800,1/40,kaiser(801,5));dec=dsp.FIRDecimator(40,b);
s=struct('SNRdB',NaN,'Fsr',fs,'Fcr',fc,'beta',0);
a=genStrlkFrame(s);v=genStrlkFrame(s);whole=filter(b,1,[a;v]);whole=whole(1:40:end);
pieces=[dec(a);dec(v)];err=max(abs(whole-pieces));assert(err<1e-10);reset(dec);rng(20261225);
mkdir(output_directory);fid=fopen(fullfile(output_directory,'stream.sigmf-data'),'w','ieee-le');assert(fid>=0);
count=0;sp=0;npow=0;t0=tic;prefixes=zeros(256,3);
try
for k=1:frames
 frame=genStrlkFrame(s);assert(numel(frame)==320000&&all(frame(end-1087:end)==0));
 if k<=3,prefixes(:,k)=frame(2113:2368);end
 y=dec(frame);assert(numel(y)==8000);
 t=(count+(0:numel(y)-1)')/outfs;
 y=y.*exp(1j*2*pi*(15000*t+50*t.^2));
 noise=sqrt(0.0002/2)*(randn(size(y))+1j*randn(size(y)));
 sp=sp+sum(abs(y).^2);npow=npow+sum(abs(noise).^2);y=y+noise;
 assert(all(isfinite(y)));iq=zeros(2,numel(y),'single');iq(1,:)=real(y);iq(2,:)=imag(y);
 assert(fwrite(fid,iq,'single')==2*numel(y));count=count+numel(y);
 if mod(k,250)==0,fprintf('frames=%d/%d samples=%d elapsed=%.1fs\n',k,frames,count,toc(t0));end
end
catch caught_error
 fclose(fid);rethrow(caught_error);
end
assert(fclose(fid)==0);assert(count==round(seconds*outfs));assert(~isequal(prefixes(:,1),prefixes(:,2))&&~isequal(prefixes(:,2),prefixes(:,3)));
info=dir(fullfile(output_directory,'stream.sigmf-data'));assert(info.bytes==count*8);
global_meta=struct('core_datatype','cf32_le','core_sample_rate',outfs,'core_version','1.0.0');
meta=sprintf('{"global":{"core:datatype":"cf32_le","core:sample_rate":6000000,"core:version":"1.0.0","core:description":"Synthetic: original UT MATLAB frames with stateful FIR decimation, continuous phase CFO/rate and AWGN; not real capture"},"captures":[{"core:sample_start":0,"core:frequency":%.15g}],"annotations":[]}',fc);
fid=fopen(fullfile(output_directory,'stream.sigmf-meta'),'w');fwrite(fid,meta);fclose(fid);
r=struct('source_url','https://gitlab.com/radionavlab/public/ut-starlink-signal-simulator','generator','original genStrlkFrame + independent stateful receiver wrapper','synthetic',true,'real_capture',false,'seed',20261225,'frames',frames,'frame_rate_hz',750,'samples',count,'sample_rate_hz',outfs,'native_sample_rate_hz',fs,'center_frequency_hz',fc,'seconds',count/outfs,'datatype','cf32_le','numpy_shape',count,'iq_order','I0,Q0,I1,Q1,...','byte_order','little','fir_taps',801,'fir_group_delay_output_samples',10,'whole_vs_stream_max_error',err,'distinct_frame_prefixes_checked',true,'cfo_hz',15000,'frequency_slope_hz_per_s',100,'model_snr_db',10*log10(sp/npow),'elapsed_seconds',toc(t0),'native_genStrlkStream_equivalence_claimed',false);
fid=fopen(fullfile(output_directory,'generation.json'),'w');fwrite(fid,jsonencode(r,PrettyPrint=true));fclose(fid);disp(r);
end
