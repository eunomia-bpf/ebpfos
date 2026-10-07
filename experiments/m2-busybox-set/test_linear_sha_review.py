"""Reject changes to optional tails, unmasked offsets and protected bytes."""
from collections import Counter
import importlib
from pathlib import Path
import sys
import unittest

review = importlib.import_module('review-linear-sha')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'p-asm-files'))
import sha256_review


def linear_bank():
    return {(mode, seed): list(review.linear_expected(mode, seed, Counter()))
            for mode in range(2) for seed in range(512)}


def text(bank):
    return '\n'.join('CASE %d %d ' % key + ' '.join(map(str, value))
                     for key, value in sorted(bank.items()))


class OutputReview(unittest.TestCase):
    def test_empty_tails_have_distinct_source_semantics(self):
        result = review.linear_expected(0, 0, Counter())
        self.assertEqual(result[66:74], (0, 2, 0, 0, 0xdeadbeef, 0, 0xa5f03c96, 0xa5f03c96))
        self.assertEqual(review.linear_review(text(linear_bank()))['coverage']['unmasked_record_tail'], 90)

    def test_masking_record_tail_is_rejected(self):
        bank = linear_bank()
        key, index = next((key, index) for key, row in bank.items() for index in (54, 62)
                          if row[index] != 0xdeadbeef and row[index] >= (8 if key[1] & 1 else 16))
        bank[key][index] %= 8 if key[1] & 1 else 16
        with self.assertRaisesRegex(ValueError, 'linear state differs'):
            review.linear_review(text(bank))

    def test_empty_tail_write_is_rejected(self):
        bank = linear_bank(); bank[0, 0][70] = 0
        with self.assertRaisesRegex(ValueError, 'linear state differs'):
            review.linear_review(text(bank))

    def test_tail_guard_change_is_rejected(self):
        bank = linear_bank(); bank[0, 0][56] ^= 1
        with self.assertRaisesRegex(ValueError, 'linear state differs'):
            review.linear_review(text(bank))

    def test_missing_case_is_rejected(self):
        bank = linear_bank(); del bank[1, 511]
        with self.assertRaisesRegex(ValueError, 'case bank'):
            review.linear_review(text(bank))

    def test_sha_source_tail_corruption_is_rejected(self):
        bank = {(mode, seed): [0, 0, *sha256_review.expected_case(seed + mode * 512)]
                for mode in range(2) for seed in range(512)}
        bank[1, 511][-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'SHA state differs'):
            review.sha_review(text(bank), sha256_review)


if __name__ == '__main__':
    unittest.main()
