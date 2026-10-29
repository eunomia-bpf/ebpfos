import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from cache_input_links import link_inputs, terminal_rows


class InputLinks(unittest.TestCase):
    def test_terminal_selection_leaves_unfinished_outputs_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'run'
            for index in range(1,7):
                for folder,suffix in [('units','.bc.gz'),('objects','.o.gz')]:
                    path=run/folder/(str(index)+suffix);path.parent.mkdir(parents=True,exist_ok=True)
                    body=(folder+str(index)).encode();path.write_bytes(gzip.compress(body))
                    digest=hashlib.sha256(body).hexdigest()
                    blob=root/'wk-cache/blobs'/digest[:2]/(digest+'.gz');blob.parent.mkdir(parents=True,exist_ok=True)
                    blob.write_bytes(gzip.compress(body))
            rows=run/'rows';rows.mkdir()
            (rows/'1.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=1,compiled=True)).encode()))
            # No terminal row (2), incomplete gzip row (3), failed compile (4),
            # wrong ID (5), or missing paired object (6) can authorize linking.
            (rows/'3.json.gz').write_bytes(gzip.compress(b'{')[:-4])
            (rows/'4.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=4,compiled=False)).encode()))
            (rows/'5.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=7,compiled=True)).encode()))
            (rows/'6.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=6,compiled=True)).encode()))
            (run/'objects/6.o.gz').unlink()
            selected=terminal_rows(run)
            self.assertEqual([r['id'] for r in selected],[1])
            result=link_inputs(run,[r['id'] for r in selected])
            self.assertEqual(result['linked'],2)
            for folder in ('units','objects'):
                for path in (run/folder).iterdir():
                    self.assertFalse(path.is_symlink())
                    self.assertEqual(path.stat().st_nlink>1,path.name.startswith('1.'))

    def test_different_gzip_wrappers_preserve_bytes_and_existing_open_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'run';path=run/'units/1.bc.gz';path.parent.mkdir(parents=True)
            body=b'actual derived input'*100;original=gzip.compress(body,mtime=123)
            path.write_bytes(original);digest=hashlib.sha256(body).hexdigest()
            blob=root/'wk-cache/blobs'/digest[:2]/(digest+'.gz');blob.parent.mkdir(parents=True)
            cached=gzip.compress(body,mtime=0);blob.write_bytes(cached)
            with path.open('rb') as opened:
                result=link_inputs(run)
                self.assertEqual(opened.read(),original)
            self.assertEqual(result['linked'],1)
            self.assertFalse(path.is_symlink())
            self.assertEqual(gzip.decompress(path.read_bytes()),body)
            self.assertEqual(blob.read_bytes(),cached)
            blob.unlink()
            self.assertEqual(gzip.decompress(path.read_bytes()),body)

    def test_missing_and_invalid_blobs_preserve_original_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'run';folder=run/'objects';folder.mkdir(parents=True)
            for number,body in enumerate((b'missing',b'wrong content',b'bad gzip')):
                path=folder/(str(number)+'.o.gz');path.write_bytes(gzip.compress(body))
                if number:
                    digest=hashlib.sha256(body).hexdigest();blob=root/'wk-cache/blobs'/digest[:2]/(digest+'.gz');blob.parent.mkdir(parents=True,exist_ok=True)
                    blob.write_bytes(gzip.compress(b'different') if number==1 else b'broken gzip')
            result=link_inputs(run)
            self.assertEqual(result['missing_blob'],1);self.assertEqual(result['invalid_blob'],2)
            self.assertEqual(result['linked'],0)
            self.assertTrue(all(not p.is_symlink() for p in folder.iterdir()))
