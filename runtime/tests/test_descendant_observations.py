"""Conservative optional ancestry attribution and unchanged retained cohorts."""
import unittest,csv,tempfile,shutil
from pathlib import Path
from runtime.process.task_cohort import descendant_root,checked_tables
class Ancestry(unittest.TestCase):
 def test_direct_child(self):self.assertEqual(descendant_root(11,{11:10},{10}),10)
 def test_grandchild(self):self.assertEqual(descendant_root(12,{12:11,11:10},{10}),10)
 def test_missing_edge(self):self.assertIsNone(descendant_root(12,{12:11},{10}))
 def test_conflicting_parent(self):self.assertIsNone(descendant_root(12,{12:0},{10}))
 def test_cycle(self):self.assertIsNone(descendant_root(12,{12:11,11:12},{10}))
 def test_unrelated_root(self):self.assertIsNone(descendant_root(12,{12:11,11:9},{10}))
 def test_repeated_exec_lifetimes_not_attributed(self):self.assertIsNone(descendant_root(12,{12:11,11:10},{10,20}))
 def test_no_cooperative_capability_handoff(self):self.assertIsNone(descendant_root(12,{12:11,11:10},set()))
 def test_old_root_only_tables_unchanged(self):
  root=Path(__file__).resolve().parents[2]/'experiments/rt-live'
  for name in ['delivery-20261019-01-data','credentials-20261019-01-data']:
   _,metrics=checked_tables(root/name/'live');self.assertEqual(metrics['positive_compiled_calls'],512)
class RealDescendants(unittest.TestCase):
 root=Path(__file__).resolve().parents[2]/'experiments/rt-live/cow-policy-20261019-01-data/live'
 def test_real_kvm_tree(self):self.assertEqual(checked_tables(self.root)[1]['positive_compiled_calls'],1918)
 def mutate(self,change):
  with tempfile.TemporaryDirectory()as directory:
   target=Path(directory)/'data';shutil.copytree(self.root,target)
   with(target/'task-counts.csv').open()as source:counts=list(csv.DictReader(source))
   pid=next(int(r['pid'])for r in counts if int(r['calls'])>0)
   path=target/'task-parents.csv'
   with path.open()as source:data=list(csv.DictReader(source))
   row=next(r for r in data if int(r['pid'])==pid);change(row)
   with path.open('w')as out:
    w=csv.DictWriter(out,['session','pid','parent'],lineterminator='\n');w.writeheader();w.writerows(data)
   with self.assertRaises(AssertionError):checked_tables(target)
 def test_conflicting_kernel_parent_has_no_credit(self):self.mutate(lambda r:r.update(parent=0))
 def test_unrelated_parent_has_no_credit(self):self.mutate(lambda r:r.update(parent=999999))
 def test_parent_cycle_has_no_credit(self):self.mutate(lambda r:r.update(parent=r['pid']))
if __name__=='__main__':unittest.main()
