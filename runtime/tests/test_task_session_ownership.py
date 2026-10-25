"""Session ownership controls derived from retained, real KVM tables."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from runtime.link.named_cohort import rows,write
from runtime.process.task_cohort import checked_tables

ROOT=Path(__file__).resolve().parents[2]/'experiments/rt-live'

class SessionOwnership(unittest.TestCase):
    def copy(self,name):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        target=Path(temporary.name)/'live'
        shutil.copytree(ROOT/name/'live',target)
        return target

    def test_foreign_session_cannot_credit_another_sessions_root(self):
        # The pre-fix reader accepted these 48 relabelled real calls.
        target=self.copy('groups-inflight-20261019-01-data')
        data=rows(target/'task-counts.csv')
        row=next(r for r in data if r['session']=='0'and int(r['calls'])>0)
        row['session']='1';write(target/'task-counts.csv',data)
        with self.assertRaises(AssertionError):checked_tables(target)

    def duplicate_session(self,target):
        # A host counterfactual: independent receipts may have identical PIDs.
        for name in ['named-commands','task-counts','task-observers','task-parents']:
            path=target/(name+'.csv');data=rows(path)
            self.assertEqual({r['session']for r in data},{'0'})
            write(path,data+[dict(r,session='1')for r in data])
        path=target/'functions.csv';data=rows(path)
        for r in data:r['execution_hits']=str(2*int(r['execution_hits']))
        write(path,data)

    def test_identical_pids_in_independent_sessions_stay_distinct(self):
        target=self.copy('cow-policy-20261019-01-data')
        self.duplicate_session(target)
        metrics=checked_tables(target)[1]
        self.assertEqual(metrics['positive_compiled_calls'],3836)
        self.assertEqual(metrics['selected_workload_processes'],2)

    def test_foreign_session_ancestry_cannot_fill_a_missing_edge(self):
        target=self.copy('cow-policy-20261019-01-data')
        self.duplicate_session(target)
        path=target/'task-parents.csv';write(path,[r for r in rows(path)if r['session']=='0'])
        with self.assertRaises(AssertionError):checked_tables(target)

    def test_repeated_root_pid_within_one_session_remains_ambiguous(self):
        target=self.copy('cow-policy-20261019-01-data')
        path=target/'named-commands.csv';data=rows(path)
        index=next(i for i,r in enumerate(data)if json.loads(r['request'])['op']=='exec')
        data.insert(index+1,dict(data[index]))
        for i,r in enumerate(data):r['command']=str(i)
        write(path,data)
        with self.assertRaises(AssertionError):checked_tables(target)

    def test_unchanged_multi_session_receipts(self):
        metrics=checked_tables(ROOT/'groups-inflight-20261019-01-data/live')[1]
        self.assertEqual(metrics['positive_compiled_calls'],16992)
        self.assertEqual(metrics['selected_workload_processes'],14)

    def test_real_independent_cooperative_kvm_sessions(self):
        metrics=checked_tables(ROOT/'session-ownership-20261019-01-data/live')[1]
        self.assertEqual(metrics['positive_compiled_calls'],56)
        self.assertEqual(metrics['selected_workload_processes'],2)
        self.assertEqual(metrics['workload_differentials'],2)

if __name__=='__main__':unittest.main()
