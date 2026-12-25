function run_ut_frame()
d=fileparts(mfilename('fullpath'));ref=prepare_reference(fullfile(fileparts(d),'Doc','参考文献','UT生成器参考源码.zip'));addpath(fullfile(ref,'utils'));
rng(20261224);
s=struct('SNRdB',NaN,'Fsr',240e6,'Fcr',12075117187.5,'beta',0);
x=genStrlkFrame(s);
assert(numel(x)==320000);
assert(all(isfinite(x)));
assert(all(x(end-1088+1:end)==0));
p=genPss(); q=genSss();
assert(isequal(x(1:1056),p)); assert(isequal(x(1057:2112),q));
fid=fopen(fullfile(d,'ut_matlab_frame.cf32'),'w','ieee-le');
a=zeros(2,numel(x),'single');a(1,:)=real(x);a(2,:)=imag(x);fwrite(fid,a,'single');fclose(fid);
save(fullfile(d,'ut_matlab_frame.mat'),'x','p','q','s');
r=struct('samples',numel(x),'sample_rate_hz',s.Fsr,'center_frequency_hz',s.Fcr,'seconds',numel(x)/s.Fsr,'guard_samples',1088,'frame_rate_hz',s.Fsr/numel(x),'average_power',mean(abs(x).^2),'pss_power',mean(abs(p).^2),'sss_power',mean(abs(q).^2));
fid=fopen(fullfile(d,'ut_matlab_frame.json'),'w');fwrite(fid,jsonencode(r,PrettyPrint=true));fclose(fid);disp(r);

end
