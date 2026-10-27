"""Missing tier records and missing entry measurements cannot become proofs."""
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from tools.eval.whole_image.tiers import project, tier


class TiersTest(unittest.TestCase):
    def test_absent_or_invalid_scope_stays_unrecorded(self):
        for value in [None, 'A', ['G']]:
            self.assertEqual(tier(dict(verifier_scope_options=value)), 'unrecorded')
        self.assertEqual(tier(dict(verifier_scope_options=[])), 'no_scope_options')
        self.assertEqual(tier(dict(verifier_scope_options=['B', 'A', 'B'])), 'A+B')

    def test_partial_options_survive_projection_without_changing_complete_groups(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp/ebpfos-p') as directory:
            root=Path(directory);source=root/'source.gz';frozen=root/'frozen.gz'
            rows=[dict(function='partial', compiled=True, admitted=True,
                       verifier_scope_options=None, verifier_tier_complete=False,
                       scope_preparation_options=['C'], scope_context_options=['D'],
                       scope_argument_options=['A', 'B']),
                  dict(function='unknown', compiled=True, admitted=False)]
            source.write_bytes(gzip.compress(''.join(json.dumps(row)+'\n' for row in rows).encode(),mtime=0))
            frozen.write_bytes(gzip.compress(json.dumps(dict(old=['partial', 'unknown', 'missing'])).encode(),mtime=0))
            summary=project(source,None,root/'out',frozen)
            self.assertEqual(set(summary['groups']), {'unrecorded'})
            self.assertEqual(summary['groups']['unrecorded']['functions'], 2)
            with (root/'out/functions-01.csv').open() as stream:
                projected=list(csv.DictReader(stream))
            self.assertEqual(projected[0]['tier'], 'unrecorded')
            self.assertEqual(projected[0]['recorded_scope_options'], 'A+B+C+D')
            self.assertEqual(projected[0]['scope_record_complete'], '0')
            self.assertEqual(projected[1]['recorded_scope_options'], 'unrecorded')
            self.assertEqual(projected[1]['scope_record_complete'], '')
            with (root/'out/frozen-source-old.csv').open() as stream:
                frozen_rows=list(csv.DictReader(stream))
            self.assertEqual(frozen_rows[0]['recorded_scope_options'], 'A+B+C+D')
            self.assertEqual(frozen_rows[0]['scope_record_complete'], '0')
            self.assertEqual(frozen_rows[2]['recorded_scope_options'], 'unrecorded')
            self.assertEqual(frozen_rows[2]['present_in_census'], '0')

    def test_source_admission_is_separate_from_checked_entry_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.gz';entries=root/'entries.gz'
            rows=[dict(function='historical', compiled=True, admitted=True, closure_complete=False),
                  dict(function='scoped', compiled=True, admitted=True, closure_complete=True,
                       verifier_scope_options=['A']),
                  dict(function='base', compiled=False, admitted=False, verifier_scope_options=[])]
            source.write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in rows).encode()))
            entries.write_bytes(gzip.compress((json.dumps(dict(function='historical', linked=True))+'\n').encode()))
            result=project(source, entries, root/'out')
            self.assertEqual(result['groups']['A']['verified_linked'], 0)
            self.assertEqual(result['groups']['unrecorded']['verified_linked'], 1)
            self.assertEqual(result['groups']['no_scope_options']['compiled'], 0)
            frozen=root/'frozen.gz'
            frozen.write_bytes(gzip.compress(json.dumps(dict(old=['historical','scoped'],new=['historical'])).encode()))
            project(source,entries,root/'frozen-report',frozen)
            with (root/'frozen-report/frozen.csv').open()as stream:
                cohorts=list(csv.DictReader(stream))
            self.assertEqual(cohorts[0]['lost_bindings'],'1')
            self.assertEqual(cohorts[1]['retained_bindings'],'1')
            with (root/'out/functions-01.csv').open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 3)
            missing=project(source, None, root/'unmeasured')
            self.assertFalse(missing['entries_supplied'])


if __name__ == '__main__':
    unittest.main()
