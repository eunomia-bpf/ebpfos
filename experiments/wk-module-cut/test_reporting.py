"""Replay published module rows through the paired reporter without execution."""
import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('module_cut',Path(__file__).with_name('run.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
BASE=ROOT/'docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z'


def baseline_rows():
    rows=[]
    for part in sorted(BASE.glob('functions-*.csv')):
        with part.open() as stream:
            for row in csv.DictReader(stream):
                if row['module']!='kernel/sched':continue
                rows.append(dict(function=row['function'],compiled=row['compiled']=='True',
                    admitted=row['own_body_admitted']=='True',closure_complete=row['closure_complete']=='True',
                    own_body_verdict=row['own_body_verdict'],normalized_cause=row['cause'],
                    failed_subprogram=row['failed_subprogram'],
                    verifier_instruction=int(row['instruction']) if row['instruction'] else None))
    return rows


class ModuleDelta(unittest.TestCase):
    def test_same_published_cohort_has_no_flag_or_first_stop_movement(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            movement=module.publish_delta(BASE,baseline_rows(),output)
            self.assertEqual(movement,{'unchanged first stop':827})
            with (output/'delta.csv').open() as stream:delta=list(csv.DictReader(stream))
            self.assertEqual([int(row['current']) for row in delta],[518,139,92])
            self.assertTrue(all(int(row[key])==0 for row in delta for key in ['gained','lost','net']))

    def test_partial_cohort_cannot_supply_a_full_module_delta(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'cohorts differ'):
                module.publish_delta(BASE,baseline_rows()[:-1],Path(directory))


if __name__=='__main__':unittest.main()
