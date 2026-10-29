"""Retain reusable compiler inputs independently of the disposable node cache."""
import gzip
import json
import os
from pathlib import Path
import shutil
import tempfile


def retain_blob(cache, identity, target, data):
    # Cache lookup already validated the decoded producer bytes. Reuse its
    # compression when present; eviction must never remove a run's input.
    from cache import InvalidBlob
    try:
        packed = cache.read_packed_blob(identity)
    except (InvalidBlob, FileNotFoundError):
        packed = gzip.compress(data, mtime=0)
    cache.atomic(target, lambda temporary: temporary.write_bytes(packed))


def completed_rows(run):
    """Reuse terminal failures and successes whose actual outputs still exist."""
    run = Path(run)
    completed, lost = {}, []
    for path in (run/'rows').glob('*.json.gz'):
        row = json.loads(gzip.decompress(path.read_bytes()))
        index = int(row['id'])
        if row['compiled'] and not all((run/folder/(str(index)+suffix)).is_file()
                                      for folder, suffix in [('units', '.bc.gz'), ('objects', '.o.gz')]):
            lost.append(index)
        else:
            if row['compiled']:
                for folder, suffix in [('units', '.bc.gz'), ('objects', '.o.gz')]:
                    target = run/folder/(str(index)+suffix)
                    if target.is_symlink():
                        descriptor, temporary = tempfile.mkstemp(dir=target.parent, prefix=target.name+'.retain-')
                        try:
                            with os.fdopen(descriptor, 'wb') as destination, target.open('rb') as source:
                                shutil.copyfileobj(source, destination)
                            os.replace(temporary, target)
                        finally:
                            Path(temporary).unlink(missing_ok=True)
            completed[index] = row
    return completed, sorted(lost)
