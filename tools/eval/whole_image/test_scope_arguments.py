import unittest
from tools.eval.whole_image.scope_arguments import summarize


class ScopeArgumentsTest(unittest.TestCase):
    def test_partial_scan_and_equal_count_name_swap_refuse(self):
        originals = [dict(id=1, function='first', compiled=True), dict(id=2, function='second', compiled=True)]
        for scans in [[dict(id='1', function='first', status='inspected')],
                      [dict(id='1', function='first', status='inspected'), dict(id='2', function='other', status='inspected')],
                      [dict(id='1', function='first', status='inspected')]*2]:
            with self.assertRaises(ValueError):
                summarize(originals, scans)

    def test_unsupported_and_uncompiled_remain_distinct(self):
        originals = [dict(id=1, function='candidate', compiled=True), dict(id=2, function='unsupported', compiled=True),
                     dict(id=3, function='not_compiled', compiled=False)]
        scans = [dict(id='1', function='candidate', status='inspected', A_candidates=3, B_candidates=1),
                 dict(id='2', function='unsupported', status='physical_signature_mismatch')]
        counts = summarize(originals, scans)
        self.assertEqual((counts['originals'], counts['compiled'], counts['A_candidate_functions'], counts['B_candidate_functions']), (3, 2, 1, 1))
        self.assertEqual(counts['statuses']['physical_signature_mismatch'], 1)
        self.assertFalse(counts['admission_gain_measured'])
        self.assertFalse(counts['default_pipeline_changed'])


if __name__ == '__main__':
    unittest.main()
