"""Keep partial source checks distinct from complete stable-fix admission."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from tools.stable_compatibility import join_study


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

    def test_an_older_shorter_function_list_cannot_replace_the_current_fix(self):
        with tempfile.TemporaryDirectory()as directory:
            study,raw,result=self.fixture(Path(directory));before=study.read_bytes()
            (raw/'fix/comparison.json').write_text(json.dumps(dict(required_functions=['getter'])))
            with self.assertRaisesRegex(ValueError,'changed-function list'):join_study(study,[result],raw)
            self.assertEqual(study.read_bytes(),before)


if __name__=='__main__':unittest.main()
