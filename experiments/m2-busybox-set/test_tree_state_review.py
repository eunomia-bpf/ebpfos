"""Reject common-mode fixture/preservation-report corruption."""
import unittest
from tree_state_review import fixture_state, review


def logs(successor, corrupt=None):
    lines = []
    for seed in range(256):
        state = list(fixture_state(seed, 0, successor))
        if seed == 0 and corrupt is not None:
            state[corrupt] ^= 1
        lines += [f'CASE 0 {seed} 0', f'STATE 0 {seed} '+' '.join(f'{word:016x}' for word in state)]
    return '\n'.join(lines)


class TreeReview(unittest.TestCase):
    def test_full_reports_in_each_fixture_mode(self):
        for successor in (False, True):
            data = logs(successor)
            result = review(data, data, successor)
            self.assertEqual(result['paired_cases'], 256)
            self.assertEqual(result['logical_result_counts'], {'0': 256})
            self.assertIn('Not an independent traversal oracle', result['scope'])

    def test_common_mode_graph_flags_and_unused_word_corruption(self):
        for index in (0, 1, 3, 4, 5, 8, 14, 18, 22, 24, 27, 6, 7, 28, 39):
            with self.subTest(index=index):
                data = logs(True, index)
                with self.assertRaises(ValueError):
                    review(data, data, True)

    def test_result_identity_and_observation_must_agree(self):
        data = logs(True)
        for bad in (data.replace('CASE 0 0 0', 'CASE 0 0 5'),
                    data.replace('CASE 0 0 0', 'CASE 0 0 1')):
            with self.assertRaises(ValueError):
                review(bad, bad, True)

    def test_missing_and_different_rows_fail(self):
        data = logs(True)
        for bad in (data.split('\n', 1)[1], logs(True, 24)):
            with self.assertRaises(ValueError):
                review(data, bad, True)


if __name__ == '__main__':
    unittest.main()
