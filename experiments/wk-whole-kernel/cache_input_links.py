"""Reuse existing compressed CAS inputs after joined compilation publication."""
import gzip
import hashlib
import os
from pathlib import Path
import uuid
import zlib


def link_inputs(run):
    run=Path(run);blobs=run.parent/'wk-cache/blobs'
    counts=dict(linked=0,already_linked=0,missing_blob=0,invalid_blob=0,released_bytes=0)
    for folder in ('units','objects'):
        for path in sorted((run/folder).glob('*.gz')):
            if path.is_symlink():
                counts['already_linked']+=1;continue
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
            allocated=path.stat().st_blocks*512
            temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.link')
            try:
                temporary.symlink_to(blob.resolve())
                os.replace(temporary,path)
            finally:temporary.unlink(missing_ok=True)
            counts['linked']+=1;counts['released_bytes']+=allocated-path.lstat().st_blocks*512
    return counts
