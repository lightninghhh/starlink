function ref=prepare_reference(archive)
% Original third-party source is extracted outside the project for validation.
ref=tempname;mkdir(ref);unzip(archive,ref);
end
