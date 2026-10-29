import gzip
import json
import shutil

from cache import Cache
from tools.eval.whole_image.durable_inputs import completed_rows, retain_blob


def test_reused_input_survives_cache_removal_and_preserves_old_target(tmp_path):
    cache = Cache(tmp_path/'cache', tmp_path/'origin')
    try:
        body = b'actual retained compiler IR'
        identity = cache.blob(body)
        target = tmp_path/'run/units/7.bc.gz'
        target.parent.mkdir(parents=True)
        old = tmp_path/'old.gz'
        old.write_bytes(gzip.compress(b'old input'))
        target.symlink_to(old)
        retain_blob(cache, identity, target, body)
        shutil.rmtree(cache.root/'blobs')
        assert gzip.decompress(target.read_bytes()) == body
        assert gzip.decompress(old.read_bytes()) == b'old input'
        assert not target.is_symlink()
    finally:
        cache.close()


def test_resume_rebuilds_missing_products_but_keeps_failures_and_complete_rows(tmp_path):
    (tmp_path/'rows').mkdir()
    for index, compiled in [(1, True), (2, True), (3, False)]:
        (tmp_path/'rows'/f'{index}.json.gz').write_bytes(gzip.compress(json.dumps(
            dict(id=index, compiled=compiled)).encode()))
    for folder, suffix in [('units', '.bc.gz'), ('objects', '.o.gz')]:
        (tmp_path/folder).mkdir()
        (tmp_path/folder/('1'+suffix)).write_bytes(gzip.compress(b'actual product'))
        (tmp_path/folder/('2'+suffix)).symlink_to(tmp_path/'evicted')
    retained, lost = completed_rows(tmp_path)
    assert sorted(retained) == [1, 3]
    assert lost == [2]
