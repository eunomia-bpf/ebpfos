"""Refuse impossible retirement receipts and resurrection of old handles."""
import copy,unittest
from runtime.link.transactions import check_replies

def state(op,selected,depth,**extra):
 return dict(op=op,errno=0,recovery_errno=0,recovery_pending=False,selection_known=True,history_depth=depth,active=list(selected),bindings=[dict(function=k,candidate=v,version=v+1)for k,v in selected.items()],functions=[],**extra)
class Retirement(unittest.TestCase):
 def setUp(self):
  self.commands=[dict(op='link'),dict(op='unlink'),dict(op='rollback'),dict(op='rollback'),dict(op='retire',functions=['f']),dict(op='link'),dict(op='rollback')]
  first=state('link',{'f':0},1);first['functions']=[dict(function='f',candidate=0,errno=0,applied=True)]
  empty=state('unlink',{},2);empty['functions']=[dict(function='f',errno=0,applied=True)]
  fresh=state('link',{'f':1},1);fresh['functions']=[dict(function='f',candidate=1,errno=0,applied=True)]
  self.replies=[first,empty,state('rollback',{'f':0},1),state('rollback',{},0),state('retire',{},0,retired=[dict(function='f',candidate=0)]),fresh,state('rollback',{},0)]
 def check(self):return check_replies(self.commands,self.replies,scope='task',require_bindings=True)
 def test_retirement_then_a_distinct_fresh_candidate(self):self.assertEqual(self.check()['active'],{})
 def test_old_handle_cannot_silently_select_the_fresh_candidate(self):
  self.replies[5]['functions'][0]['candidate']=0;self.replies[5]['bindings'][0].update(candidate=0,version=1)
  with self.assertRaisesRegex(RuntimeError,'selected a retired'):self.check()
 def test_active_and_history_candidates_cannot_be_retired(self):
  for index in [1,2]:
   commands=copy.deepcopy(self.commands);replies=copy.deepcopy(self.replies)
   selected={'f':0}if index==1 else{};depth=index
   commands.insert(index,dict(op='retire',functions=['f']))
   replies.insert(index,state('retire',selected,depth,retired=[dict(function='f',candidate=0)]))
   with self.assertRaisesRegex(RuntimeError,'required by selection or rollback'):check_replies(commands,replies,scope='task')
 def test_atomic_refusal_cannot_release_a_member_or_observer(self):
  self.commands[4]['expect_errno']=-125;self.replies[4]['errno']=-125
  with self.assertRaisesRegex(RuntimeError,'refused retirement'):self.check()
  self.replies[4]['retired']=[];self.replies[4]['detached_observers']=1
  with self.assertRaisesRegex(RuntimeError,'refused retirement'):self.check()
 def test_archived_global_retirement_refusal_stays_readable(self):
  check_replies([dict(op='retire',expect_errno=-95)],[dict(op='retire',errno=-95)],scope='global')
 def test_global_retirement_tracks_closed_handles(self):
  commands=[dict(op='link'),dict(op='rollback'),dict(op='retire',functions=['f'],candidates={'f':1}),dict(op='link')]
  first=state('link',{'f':1},1);first['functions']=[dict(function='f',candidate=1,errno=0,applied=True)]
  last=state('link',{'f':2},1);last['functions']=[dict(function='f',candidate=2,errno=0,applied=True)]
  replies=[first,state('rollback',{},0),state('retire',{},0,retired=[dict(function='f',candidate=1)]),last]
  self.assertEqual(check_replies(commands,replies,scope='global')['active'],{'f':2})
  replies[-1]['functions'][0]['candidate']=1;replies[-1]['bindings'][0]['candidate']=1
  with self.assertRaisesRegex(RuntimeError,'selected a retired'):check_replies(commands,replies,scope='global')
 def test_global_zero_retirement_handle_is_refused(self):
  commands=[dict(op='retire',functions=['f'],candidates={'f':0})]
  with self.assertRaisesRegex(RuntimeError,'invalid retired resident candidate'):
   check_replies(commands,[state('retire',{},0,retired=[dict(function='f',candidate=0)])],scope='global')
if __name__=='__main__':unittest.main()
