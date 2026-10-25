"""Reject relabeling, reloading, or reversing retained version measurements."""
import copy,unittest
from runtime.measure.measurement import checked_resident_versions

class ResidentVersions(unittest.TestCase):
 def setUp(self):
  self.plan=dict(functions=['body'],rounds=2,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='a'),dict(name='native'),dict(name='proposal',catalog='b'),dict(name='native')])
  labels=['a','', 'b','']+['','a','','b','']+['','b','','a','']
  self.commands=[];self.replies=[]
  for i,label in enumerate(labels):
   op='link'if label else'unlink';self.commands.append(dict(operation=op))
   self.replies.append(dict(op=op,bindings=[dict(function='body',candidate=7 if label=='a'else 9)]if label else[],functions=[dict(stage='current_image_verified'if i<4 else'resident')]if label else[]))
 def test_reversed_order_preserves_actual_candidates(self):
  self.assertEqual(checked_resident_versions(self.commands,self.replies,self.plan),{5,7,10,12})
 def test_version_swap_is_not_an_original_measurement(self):
  self.replies[5]['bindings'][0]['candidate']=9
  with self.assertRaisesRegex(AssertionError,'preflight candidate'):checked_resident_versions(self.commands,self.replies,self.plan)
 def test_new_verification_is_not_a_warm_selection(self):
  self.replies[7]['functions'][0]['stage']='current_image_verified'
  with self.assertRaisesRegex(AssertionError,'re-offered'):checked_resident_versions(self.commands,self.replies,self.plan)
 def test_kept_future_work_uses_proposal_candidate(self):
  self.plan['evolution']=dict(proposal='proposal')
  self.commands.extend([dict(operation='link'),dict(operation='unlink')]);self.replies.extend([copy.deepcopy(self.replies[7]),copy.deepcopy(self.replies[8])])
  self.assertIn(14,checked_resident_versions(self.commands,self.replies,self.plan,True))
  self.replies[14]['bindings'][0]['candidate']=7
  with self.assertRaisesRegex(AssertionError,'preflight candidate'):checked_resident_versions(self.commands,self.replies,self.plan,True)

if __name__=='__main__':unittest.main()
