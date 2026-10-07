"""Control common-mode folding/export corruption in paired reports."""
import unittest
from load_tick_review import MASK, expected, export_values, power, review


def fixture(corrupt=None):
    lines = []
    for selection in range(2):
        for seed in range(512):
            values = [0]*24
            # Include wrap-sensitive averages; their absolute values are not
            # established by this reporter's relational export checks.
            values[:3] = [seed*2048, MASK if seed & 32 else 0, 1 << 60]
            checked, _ = expected(selection, seed, exports=True)
            checked.update(export_values(seed, checked[5], values[:3]))
            for index, value in checked.items():
                values[index] = value
            if corrupt is not None and selection == 0 and seed == 0:
                values[corrupt] ^= 1
            lines.append(f'CASE {selection} {seed} 0 0 '+' '.join(map(str, values)))
    return '\n'.join(lines)


class ExportReview(unittest.TestCase):
    def test_complete_shape_and_coverage(self):
        data = fixture()
        result = review(data, data, exports=True)
        self.assertEqual(result['independently_checked_words_per_case'], 20)
        self.assertEqual(result['distinct_defined_shifts'], 64)
        self.assertEqual(result['distinct_repetition_values'], 44)
        for counts in result['due_delta_wrap_counts'].values():
            self.assertEqual(counts['first_fold_nonzero'], 488)
            self.assertEqual(counts['second_fold_nonzero'], 480)
            self.assertEqual(counts['power_32_iterations'], 8)

    def test_common_mode_folds_exports_and_power_return(self):
        for index in (16, 17, 18, 19, 20, 21, 22, 23):
            with self.subTest(index=index):
                data = fixture(index)
                with self.assertRaises(ValueError):
                    review(data, data, exports=True)

    def test_export_overflow_and_defined_shift(self):
        # Offset addition wraps before the defined shift; all-one plus one
        # becomes zero, while one shifted to bit 63 remains unsigned.
        self.assertEqual(export_values(256, 0, [1, 0, 2])[16], 0)
        self.assertEqual(export_values(511, 0, [2, 0, 0])[16], 1 << 63)

    def test_power_zero_and_word_overflow(self):
        self.assertEqual(power(1884, 0), 2048)
        self.assertEqual(power(1884, 1), 1884)
        self.assertEqual(power(1884, 2), (1884*1884+1024)//2048)
        # Unbounded Python arithmetic without source word wrapping disagrees.
        self.assertEqual(power(MASK, 1), (MASK*2048+1024 & MASK) >> 11)
        self.assertNotEqual(power(MASK, 1), MASK)

    def test_truncated_or_untouched_reports_fail(self):
        data = fixture()
        for bad in (data.replace('CASE 0 0 0 0', 'CASE 0 0 0 1', 1),
                    data.replace('CASE 0 0 0 0', 'CASE 0 0 0 0 99', 1)):
            with self.assertRaises(ValueError):
                review(bad, bad, exports=True)


if __name__ == '__main__':
    unittest.main()
