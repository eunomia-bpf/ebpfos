"""Actual workload tables must not turn short controls into a policy win."""
import copy
import csv
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('application_analyze',ROOT/'experiments/rt-live/shared-groups/application_analyze.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)

def tables(directory):
    def read(name):
        with (directory/(name+'.csv')).open()as stream:return list(csv.DictReader(stream))
    processes=read('processes');overlap=read('overlap')
    for row in overlap:
        for key in ['overlap_ns','makespan_ns']:row[key]=int(row[key])
    return processes,overlap

class CompletePolicyControls(unittest.TestCase):
    def setUp(self):
        self.processes,self.overlap=tables(ROOT/'experiments/rt-live/groups-bulk-20261019-01-data/first')

    def compare(self,processes=None,overlap=None,policies=None):
        return MODULE.uniform_comparisons(processes if processes is not None else self.processes,
            overlap if overlap is not None else self.overlap,'cost',policies or ['pairs','bulk','adaptive'])

    def test_retains_every_actual_chronological_alternative(self):
        rows=self.compare()
        self.assertEqual(len(rows),24)
        self.assertEqual({row['uniform_policy']for row in rows},{'pairs','bulk','adaptive'})
        # The earlier adaptive counterexample must survive the expanded reader.
        rows=[r for r in rows if r['mixed_phase']=='03-mixed'and r['uniform_policy']=='adaptive']
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r['mixed_over_uniform']>1 for r in rows))

    def test_rejects_short_control_on_actual_request_table(self):
        rows=copy.deepcopy(self.processes)
        for row in rows:
            if row['phase']=='01-pairs':row['jobs']='32'
        with self.assertRaisesRegex(AssertionError,'unequal request volume'):self.compare(processes=rows)

    def test_requires_both_real_clients(self):
        rows=[r for r in self.processes if not(r['run']=='cost'and r['phase']=='01-pairs'and r['group']=='1')]
        with self.assertRaises(AssertionError):self.compare(processes=rows)

    def test_cannot_claim_nonoverlapping_batch(self):
        rows=copy.deepcopy(self.overlap)
        for row in rows:
            if row['phase']=='03-mixed':row['overlap_ns']=-1
        with self.assertRaises(AssertionError):self.compare(overlap=rows)

    def test_requires_every_requested_control(self):
        with self.assertRaises(AssertionError):self.compare(policies=['missing'])

    def test_refuses_duplicate_windows(self):
        duplicate=next(row for row in self.overlap if row['run']=='cost')
        with self.assertRaises(AssertionError):self.compare(overlap=self.overlap+[duplicate])

if __name__=='__main__':unittest.main()
