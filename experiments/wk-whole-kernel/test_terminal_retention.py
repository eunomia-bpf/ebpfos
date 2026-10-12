import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import terminal_retention as retention


class TerminalRetention(unittest.TestCase):
    def fixture(self, root):
        run = root/'run'
        for folder, suffix in [('units', '.bc.gz'), ('objects', '.o.gz')]:
            for index in [1, 2]:
                body = (folder+str(index)).encode()
                path = run/folder/(str(index)+suffix); path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(gzip.compress(body))
                digest = hashlib.sha256(body).hexdigest()
                blob = root/'wk-cache/blobs'/digest[:2]/(digest+'.gz')
                blob.parent.mkdir(parents=True, exist_ok=True); blob.write_bytes(gzip.compress(body))
        (run/'rows').mkdir()
        (run/'rows/1.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=1, compiled=True)).encode()))
        return run

    def test_publishes_before_sharing_and_before_unused_raw_retirement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'; phases = []
            def publish(_, selected, outcome=None):
                self.assertTrue(raw.exists()); self.assertEqual(selected['ids'], [1])
                phases.append(outcome is not None)
                self.assertEqual((run/'units/1.bc.gz').is_symlink(), outcome is not None)
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'publish', side_effect=publish):
                outcome = retention.share(run, raw)
            self.assertEqual(phases, [False, True]); self.assertFalse(raw.exists())
            self.assertEqual(outcome['linked'], 2); self.assertEqual(outcome['decoded_readbacks'], 2)
            self.assertFalse((run/'units/2.bc.gz').is_symlink())

    def test_failed_inventory_push_prevents_sharing_and_preserves_raw(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            with patch.object(retention, 'publish', side_effect=RuntimeError('push failed')):
                with self.assertRaisesRegex(RuntimeError, 'push failed'): retention.share(run, raw)
            self.assertTrue((raw/'selection.json.gz').exists())
            self.assertFalse((run/'units/1.bc.gz').is_symlink())

    def test_failed_outcome_push_retains_saved_operation_and_verified_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'publish', side_effect=[None, RuntimeError('outcome failed')]):
                with self.assertRaisesRegex(RuntimeError, 'outcome failed'): retention.share(run, raw)
            operation = json.loads(gzip.decompress((raw/'operation.json.gz').read_bytes()))
            self.assertEqual(operation['linked'], 2)
            self.assertEqual(json.loads(gzip.decompress((raw/'outcome.json.gz').read_bytes()))['decoded_readbacks'], 2)
            self.assertEqual(gzip.decompress((run/'units/1.bc.gz').read_bytes()), b'units1')

    def test_missing_blob_keeps_original_and_reports_only_verified_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            digest = hashlib.sha256(b'units1').hexdigest()
            (root/'wk-cache/blobs'/digest[:2]/(digest+'.gz')).unlink()
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'publish'):
                outcome = retention.share(run, raw)
            self.assertEqual(outcome['missing_blob'], 1); self.assertEqual(outcome['decoded_readbacks'], 1)
            self.assertFalse((run/'units/1.bc.gz').is_symlink())
            self.assertEqual(gzip.decompress((run/'units/1.bc.gz').read_bytes()), b'units1')

    def test_full_checkpoint_sharing_during_publication_preserves_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            def publish(_, selected, outcome=None):
                if outcome is None:
                    retention.link_inputs(run, selected['ids'])
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'publish', side_effect=publish):
                outcome = retention.share(run, raw)
            self.assertEqual(outcome['linked'], 0); self.assertEqual(outcome['already_linked'], 2)
            self.assertEqual(outcome['decoded_readbacks'], 2)
            self.assertEqual(gzip.decompress((run/'objects/1.o.gz').read_bytes()), b'objects1')


if __name__ == '__main__':
    unittest.main()
