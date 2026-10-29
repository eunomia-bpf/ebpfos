"""Share immutable compression only when the run keeps its own file reference."""
import errno
import gzip
import hashlib
import json
import os
from pathlib import Path
import uuid
import zlib


def terminal_rows(run):
    """Outputs and CAS saves precede each terminal compiler row publication."""
    run=Path(run);rows=[]
    for path in sorted((run/'rows').glob('*.json.gz')):
        try:row=json.loads(gzip.decompress(path.read_bytes()))
        except (OSError,EOFError,zlib.error,ValueError):continue
        index=str(row.get('id'))
        if path.name!=index+'.json.gz' or not row.get('compiled'):continue
        if all((run/folder/(index+suffix)).is_file()
               for folder,suffix in [('units','.bc.gz'),('objects','.o.gz')]):
            rows.append(row)
    return rows


def link_inputs(run, ids=None):
    run=Path(run);blobs=run.parent/'wk-cache/blobs'
    selected=None if ids is None else {str(index) for index in ids}
    counts=dict(linked=0,already_linked=0,missing_blob=0,invalid_blob=0,released_bytes=0)
    for folder in ('units','objects'):
        for path in sorted((run/folder).glob('*.gz')):
            if selected is not None and path.name.split('.',1)[0] not in selected:continue
            body=gzip.decompress(path.read_bytes())
            digest=hashlib.sha256(body).hexdigest()
            blob=blobs/digest[:2]/(digest+'.gz')
            try:cached=gzip.decompress(blob.read_bytes())
            except FileNotFoundError:
                counts['missing_blob']+=1;continue
            except (OSError,EOFError,zlib.error):
                counts['invalid_blob']+=1;continue
            if cached!=body:
                counts['invalid_blob']+=1;continue
            if not path.is_symlink() and path.samefile(blob):
                counts['already_linked']+=1;continue
            original=path.lstat()
            allocated=original.st_blocks*512
            released=allocated if not path.is_symlink() and original.st_nlink==1 else 0
            temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.link')
            try:
                try:
                    os.link(blob, temporary)
                except OSError as error:
                    if error.errno != errno.EXDEV:
                        raise
                    # The node cache and workspace normally differ. Retain
                    # the workspace copy and materialize historical symlinks.
                    if not path.is_symlink():
                        continue
                    temporary.write_bytes(path.read_bytes())
                    released=allocated-temporary.stat().st_blocks*512
                os.replace(temporary,path)
            finally:temporary.unlink(missing_ok=True)
            counts['linked']+=1;counts['released_bytes']+=released
    return counts
