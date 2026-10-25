"""Keep partial source checks distinct from complete stable-fix admission."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from tools.eval.stable_compatibility import join_study, refresh_whole_fixes


class WholeFixJoin(unittest.TestCase):
    def fixture(self, root):
        study=root/'results.csv';raw=root/'raw';(raw/'fix').mkdir(parents=True)
        row=dict(commit='fix',functions='getter;sibling',direct_admitted='1',effects_allowed='0')
        with study.open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=list(row));writer.writeheader();writer.writerow(row)
        (raw/'fix/comparison.json').write_text(json.dumps(dict(required_functions=['getter','sibling'])))
        result=dict(commit='fix',required_functions=2,source_pairs=1,missing_pairs=1,
            unresolved_functions=0,incompatible_functions=0,complete=0,batch_allowed=0,empty_function_list=0)
        return study,raw,result

    def test_one_admitted_getter_does_not_promote_its_incomplete_fix(self):
        with tempfile.TemporaryDirectory()as directory:
            study,raw,result=self.fixture(Path(directory));join_study(study,[result],raw)
            with study.open()as stream:row=next(csv.DictReader(stream))
            self.assertEqual(row['direct_admitted'],'1')
            self.assertEqual(row['whole_fix_effects_complete'],'0')
            self.assertEqual(row['whole_fix_effects_allowed'],'0')
            self.assertEqual(row['whole_fix_missing_pairs'],'1')

    def test_new_sibling_verdict_refreshes_stale_whole_fix_flags(self):
        rows=[dict(commit='fix',functions='getter;sibling',whole_fix_effects_complete='0',whole_fix_effects_allowed='0')]
        pairs=[dict(commit='fix',function=name,allowed=1,old_complete=1,new_complete=1,reason='source_effects_equal')for name in ['getter','sibling']]
        refresh_whole_fixes(rows,pairs,'new-reader-results')
        self.assertEqual(rows[0]['whole_fix_effects_complete'],1)
        self.assertEqual(rows[0]['whole_fix_effects_allowed'],1)
        pairs[1].update(allowed=0,new_complete=0,reason='unresolved_source_effects')
        refresh_whole_fixes(rows,pairs,'next-reader-results')
        self.assertEqual(rows[0]['whole_fix_effects_complete'],0)
        self.assertEqual(rows[0]['whole_fix_effects_allowed'],0)
        self.assertEqual(rows[0]['whole_fix_unresolved_functions'],1)

    def test_removed_sibling_in_a_stale_footprint_is_not_silently_ignored(self):
        rows=[dict(commit='fix',functions='getter')]
        pairs=[dict(commit='fix',function=name,allowed=1,old_complete=1,new_complete=1,reason='source_effects_equal')for name in ['getter','sibling']]
        with self.assertRaisesRegex(ValueError,'changed-function list'):
            refresh_whole_fixes(rows,pairs,'results')

    def test_missing_sibling_and_empty_fix_never_pass(self):
        rows=[dict(commit='fix',functions='getter;sibling'),dict(commit='empty',functions='')]
        pairs=[dict(commit='fix',function='getter',allowed=1,old_complete=1,new_complete=1,reason='source_effects_equal')]
        refresh_whole_fixes(rows,pairs,'results')
        self.assertEqual(rows[0]['whole_fix_missing_pairs'],1)
        self.assertEqual([row['whole_fix_effects_allowed']for row in rows],[0,0])
        self.assertEqual(rows[1]['whole_fix_empty_function_list'],1)

    def test_an_older_shorter_function_list_cannot_replace_the_current_fix(self):
        with tempfile.TemporaryDirectory()as directory:
            study,raw,result=self.fixture(Path(directory));before=study.read_bytes()
            (raw/'fix/comparison.json').write_text(json.dumps(dict(required_functions=['getter'])))
            with self.assertRaisesRegex(ValueError,'changed-function list'):join_study(study,[result],raw)
            self.assertEqual(study.read_bytes(),before)


if __name__=='__main__':unittest.main()
