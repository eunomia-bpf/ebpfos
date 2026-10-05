#!/usr/bin/env python3
"""Host diagnostics for retention of completed compiler evidence."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from run_native_round import compress_completed_logs


class CompletedLogsTest(unittest.TestCase):
    def test_retains_exact_bytes_and_leaves_other_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            data = bytes(range(256)) * 8192
            log = out / '123-codegen.log'
            log.write_bytes(data)
            (out / 'small.log').write_bytes(b'short diagnostic')
            (out / '123.bc').write_bytes(data)
            compress_completed_logs(out)
            self.assertFalse(log.exists())
            self.assertEqual(gzip.decompress(log.with_suffix('.log.gz').read_bytes()), data)
            self.assertEqual((out / 'small.log').read_bytes(), b'short diagnostic')
            self.assertEqual((out / '123.bc').read_bytes(), data)

    def test_failed_compression_preserves_original(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            log = out / '123-codegen.log'
            data = b'raw compiler diagnostic\n' * 65536
            log.write_bytes(data)
            with patch('run_native_round.shutil.copyfileobj', side_effect=OSError('disk full')):
                with self.assertRaises(OSError):
                    compress_completed_logs(out)
            self.assertEqual(log.read_bytes(), data)
            self.assertFalse(log.with_suffix('.log.gz').exists())
            self.assertFalse(log.with_suffix('.log.gz.tmp').exists())


if __name__ == '__main__':
    unittest.main()
