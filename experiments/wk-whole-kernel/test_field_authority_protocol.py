#!/usr/bin/env python3
"""Changed write permissions cannot reuse a previous verifier verdict."""
import gzip
from pathlib import Path
import tempfile
import unittest
import run
from cache import verdict_key


class AuthorityProtocol(unittest.TestCase):
    def test_absent_table_keeps_stock_protocol(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(run.load_protocol(Path(folder)), dict(
                verifier_log_level=2, section_layout='ordinary BPF sections',
                guest_sysfs='mounted before loading'))

    def test_sysfs_setup_cannot_reuse_unmounted_guest_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            mounted = run.load_protocol(Path(folder))
            previous = dict(mounted)
            previous.pop('guest_sysfs')
            self.assertNotEqual(
                verdict_key(b'unchanged ELF', 'image', 'btf', 'loader', previous),
                verdict_key(b'unchanged ELF', 'image', 'btf', 'loader', mounted))

    def test_field_and_writer_changes_invalidate_verdict(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            keys = []
            for row in (b'writer\t12\t8\t8\n', b'writer\t12\t0\t8\n', b'other\t12\t8\t8\n'):
                (root/'field-authority.tsv.gz').write_bytes(gzip.compress(row))
                keys.append(verdict_key(b'unchanged instructions', 'image', 'btf', 'loader', run.load_protocol(root)))
            self.assertEqual(len(set(keys)), 3)

    def test_compression_does_not_change_authority(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            table = b'writer\t12\t8\t8\n'
            protocols = []
            for stamp in (0, 1):
                (root/'field-authority.tsv.gz').write_bytes(gzip.compress(table, mtime=stamp))
                protocols.append(run.load_protocol(root))
            self.assertEqual(*protocols)


if __name__ == '__main__':
    unittest.main()
