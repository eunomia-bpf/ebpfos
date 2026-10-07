"""Controls for missing cases and matching-but-wrong guest states."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('assembly_review', Path(__file__).with_name('review-assembly-calls.py'))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ReviewControls(unittest.TestCase):
    def test_matching_wrong_states_do_not_establish_correctness(self):
        log = '\n'.join(f'CASE {arm} {seed} {seed}\nSTATE {arm} {seed} ' + ' '.join(['0'] * 40)
                        for arm in range(2) for seed in range(1024))
        with self.assertRaisesRegex(ValueError, 'return/state differs'):
            review.numeric_review(log)

    def test_partial_bank_is_not_a_differential_result(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            review.numeric_review('CASE 0 0 0\nSTATE 0 0 ' + ' '.join(['0'] * 40))


if __name__ == '__main__':
    unittest.main()
