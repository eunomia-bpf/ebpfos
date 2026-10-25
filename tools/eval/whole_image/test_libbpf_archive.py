"""The refreshed L1 loader must transport pre-load field authority."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import run


class Library(unittest.TestCase):
    def test_stock_uses_canonical_library(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(run, 'KERNEL_BUILD', None):
            self.assertEqual(run.libbpf_archive(), (run.CANONICAL/'libbpf-current-cc0b.a').resolve())

    def test_l1_uses_committed_source_library(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory)/'image'
            archive = Path(directory)/'source/tools/lib/bpf/libbpf.a'
            archive.parent.mkdir(parents=True)
            archive.write_bytes(b'L1 field-access transport')
            with patch.dict(os.environ, {}, clear=True), patch.object(run, 'KERNEL_BUILD', image):
                self.assertEqual(run.libbpf_archive().read_bytes(), b'L1 field-access transport')

    def test_missing_l1_library_cannot_fall_back_to_stock(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {}, clear=True), patch.object(run, 'KERNEL_BUILD', Path(directory)/'image'):
                with self.assertRaises(FileNotFoundError):
                    run.libbpf_archive().read_bytes()

    def test_explicit_archive_remains_available(self):
        with patch.dict(os.environ, {'EBPFOS_LIBBPF_ARCHIVE': '/explicit/libbpf.a'}, clear=True):
            with patch.object(run, 'KERNEL_BUILD', Path('/image')):
                self.assertEqual(run.libbpf_archive(), Path('/explicit/libbpf.a'))


if __name__ == '__main__':
    unittest.main()
