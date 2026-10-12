import gzip
import hashlib
from pathlib import Path
import tempfile
import unittest

from cache_input_links import link_inputs


class InputLinks(unittest.TestCase):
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
            self.assertTrue(path.is_symlink())
            self.assertEqual(gzip.decompress(path.read_bytes()),body)
            self.assertEqual(blob.read_bytes(),cached)
            self.assertEqual(link_inputs(run)['already_linked'],1)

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
