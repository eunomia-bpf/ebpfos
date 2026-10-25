"""Check irreversible history acceptance without confusing it with unlink."""
import copy,unittest
from runtime.link.transactions import check_replies
from runtime.tests.test_candidate_retirement import state

class GenerationCommit(unittest.TestCase):
 def setUp(self):
  self.commands=[dict(op='link'),dict(op='commit'),dict(op='link'),dict(op='rollback'),dict(op='retire',functions=['f'],candidates={'f':1}),dict(op='unlink'),dict(op='commit')]
  def link(index,depth):
   value=state('link',{'f':index},depth);value['functions']=[dict(function='f',candidate=index,errno=0,applied=True)];return value
  unlink=state('unlink',{},1);unlink['functions']=[dict(function='f',errno=0,applied=True)]
  self.replies=[link(0,1),state('commit',{'f':0},0),link(1,1),state('rollback',{'f':0},0),state('retire',{'f':0},0,retired=[dict(function='f',candidate=1)]),unlink,state('commit',{},0)]
 def check(self):return check_replies(self.commands,self.replies,require_bindings=True,scope='task')
 def test_rollback_restores_accepted_generation(self):self.assertEqual(self.check()['active'],{})
 def test_commit_cannot_silently_unlink_current_generation(self):
  self.replies[1].update(active=[],bindings=[])
  with self.assertRaisesRegex(RuntimeError,'active set differs'):self.check()
 def test_commit_must_drop_old_rollback_history(self):
  self.replies[1]['history_depth']=1
  with self.assertRaisesRegex(RuntimeError,'history depth differs'):self.check()
 def test_exact_retirement_cannot_release_current_instead(self):
  self.replies[4]['retired'][0]['candidate']=0
  with self.assertRaisesRegex(RuntimeError,'different resident candidate'):self.check()
 def test_archived_global_commit_refusal_remains_readable(self):
  check_replies([dict(op='commit',expect_errno=-95)],[dict(op='commit',errno=-95)],scope='global')
 def test_retirement_cannot_acknowledge_a_boolean_handle(self):
  self.commands[4]['candidates']={'f':True}
  with self.assertRaisesRegex(RuntimeError,'invalid resident retirement selector'):self.check()
 def test_pending_restoration_cannot_accept_the_uncertain_generation(self):
  c=[dict(op='link',expect_errno=-1,expect_recovery_pending=True),dict(op='commit',expect_recovery_pending=True)]
  r=[state('link',{},0),state('commit',{},0)]
  for row in r:row.update(recovery_pending=True,selection_known=False)
  r[0]['errno']=-1
  with self.assertRaisesRegex(RuntimeError,'pending recovery permitted mutation'):check_replies(c,r,scope='task')

class GlobalGenerationCommit(unittest.TestCase):
 def setUp(self):
  self.commands=[dict(op='link'),dict(op='link'),dict(op='commit'),dict(op='retire',functions=['f'],candidates={'f':1}),dict(op='rollback',expect_errno=-2),dict(op='unlink'),dict(op='commit'),dict(op='retire',functions=['f'],candidates={'f':2})]
  def link(index,depth):
   row=state('link',{'f':index},depth);row['functions']=[dict(function='f',candidate=index,errno=0,applied=True)];return row
  unlink=state('unlink',{},1);unlink['functions']=[dict(function='f',errno=0,applied=True)]
  missing=state('rollback',{'f':2},0);missing['errno']=-2
  self.replies=[link(1,1),link(2,2),state('commit',{'f':2},0),state('retire',{'f':2},0,retired=[dict(function='f',candidate=1)]),missing,unlink,state('commit',{},0),state('retire',{},0,retired=[dict(function='f',candidate=2)])]
 def check(self):return check_replies(self.commands,self.replies,scope='global',require_bindings=True)
 def test_accept_current_then_retire_old_and_accept_native(self):self.assertEqual(self.check()['active'],{})
 def test_accept_cannot_change_current_bindings(self):
  self.replies[2].update(active=[],bindings=[])
  with self.assertRaisesRegex(RuntimeError,'active set differs'):self.check()
 def test_accept_must_drop_undo_history(self):
  self.replies[2]['history_depth']=2
  with self.assertRaisesRegex(RuntimeError,'history depth differs'):self.check()
 def test_accept_does_not_allow_retiring_current(self):
  self.replies[3]['retired'][0]['candidate']=2
  with self.assertRaisesRegex(RuntimeError,'different resident candidate'):self.check()
 def test_old_handle_cannot_be_resurrected(self):
  self.commands.insert(4,dict(op='link'));row=state('link',{'f':1},1);row['functions']=[dict(function='f',candidate=1,errno=0,applied=True)];self.replies.insert(4,row)
  with self.assertRaisesRegex(RuntimeError,'selected a retired'):self.check()

if __name__=='__main__':unittest.main()
