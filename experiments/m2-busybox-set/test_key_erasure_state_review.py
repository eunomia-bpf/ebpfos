import unittest
from key_erasure_state_review import chacha20, expected_words, review


class ReviewTests(unittest.TestCase):
    def test_zero_key_vector(self):
        block, _ = chacha20(bytes(32))
        self.assertEqual(block.hex(),
            '76b8e0ada0f13d90405d6ae55386bd28bdd219b8a08ded1aa836efcc8b770dc7'
            'da41597c5157488d7724e03fb8d84a376a43b8f41518a11cc387b669b2ee6586')

    @staticmethod
    def rows():
        return [['CASE', str(function), str(seed), '0', '0',
                 *map(str, expected_words(function, seed))]
                for function in range(2) for seed in range(512)]

    def reject_matching_error(self, word):
        rows = self.rows()
        rows[513][5+word] = str(int(rows[513][5+word]) ^ 1)
        log = '\n'.join(' '.join(row) for row in rows)
        with self.assertRaisesRegex(ValueError, 'independent state mismatch'):
            review(log, log)

    def test_matching_wrong_aliased_state(self):
        self.reject_matching_error(2)

    def test_matching_wrong_second_rotated_key(self):
        self.reject_matching_error(24)

    def test_matching_wrong_global_tail(self):
        self.reject_matching_error(36)

    def test_missing_alias_bank(self):
        log = '\n'.join(' '.join(row) for row in self.rows()[:512])
        with self.assertRaisesRegex(ValueError, 'missing alias/separate'):
            review(log, log)


if __name__ == '__main__':
    unittest.main()
