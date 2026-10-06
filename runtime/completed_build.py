"""Retire completed cut IR and ELF copies while retaining replay inputs."""
from pathlib import Path
import shutil
import subprocess


def archive_completed_build(work):
    work = Path(work).resolve()
    retained = {}
    for name, suffix in (('units', '.bc'), ('objects', '.o')):
        source = work / name
        # A retired cut retains only its report tables. Do not replace its
        # complete archive with those tables on a later report replay.
        if not source.is_dir() or not any(source.rglob('*' + suffix)):
            continue
        tables = {path.name: path.read_bytes() for path in source.glob('*.tsv')}
        archive = source.with_suffix('.tar.gz')
        temporary = archive.with_suffix('.gz.tmp')
        try:
            subprocess.run(['tar', '-I', 'gzip -1', '-cf', str(temporary),
                            '-C', str(source.parent), name], check=True)
            # Read back and compare before retiring the only expanded copy.
            subprocess.run(['tar', '-dzf', str(temporary), '-C', str(source.parent)],
                           check=True)
            temporary.replace(archive)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        shutil.rmtree(source)
        if tables:
            source.mkdir()
            for filename, data in tables.items():
                (source / filename).write_bytes(data)
        retained[name] = {'archive': str(archive), 'bytes': archive.stat().st_size}
    return retained


def restore_completed_cut(work):
    source = Path(work).resolve() / 'units'
    archive = source.with_suffix('.tar.gz')
    if archive.exists() and not any(source.rglob('*.bc')):
        subprocess.run(['tar', '-xzf', str(archive), '-C', str(source.parent)], check=True)
