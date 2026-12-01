"""Host checks of real bundle downloads and image-size catalog streaming."""
import gzip
import io
import json
from pathlib import Path
import tarfile

import pytest

from runtime.cli import main
from runtime.link.components import iter_components


def archive(path, *, wrong_size=False, escape=False):
    payload = b'component bundle bytes'
    manifest = dict(paths=dict(library='libcomponent.so'), files={
        'libcomponent.so':dict(size=len(payload))})
    with tarfile.open(path, 'w:gz') as target:
        for name, data in [('manifest.json',json.dumps(manifest).encode()),
                           ('../escape' if escape else 'libcomponent.so', payload+b'!' if wrong_size else payload)]:
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            target.addfile(entry, io.BytesIO(data))


def test_fetch_downloads_local_release(tmp_path):
    source = tmp_path/'release.tar.gz'
    archive(source)
    destination = tmp_path/'bundle'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 0
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'
    assert main(['--bundle',str(destination),'fetch','--url',source.as_uri()]) == 1
    assert (destination/'libcomponent.so').read_bytes() == b'component bundle bytes'


@pytest.mark.parametrize('kind',['wrong_size','escape'])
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


def image_plan(tmp_path):
    plan = tmp_path/'plan'
    plan.mkdir()
    (plan/'object-0_0.o').write_bytes(gzip.compress(b'elf'))
    (plan/'frames-0_0.tsv').write_text('')
    (plan/'shard-000.tsv').write_text('object-0_0.o\tf\tf\tverified\tframes-0_0.tsv\n')
    (plan/'plan.json').write_text(json.dumps(dict(definitions=1, shards=[dict(plan='shard-000.tsv', definitions=1)])))
    bundle = tmp_path/'bundle'
    bundle.mkdir()
    for name in ('native.bzImage', 'rootfs.tar.gz'):
        (bundle/name).write_bytes(b'x')
    (bundle/'manifest.json').write_text(json.dumps(dict(rootfs_format='tar',
        paths=dict(native='native.bzImage', rootfs='rootfs.tar.gz'), files={})))
    return plan, bundle


def test_publish_image_dry_run_checks_the_plan_on_the_host(tmp_path, capsys):
    plan, bundle = image_plan(tmp_path)
    arguments = ['--bundle', str(bundle), 'vm', '--image', 'native', '--publish-image', str(plan), '--dry-run']
    assert main(arguments) == 0
    assert json.loads(capsys.readouterr().out)['members'] == 2
    (plan/'object-0_0.o').unlink()
    assert main(arguments) == 1
