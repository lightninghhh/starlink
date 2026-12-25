function verify_reference(stem)
if nargin<1,stem='ut_structural_channel';end
% Independent MATLAB reference of documented power-envelope equations.
root=fileparts(fileparts(mfilename('fullpath'))); data=fullfile(root,'DemoTest');
fid=fopen(fullfile(data,[stem,'.sigmf-data']),'r','ieee-le');raw=fread(fid,[2,Inf],'*single');fclose(fid);
x=complex(raw(1,:),raw(2,:));fs=6e6;D=30;N=65536;
p=real(x).^2+imag(x).^2;groups=reshape(p(1:floor(numel(p)/D)*D),D,[]);
sums=zeros(1,size(groups,2),'single');for j=1:D,sums=sums+groups(j,:);end
envelope=sums/single(D);spectrum=zeros(1,N,'single');window_count=floor(numel(envelope)/N);reports=zeros(window_count,4);
for k=1:window_count
 e=envelope((k-1)*N+1:k*N);m=mean(double(e));w=single((double(e)-m).*(0.5-0.5*cos(2*pi*(0:N-1)/N)));
 z=fft(complex(w));power=real(z).^2+imag(z).^2;spectrum=spectrum+power;
 if k==1,first_envelope=e;first_window=w;first_power=power;end
 best=0;rate=0;
 for ppm=-60:4:60
  fr=750*(1+ppm*1e-6);total=0;ref=0;
  for h=1:8
   bi=round(fr*h/(fs/D/N));if bi+40>=N/2 || bi<45,continue;end
   pk=max(spectrum(bi+(-1:1)+1));nb=sort([spectrum(bi+(10:40)+1),spectrum(bi-(10:40)+1)]);
   total=total+double(pk);ref=ref+double(nb(32));
  end
  if ref>0 && total/ref>best,best=total/ref;rate=fr;end
 end
 db=single(10*log10(max(best,1e-6)));reports(k,:)=[k,rate,double(db),k>=4 && db>5];
end
save(fullfile(data,[stem,'_matlab_reference.mat']),'first_envelope','first_window','first_power','spectrum','reports','window_count');
disp('MATLAB_REFERENCE_OK');disp(reports);
end
