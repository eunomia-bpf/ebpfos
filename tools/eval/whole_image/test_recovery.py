"""Regression for the observed lost-supervisor pipe and retained-input gap."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tools.eval.whole_image import link_census


class RecoveryTest(unittest.TestCase):
    def test_adopts_output_without_recompiling_or_inventing_exit_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / 'results/run'
            source = root / 'source'
            raw.mkdir(parents=True)
            source.mkdir()
            for name in ['per-function.jsonl.gz', 'summary.json.gz']:
                (source / name).write_bytes(gzip.compress(b'{}\n'))
            retained = raw / 'source-inputs'
            retained.mkdir()
            (retained / 'complete.json.gz').write_bytes(gzip.compress(b'{}'))
            child = subprocess.Popen([sys.executable, '-c',
                'import time;time.sleep(.15);print("original worker output",flush=True)'],
                stdout=subprocess.PIPE)
            child.stdout.close()
            state = root / 'state.json'
            state.write_text(json.dumps(dict(pid=99999999, child_pid=child.pid,
                raw='results/run', source_run=str(source))))
            try:
                with patch.object(link_census, 'ROOT', root), patch.object(link_census, 'STATE', state), \
                     patch.object(link_census, 'retain', return_value=Mock()), \
                     patch.object(link_census, 'entries', return_value={'completed': True}) as entries:
                    self.assertEqual(link_census.recover(Mock()), {'completed': True})
                    entries.assert_called_once()
                self.assertEqual(child.wait(timeout=5), 0)
                recovered = list(raw.glob('source-recovered-*.log.gz'))
                self.assertEqual(len(recovered), 1)
                self.assertEqual(gzip.decompress(recovered[0].read_bytes()),
                                 b'original worker output\n')
                receipt = json.loads(gzip.decompress((raw / 'source-recovery.json.gz').read_bytes()))
                self.assertIn('unavailable', receipt['exit_status'])
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait()

    def test_incomplete_orphan_does_not_start_entry_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'raw').mkdir()
            state = root / 'state.json'
            state.write_text(json.dumps(dict(pid=99999999, child_pid=99999998,
                raw='raw', source_run=str(root / 'missing'))))
            with patch.object(link_census, 'ROOT', root), patch.object(link_census, 'STATE', state), \
                 patch.object(link_census, 'retain', return_value=Mock()), \
                 patch.object(link_census, 'entries') as entries:
                self.assertEqual(link_census.recover(Mock())['returncode'], 2)
                entries.assert_not_called()

    def test_completed_compilation_resumes_loads_before_entry_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw, source = root / 'raw', root / 'source'
            raw.mkdir(); source.mkdir()
            (source / 'compiler-checkpoint.json.gz').write_bytes(gzip.compress(b'{}'))
            state = root / 'state.json'
            state.write_text(json.dumps(dict(pid=99999999, child_pid=99999998,
                raw='raw', source_run=str(source), cache_policy='terminal')))
            args = Mock()
            args.kernel_build = root / 'image'
            args.jobs = 2
            args.guest_jobs = 1
            with patch.object(link_census, 'ROOT', root), patch.object(link_census, 'STATE', state), \
                 patch.object(link_census, 'execute', return_value=0) as execute, \
                 patch.object(link_census, 'entries', return_value={'completed': True}) as entries:
                self.assertEqual(link_census.recover(args), {'completed': True})
                self.assertIn('--resume', execute.call_args.args[0])
                self.assertIn(source, execute.call_args.args[0])
                entries.assert_called_once()
