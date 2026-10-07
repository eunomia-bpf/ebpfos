"""Controls for agreeing bad states and unattributed module aliases."""
import importlib.util
from pathlib import Path
import unittest
from file_assembly_frontier import attribution

spec = importlib.util.spec_from_file_location('module_review', Path(__file__).with_name('review-module-store.py'))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ReviewControls(unittest.TestCase):
    def test_matching_wrong_guest_states_do_not_qualify(self):
        text = '\n'.join(f'CASE {arm} {seed} 0 0 0 0 0 0'
                         for arm in range(2) for seed in range(512))
        with self.assertRaisesRegex(ValueError, 'state differs'):
            review.review(text)

    def test_partial_bank_cannot_qualify(self):
        with self.assertRaisesRegex(ValueError, 'case bank'):
            review.review('CASE 0 0 0 0 0 0 0 0')

    def test_alias_without_matching_extent_stays_unattributed(self):
        row = {'function': 'alias', 'source_candidates': [], 'size': 17,
               'decoded_bytes': 17, 'module_asm_alias_target_has_body': True,
               'module_asm_alias_matches_image_extent': False}
        self.assertEqual(attribution(row), 'decoded_unattributed_extent')
        row['module_asm_alias_matches_image_extent'] = True
        self.assertEqual(attribution(row), 'module_alias_with_body')


if __name__ == '__main__':
    unittest.main()
