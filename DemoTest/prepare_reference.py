import hashlib,tempfile,zipfile
from pathlib import Path
from resolve_reference import resolve_reference

def prepare_reference(archive_path):
    """Extract an immutable reference archive outside the delivered project."""
    archive=resolve_reference(Path(archive_path).name)
    key=hashlib.sha256(archive.read_bytes()).hexdigest()
    target=Path(tempfile.gettempdir())/'starlink_reference_cache'/key
    if not (target/'.complete').exists():
        target.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if not (target/name).resolve().is_relative_to(target.resolve()):raise ValueError('unsafe archive path')
            z.extractall(target)
        (target/'.complete').write_text(key)
    return target
