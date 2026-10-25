import json,tempfile,unittest
from pathlib import Path
from runtime.link.named_cohort import write
from runtime.process.task_cohort import checked_tables

class TaskReceipts(unittest.TestCase):
 def fixture(self,path):
  write(path/'functions.csv',[dict(function='f',linked=1,execution_hits=5)])
  def selection(op,active,depth,outcomes=()):
   return dict(op=op,errno=0,active=active,bindings=[dict(function=n,candidate=0)for n in active],functions=list(outcomes),history_depth=depth,recovery_pending=False,selection_known=True)
  commands=[dict(op='link_all'),dict(op='exec'),dict(op='rollback'),dict(op='exec')]
  replies=[selection('link_all',['f'],1,[dict(function='f',candidate=0,applied=True,errno=0,stage='current_image_verified')]),dict(op='exec',errno=0,pid=11,children_drained=True),selection('rollback',[],0),dict(op='exec',errno=0,pid=12,children_drained=True)]
  write(path/'named-commands.csv',[dict(scope='task',session=0,command=i,request=json.dumps(c),reply=json.dumps(r))for i,(c,r)in enumerate(zip(commands,replies))])
  write(path/'task-observers.csv',[dict(session=0,function='f',version=1,slot=0,rc=0)])
  write(path/'task-counts.csv',[dict(session=0,function='f',version=1,tgid=11,pid=11,calls=5)])
  write(path/'task-differentials.csv',[dict(equal=True,native_sha256='abc',compiled_sha256='abc')])
  write(path/'task-arms.csv',[dict(arm=arm,launch_rc=0,clock_before='tsc',clock_after='tsc')for arm in ['native','compiled']])
 def test_selected_child_entry_and_restored_native_child(self):
  with tempfile.TemporaryDirectory()as tmp:
   path=Path(tmp);self.fixture(path);_,metrics=checked_tables(path)
   from runtime.link.named_cohort import checked_tables as common
   self.assertEqual(common(path)[1],metrics)
   self.assertEqual(metrics['positive_compiled_calls'],5);self.assertEqual(metrics['native_workload_processes'],1)
 def test_native_child_hit_is_not_selection_evidence(self):
  with tempfile.TemporaryDirectory()as tmp:
   path=Path(tmp);self.fixture(path)
   write(path/'task-counts.csv',[dict(session=0,function='f',version=1,tgid=12,pid=12,calls=5)])
   with self.assertRaises(AssertionError):checked_tables(path)
 def test_unattached_count_is_refused(self):
  with tempfile.TemporaryDirectory()as tmp:
   path=Path(tmp);self.fixture(path)
   write(path/'task-observers.csv',[dict(session=0,function='f',version=1,slot=0,rc=-2)])
   with self.assertRaises(AssertionError):checked_tables(path)
 def test_differential_hash_mismatch_is_refused(self):
  with tempfile.TemporaryDirectory()as tmp:
   path=Path(tmp);self.fixture(path)
   write(path/'task-differentials.csv',[dict(equal=True,native_sha256='abc',compiled_sha256='def')])
   with self.assertRaises(AssertionError):checked_tables(path)

if __name__=='__main__':unittest.main()
