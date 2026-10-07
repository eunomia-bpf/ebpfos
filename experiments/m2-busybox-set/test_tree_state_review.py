"""Reject common-mode fixture/preservation-report corruption."""
import unittest
from tree_state_review import fixture_state, review


def logs(successor, corrupt=None, expanded=False):
    lines = []
    for seed in range(1024 if expanded else 256):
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

    def test_expanded_reports_and_bank_zero_compatibility(self):
        for successor in (False,True):
            data=logs(successor,expanded=True)
            result=review(data,data,successor,expanded=True)
            self.assertEqual(result['paired_cases'],1024)
            self.assertEqual(result['unused_zero_words_per_case'],14)
            self.assertTrue(data.startswith(logs(successor)))

    def test_sibling_and_left_child_fixture_relations(self):
        # These are fixture edges, never expected kernel traversal results.
        left=fixture_state(391,4,True)
        right=fixture_state(647,4,True)
        left_b=fixture_state(775,0,True)
        self.assertEqual((left[5],left[16],left[17],left[22]),(1,4,0,3))
        self.assertEqual((right[5],right[16],right[17],right[22]),(2,0,4,3))
        self.assertEqual((left_b[5],left_b[12],left_b[13],left_b[22]),(3,4,0,2))

    def test_expanded_common_mode_bank_and_flag_corruption(self):
        data=logs(True,expanded=True)
        for index in (5,12,13,16,17,22,24,27):
            state=list(fixture_state(391,0,True));state[index]^=1
            original='STATE 0 391 '+' '.join(f'{v:016x}' for v in fixture_state(391,0,True))
            changed='STATE 0 391 '+' '.join(f'{v:016x}' for v in state)
            bad=data.replace(original,changed)
            with self.assertRaises(ValueError):review(bad,bad,True,expanded=True)


if __name__ == '__main__':
    unittest.main()
