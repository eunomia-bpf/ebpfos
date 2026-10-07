"""Controls for record boundaries, truncated consumption and complete streams."""
from collections import Counter
import importlib
import unittest

record = importlib.import_module('review-fifo-records')
byte = importlib.import_module('review-kfifo')


def fixture():
    return [f'CASE {mode} {seed} ' + ' '.join(map(str, record.expected(mode, seed, Counter())))
            for mode in range(2) for seed in range(512)]


class RecordReview(unittest.TestCase):
    def test_complete_record_protocol(self):
        result = record.review('\n'.join(fixture()))
        self.assertEqual(result['reported_values_checked'], 51200)
        self.assertEqual(result['coverage']['zero_length_record'], 126)
        self.assertEqual(result['coverage']['truncated_get'], 277)

    def test_zero_length_record_has_header_and_is_consumed(self):
        state = record.expected(0, 0, Counter())
        self.assertEqual(state[2:4], (1, 1))
        self.assertEqual(state[8:10], (2, 1))
        self.assertEqual(state[14:16], (2, 2))
        self.assertEqual(state[41], 1)

    def test_truncated_read_consumes_entire_record(self):
        rows = fixture(); fields = rows[6].split(); fields[6] = '3'; rows[6] = ' '.join(fields)
        with self.assertRaisesRegex(ValueError, 'record state differs'):
            record.review('\n'.join(rows))

    def test_missing_second_header_bank(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            record.review('\n'.join(fixture()[:512]))

    def test_tight_backing_tail_has_only_actual_bytes(self):
        rows = [f'CASE {mode} {seed} ' + ' '.join(map(str, byte.expected(mode, seed, Counter(), 32)))
                for mode in range(2) for seed in range(512)]
        self.assertEqual(byte.review('\n'.join(rows), 32)['backing_bytes'], 32)
        fields = rows[1].split(); fields[-3] = '1'; rows[1] = ' '.join(fields)
        with self.assertRaisesRegex(ValueError, 'FIFO state differs'):
            byte.review('\n'.join(rows), 32)


if __name__ == '__main__':
    unittest.main()
