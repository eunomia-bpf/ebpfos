"""Host checks of real bundle downloads and image-size catalog streaming."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile

import pytest

from runtime.cli import main
from runtime.link.components import iter_components


def archive(path, *, corrupt=False, escape=False):
    payload = b'component bundle bytes'
    manifest = dict(paths=dict(library='libcomponent.so'), files={
        'libcomponent.so':dict(size=len(payload),sha256=hashlib.sha256(payload).hexdigest())})
    with tarfile.open(path, 'w:gz') as target:
        for name, data in [('manifest.json',json.dumps(manifest).encode()),
                           ('../escape' if escape else 'libcomponent.so', payload+b'!' if corrupt else payload)]:
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            target.addfile(entry, io.BytesIO(data))


def test_fetch_downloads_and_verifies_local_release(tmp_path):
    source = tmp_path/'release.tar.gz'
    archive(source)
    destination = tmp_path/'bundle'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 0
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 1
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'


@pytest.mark.parametrize('kind',['corrupt','escape'])
def test_fetch_preserves_destination_boundary(tmp_path,kind):
    source = tmp_path/'release.tar.gz'
    archive(source, **{kind:True})
    destination = tmp_path/'bundle'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 1
    assert not destination.exists()
    assert not (tmp_path/'escape').exists()


def test_catalog_streaming_keeps_whole_components(tmp_path):
    rows = [dict(id='one',members=['left','right'],entry_points=['left'],source='x'*90000),
            dict(id='two',members=['third'],entry_points=['third'],source='braces ] } and quote \"')]
    path = tmp_path/'catalog.json.gz'
    path.write_bytes(gzip.compress(json.dumps(dict(image='frozen',components=rows)).encode()))
    assert list(iter_components(path)) == rows
