function ref=prepare_reference(archive)
% Original third-party source is extracted outside the project for validation.
script=fullfile(fileparts(mfilename('fullpath')),'resolve_reference.py');
[~,name,ext]=fileparts(archive);
python=getenv('STARLINK_PYTHON');if isempty(python),python='python';end
[status,resolved]=system(sprintf('"%s" "%s" "%s"',python,script,[name ext]));
if status~=0,error('Pinned reference preparation failed: %s',resolved);end
ref=tempname;mkdir(ref);unzip(strtrim(resolved),ref);
end
