import csv
from pathlib import Path
import tempfile
import unittest

from tools.eval.whole_image.tiers import frozen_source_record, project_frozen_source


class FrozenSourceTiers(unittest.TestCase):
    def test_successful_root_load_does_not_invent_a_body_proof_or_tier(self):
        row = frozen_source_record('root', dict(compiled=True, admitted=False,
            closure_complete=False, own_body_verdict='not_checked', rc=0))
        self.assertEqual(row['root_load_successful'], 1)
        self.assertEqual(row['independent_body_verified'], 0)
        self.assertEqual(row['body_result'], 'body_not_checked')
        self.assertEqual(row['tier'], 'unrecorded')

    def test_callee_proof_does_not_invent_a_root_load(self):
        row = frozen_source_record('callee', dict(compiled=True, admitted=True,
                                                  closure_complete=True))
        self.assertEqual(row['independent_body_verified'], 1)
        self.assertEqual(row['root_load_recorded'], 0)
        self.assertEqual(row['root_load_successful'], '')

    def test_frozen_list_keeps_compiler_rejection_unchecked_and_absent_separate(self):
        rows = {'compiler': dict(compiled=False),
                'rejected': dict(compiled=True, own_body_verdict='rejected'),
                'unchecked': dict(compiled=True, own_body_verdict='not_checked')}
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = project_frozen_source({'old': [*rows, 'absent']}, rows, out)[0]
            self.assertEqual((result['compiler_failed'], result['body_rejected'],
                              result['body_not_checked'], result['absent']), (1, 1, 1, 1))
            with (out/'frozen-source-old.csv').open() as stream:
                saved = list(csv.DictReader(stream))
            missing = next(row for row in saved if row['function'] == 'absent')
            self.assertEqual(missing['compiled'], '')
            self.assertEqual(missing['independent_body_verified'], '')


if __name__ == '__main__':unittest.main()
