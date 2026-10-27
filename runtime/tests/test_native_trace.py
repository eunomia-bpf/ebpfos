"""Streaming retains exact aliases, duplicate counts and incomplete-input errors."""
import gzip
from itertools import repeat
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.measure.native_trace import body_entries, body_counts, buffer_counts


class NativeTrace(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir='/var/tmp')
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / 'trace.gz'

    def write(self, data):
        self.path.write_bytes(gzip.compress(data))

    def test_exact_aliases_and_duplicate_counts(self):
        self.write(b'# task: alias_one <- ignored\nno event\n'
                   b'task: alias_one <- caller\ntask: alias_one_suffix <- caller\n'
                   b'task: alias_two <- caller\ntask: alias_one <- caller\n')
        aliases = {'alias_one': 'first', 'alias_two': 'second'}
        self.assertEqual(list(body_entries(self.path, aliases)), ['first', 'second', 'first'])
        self.assertEqual(body_counts(self.path, aliases), (3, {'first', 'second'}))

    def test_concatenated_gzip_members_and_final_unterminated_line(self):
        self.path.write_bytes(gzip.compress(b'task: a <- caller\r\n') +
                              gzip.compress(b'task: b <- caller'))
        self.assertEqual(list(body_entries(self.path, {'a': 'one', 'b': 'two'})), ['one', 'two'])

    def test_iteration_does_not_bulk_read(self):
        class Lines:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def __iter__(self):
                return repeat('task: a <- caller\n', 100_000)
            def read(self, *args):
                raise AssertionError('bulk read')
        with patch('runtime.measure.native_trace.gzip.open', return_value=Lines()) as opened:
            self.assertEqual(body_counts(self.path, {'a': 'one'}), (100_000, {'one'}))
            opened.assert_called_once_with(self.path, 'rt', encoding='utf-8')

    def test_invalid_utf8_is_not_silently_dropped(self):
        self.write(b'task: a <- caller\n\xff\n')
        with self.assertRaises(UnicodeDecodeError):
            body_counts(self.path, {'a': 'one'})

    def test_corrupt_or_truncated_gzip_is_not_partial_success(self):
        valid = gzip.compress(b'task: a <- caller\n')
        for data in [valid[:-4], valid[:-8] + bytes([valid[-8] ^ 1]) + valid[-7:]]:
            with self.subTest(data=data):
                self.path.write_bytes(data)
                with self.assertRaises((EOFError, gzip.BadGzipFile)):
                    body_counts(self.path, {'a': 'one'})

    def test_every_appended_buffer_header_is_retained(self):
        self.write(b'# entries-in-buffer/entries-written: 10/12\n'
                   b'task: a <- caller\n'
                   b'# entries-in-buffer/entries-written: 3/3\n')
        self.assertEqual(list(buffer_counts(self.path)), [(10, 12), (3, 3)])


if __name__ == '__main__':
    unittest.main()
