"""A failed child must drain before its actual journal restoration is credited."""
import copy,unittest
from runtime.link.transactions import check_replies
def reply(op,bindings,depth,**kw):
 return dict(op=op,errno=0,active=list(bindings),bindings=[dict(function=n,candidate=v,version=v+1)for n,v in bindings.items()],history_depth=depth,recovery_pending=False,selection_known=True,functions=[],**kw)
class FailureRollback(unittest.TestCase):
 def setUp(self):
  self.commands=[dict(op='link'),dict(op='link'),dict(op='exec',rollback_on_failure=True,expect_errno=-10),dict(op='rollback')]
  a=reply('link',{'f':0},1);a['functions']=[dict(function='f',candidate=0,errno=0,applied=True)]
  b=reply('link',{'f':1},2);b['functions']=[dict(function='f',candidate=1,errno=0,applied=True)]
  self.replies=[a,b,dict(op='exec',errno=-10,pid=77,children_drained=True,failure_rollback=reply('rollback',{'f':0},1)),reply('rollback',{},0)]
 def check(self):return check_replies(self.commands,self.replies,require_bindings=True,scope='task')
 def test_actual_old_binding_restored(self):self.assertEqual(self.check()['active'],{})
 def test_missing_undo_cannot_pass(self):
  del self.replies[2]['failure_rollback']
  with self.assertRaisesRegex(RuntimeError,'omitted'):self.check()
 def test_live_descendants_cannot_be_retired(self):
  self.replies[2]['children_drained']=False
  with self.assertRaisesRegex(RuntimeError,'descendant drain'):self.check()
 def test_wrong_old_version_cannot_pass(self):
  self.replies[2]['failure_rollback']['bindings'][0]['candidate']=1
  with self.assertRaisesRegex(RuntimeError,'versions differ'):self.check()
 def test_failed_restoration_is_not_success(self):
  self.replies[2]['failure_rollback']['errno']=-1
  with self.assertRaisesRegex(RuntimeError,'did not restore'):self.check()
 def test_failed_automatic_restore_requires_barrier_recovery_then_history_undo(self):
  command=self.commands[2];command.update(expect_failure_rollback_errno=-1,expect_recovery_pending=True)
  failed=self.replies[2]['failure_rollback'];failed.update(errno=-1,recovery_pending=True,selection_known=False,history_depth=2)
  failed['bindings'][0].update(candidate=1,version=2)
  blocked=dict(op='exec',errno=-130,recovery_pending=True,selection_known=False)
  recovered=reply('rollback',{'f':1},2,recovered_pending=True)
  undo=reply('rollback',{'f':0},1)
  self.commands[3:3]=[dict(op='exec',expect_errno=-130),dict(op='rollback'),dict(op='rollback')]
  self.replies[3:3]=[blocked,recovered,undo]
  self.assertEqual(self.check()['pending_recoveries'],1)
  self.replies[3]['errno']=0
  with self.assertRaisesRegex(RuntimeError,'named transition failed'):self.check()
 def test_failed_automatic_restore_cannot_skip_pending_recovery(self):
  self.commands[2].update(expect_failure_rollback_errno=-1,expect_recovery_pending=True)
  failed=self.replies[2]['failure_rollback'];failed.update(errno=-1,recovery_pending=True,selection_known=False,history_depth=2)
  failed['bindings'][0].update(candidate=1,version=2)
  self.replies[3]=reply('rollback',{'f':0},1,recovered_pending=True)
  with self.assertRaisesRegex(RuntimeError,'history depth'):self.check()
 def test_success_must_not_undo(self):
  self.commands[2]['expect_errno']=0;self.replies[2]['errno']=0
  with self.assertRaisesRegex(RuntimeError,'unexpected'):self.check()
 def test_global_request_is_an_explicit_refusal(self):
  check_replies([dict(op='exec',rollback_on_failure=True,expect_errno=-95)],
   [dict(op='exec',errno=-95,reason='task_scope_required')],scope='global')
 def test_actual_failed_child_and_next_child_have_different_versions(self):
  import json,tempfile,shutil
  from pathlib import Path
  from runtime.process.task_cohort import checked_tables
  from runtime.link.named_cohort import rows,write
  source=Path(__file__).resolve().parents[2]/'experiments/rt-live/file-trial-20261019-01-data/live'
  _,metrics=checked_tables(source);self.assertEqual(metrics['positive_compiled_calls'],4608);self.assertEqual(metrics['workload_failures'],1)
  records=[r for r in rows(source/'named-commands.csv')if r['session']=='0']
  for phase,incorrect in [('01-trial','1'),('02-after','2')]:
   pid=next(json.loads(r['reply'])['pid']for r in records if json.loads(r['request']).get('op')=='exec'and json.loads(r['request'])['argv'][2]==phase)
   with tempfile.TemporaryDirectory()as tmp:
    target=Path(tmp)/'data';shutil.copytree(source,target);counts=rows(target/'task-counts.csv')
    row=next(r for r in counts if int(r['pid'])==pid and int(r['calls'])>0);row['version']=incorrect;write(target/'task-counts.csv',counts)
    with self.assertRaises(AssertionError):checked_tables(target)
class ActualPendingRollback(unittest.TestCase):
 def test_both_permission_failures_replay_and_reject_false_restoration(self):
  import json
  from pathlib import Path
  from runtime.process.task_cohort import checked_tables
  from runtime.link.named_cohort import rows
  source=Path(__file__).resolve().parents[2]/'experiments/rt-live/file-recovery-20261019-01-data'
  for run in ['frozen','write-only']:
   with self.subTest(run=run):
    _,metrics=checked_tables(source/(run+'-live'));self.assertEqual(metrics['positive_compiled_calls'],18432)
    records=[r for r in rows(source/(run+'-live/named-commands.csv'))if r['session']=='0']
    commands=[json.loads(r['request'])for r in records];replies=[json.loads(r['reply'])for r in records]
    self.assertEqual(check_replies(commands,replies,require_bindings=True,scope='task')['pending_recoveries'],1)
    failed=next(i for i,r in enumerate(replies)if 'failure_rollback'in r)
    altered=copy.deepcopy(commands);del altered[failed]['expect_failure_rollback_errno']
    with self.assertRaisesRegex(RuntimeError,'did not restore'):check_replies(altered,replies,require_bindings=True,scope='task')
    recovered=next(i for i,r in enumerate(replies)if r.get('recovered_pending'))
    altered=copy.deepcopy(replies);altered[recovered]['history_depth']=1
    with self.assertRaisesRegex(RuntimeError,'history depth'):check_replies(commands,altered,require_bindings=True,scope='task')
if __name__=='__main__':unittest.main()
