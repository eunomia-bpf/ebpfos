"""Recoverable paths and stop behaviour after the workspace-full incident."""
import gzip
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.eval.whole_image import link_census, scratch_space


class ScratchTest(unittest.TestCase):
    def test_concurrent_deletion_keeps_du_total_but_permission_errors_refuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(scratch_space.subprocess, 'run', return_value=subprocess.CompletedProcess(
                    ['du'], 1, '4096\t/node\n', "du: cannot access '/node/retired.o': No such file or directory\n")):
                self.assertEqual(scratch_space.allocated(root), 4096)
            with patch.object(scratch_space.subprocess, 'run', return_value=subprocess.CompletedProcess(
                    ['du'], 1, '4096\t/node\n', "du: cannot read directory '/node': Permission denied\n")):
                with self.assertRaises(subprocess.CalledProcessError):
                    scratch_space.allocated(root)

    def test_move_preserves_logical_path_and_recreates_lost_node_backing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'build'
            path.mkdir()
            (path / 'output').write_bytes(b'compiler checkpoint')
            backing = root / 'node'
            scratch_space.place(path, backing)
            self.assertTrue(path.is_symlink())
            self.assertEqual((path / 'output').read_bytes(), b'compiler checkpoint')
            import shutil
            shutil.rmtree(path.resolve())
            scratch_space.place(path, backing)
            self.assertTrue(path.is_dir())
            self.assertFalse((path / 'output').exists())

    def test_scratch_pressure_stops_real_worker_and_retains_infrastructure_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / 'raw'
            raw.mkdir()
            node = root / 'node'
            node.mkdir()
            # Existing allocation leaves no headroom for a new worker. No
            # large allocation is necessary to exercise the observed stop.
            with patch.object(scratch_space, 'ROOT', node), \
                 patch.object(scratch_space, 'CAP_BYTES', 1), \
                 patch.object(scratch_space, 'RESERVE_BYTES', 0), \
                 patch.object(link_census, 'save'):
                code = link_census.execute([sys.executable, '-c', 'import time;time.sleep(30)'], raw, 'probe', {})
            self.assertNotEqual(code, 0)
            receipt = json.loads(gzip.decompress((raw / 'probe-scratch-stop.json.gz').read_bytes()))
            self.assertFalse(receipt['compiler_or_verifier_failure'])


if __name__ == '__main__':
    unittest.main()
