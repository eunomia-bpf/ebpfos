"""Controls that catch incomplete banks and agreeing incorrect FIFO state."""
from collections import Counter
import importlib
import unittest

module = importlib.import_module('review-kfifo')


def stream():
    counts = Counter()
    return '\n'.join(f'CASE {mode} {seed} ' + ' '.join(map(str, module.expected(mode, seed, counts)))
                     for mode in range(2) for seed in range(512))


class FifoReview(unittest.TestCase):
    def test_complete_three_stage_states(self):
        result = module.review(stream())
        self.assertEqual(result['reported_values_checked'], 51200)
        self.assertEqual(result['coverage']['wrapped_put'], 338)
        self.assertEqual(result['coverage']['wrapped_get'], 680)

    def test_missing_capacity_bank(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            module.review('\n'.join(stream().splitlines()[:512]))

    def test_wrong_backing_tail(self):
        rows = stream().splitlines()
        values = rows[513].split()
        values[-3] = str(int(values[-3]) ^ 0x80)
        rows[513] = ' '.join(values)
        with self.assertRaisesRegex(ValueError, 'FIFO state differs'):
            module.review('\n'.join(rows))

    def test_wrong_constructor_borrow_identity(self):
        rows = stream().splitlines()
        values = rows[16].split()
        values[5 + 26] = '0'
        rows[16] = ' '.join(values)
        with self.assertRaisesRegex(ValueError, 'FIFO state differs'):
            module.review('\n'.join(rows))


if __name__ == '__main__':
    unittest.main()
