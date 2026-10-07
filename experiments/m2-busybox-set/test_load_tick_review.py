"""Reject common-mode counter/deadline/clock corruption in paired evidence."""
import unittest
from load_tick_review import expected, review


def fixture(corrupt=None):
    lines = []
    for selection in range(2):
        for seed in range(512):
            values = [0]*16
            checked, _ = expected(selection, seed)
            for index, value in checked.items():
                values[index] = value
            if corrupt is not None and selection == 0 and seed == 0:
                values[corrupt] ^= 1
            lines.append(f'CASE {selection} {seed} 0 0 '+' '.join(map(str, values)))
    return '\n'.join(lines)


class TickReview(unittest.TestCase):
    def test_complete_source_accounting_and_wrap_counts(self):
        data = fixture()
        result = review(data, data)
        self.assertEqual(result['paired_cases'], 1024)
        for counts in result['due_delta_wrap_counts'].values():
            self.assertEqual(counts['first_due'], 272)
            self.assertEqual(counts['first_nonzero_delta'], 130)
            self.assertEqual(counts['first_negative_delta'], 19)
            self.assertEqual(counts['clock_wrap'], 192)
        self.assertEqual(result['due_delta_wrap_counts']['0']['second_due'], 312)
        self.assertNotIn('second_due', result['due_delta_wrap_counts']['1'])

    def test_common_mode_counter_deadline_clock_guard_and_initial_state(self):
        for index in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
            with self.subTest(index=index):
                data = fixture(index)
                with self.assertRaises(ValueError):
                    review(data, data)

    def test_missing_and_different_records(self):
        data = fixture()
        for other in (data.split('\n', 1)[1], fixture(7)):
            with self.assertRaises(ValueError):
                review(data, other)

    def test_nonzero_untouched_and_shape_are_not_full_state_proofs(self):
        data = fixture()
        for bad in (data.replace('CASE 0 0 0 0', 'CASE 0 0 0 1', 1),
                    data.replace('CASE 0 0 0 0', 'CASE 0 0 0 0 99', 1)):
            with self.assertRaises(ValueError):
                review(bad, bad)


if __name__ == '__main__':
    unittest.main()
