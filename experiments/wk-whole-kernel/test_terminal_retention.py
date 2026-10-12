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

    def publisher(self, root, run):
        with patch.object(retention, 'last_publication', return_value=100):
            return retention.PhasePublisher(run)

    def test_collection_shares_validated_bytes_without_git_or_raw_deletion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'commit_publication') as commit:
                outcome = retention.share(run, raw)
            commit.assert_not_called()
            self.assertTrue((raw/'selection.json.gz').exists())
            self.assertTrue((raw/'operation.json.gz').exists())
            self.assertTrue((raw/'outcome.json.gz').exists())
            self.assertEqual(outcome['linked'], 2); self.assertEqual(outcome['decoded_readbacks'], 2)
            self.assertEqual(gzip.decompress((run/'units/1.bc.gz').read_bytes()), b'units1')
            self.assertFalse((run/'units/2.bc.gz').is_symlink())

    def test_two_collections_one_phase_commit_with_fifteen_minute_cooldown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root)
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'commit_publication') as commit:
                publisher = self.publisher(root, run); publisher.collect()
                (run/'rows/2.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=2, compiled=True)).encode()))
                publisher.collect(); raw = publisher.active
                self.assertEqual(len(list((raw/'steps').iterdir())), 2)
                self.assertFalse(publisher.flush(now=999)); commit.assert_not_called()
                self.assertTrue(publisher.flush(now=1000)); commit.assert_called_once()
                self.assertFalse(raw.exists())
                extract = (root/'docs/history/wk-runs'/(raw.name+'.csv')).read_text()
                self.assertIn('total,steps,2,', extract); self.assertIn('total,unique_inputs,4,', extract)
                self.assertEqual(len(commit.call_args.args[0]), 2)
                self.assertLess(len(extract.encode()), 1_000_000)
                # A further phase cannot publish during the next fifteen minutes.
                pending = root/'results/wk-input-retention-phase-next'; pending.mkdir()
                publisher.pending.append(pending)
                self.assertFalse(publisher.flush(now=1899)); commit.assert_called_once()

    def test_failed_push_retains_entire_phase_and_cooldown_does_not_advance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root)
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'commit_publication', side_effect=RuntimeError('push failed')):
                publisher = self.publisher(root, run); publisher.collect(); raw = publisher.active
                with self.assertRaisesRegex(RuntimeError, 'push failed'): publisher.flush(now=1000)
                self.assertTrue(raw.exists()); self.assertEqual(publisher.last, 100)
                self.assertTrue((raw/'steps/000000/operation.json.gz').exists())
                self.assertEqual(gzip.decompress((run/'units/1.bc.gz').read_bytes()), b'units1')

    def test_restart_recovers_pending_readbacks_and_does_not_commit_early(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root)
            with patch.object(retention, 'ROOT', root), patch.object(retention, 'commit_publication') as commit:
                publisher = self.publisher(root, run); publisher.collect(); raw = publisher.active
                restarted = self.publisher(root, run)
                self.assertEqual(restarted.active, raw)
                self.assertFalse(restarted.flush(now=999)); commit.assert_not_called()
                self.assertTrue(restarted.flush(now=1000)); commit.assert_called_once()

    def test_persisted_completion_time_extends_git_timestamp_cooldown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); marker = root/'.build/wk-whole-kernel/retention-publication-time.json'
            marker.parent.mkdir(parents=True); marker.write_text(json.dumps(dict(completed_at=110)))
            with patch.object(retention, 'ROOT', root), patch.object(retention.subprocess, 'run') as git:
                git.return_value.stdout = '100\n'
                self.assertEqual(retention.last_publication(), 110)

    def test_missing_blob_keeps_original_and_reports_only_verified_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            digest = hashlib.sha256(b'units1').hexdigest()
            (root/'wk-cache/blobs'/digest[:2]/(digest+'.gz')).unlink()
            with patch.object(retention, 'ROOT', root): outcome = retention.share(run, raw)
            self.assertEqual(outcome['missing_blob'], 1); self.assertEqual(outcome['decoded_readbacks'], 1)
            self.assertFalse((run/'units/1.bc.gz').is_symlink())
            self.assertEqual(gzip.decompress((run/'units/1.bc.gz').read_bytes()), b'units1')

    def test_already_committed_phase_retries_push_without_another_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); path = root/'phase.md'; path.write_bytes(b'published')
            commands = []
            def command(argv, **kwargs):
                commands.append(argv)
                return type('Result', (), dict(returncode=0, stdout='', stderr=''))()
            with patch.object(retention, 'ROOT', root), patch.object(retention.subprocess, 'run', side_effect=command), patch.object(retention.subprocess, 'check_output', return_value=b'published'):
                retention.commit_publication(['phase.md'])
            self.assertFalse(any(cmd[1] == 'commit' for cmd in commands))
            self.assertEqual(sum(cmd[1] == 'push' for cmd in commands), 1)

    def test_helper_failure_retains_selection_without_claiming_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.fixture(root); raw = root/'readback'
            with patch.object(retention, 'link_inputs', side_effect=RuntimeError('read failed')):
                with self.assertRaisesRegex(RuntimeError, 'read failed'): retention.share(run, raw)
            self.assertTrue((raw/'selection.json.gz').exists())
            self.assertFalse((raw/'outcome.json.gz').exists())


if __name__ == '__main__':
    unittest.main()
