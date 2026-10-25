import unittest
from runtime.measure.measurement import checked_resident_versions
from runtime.link.transactions import check_replies

class ResidentVersions(unittest.TestCase):
 def setUp(self):
  self.plan=dict(functions=['body'],rounds=1,phases=[dict(name='native'),dict(name='old',catalog='old'),dict(name='native'),dict(name='new',catalog='new'),dict(name='native')])
  self.commands=[dict(operation=op)for op in ['link','unlink','link','unlink','unlink','link','unlink','link','unlink']]
  self.replies=[dict(op=c['operation'],bindings=[dict(function='body',candidate=v)]if v else[])for c,v in zip(self.commands,[1,0,2,0,0,1,0,2,0])]
  for i,row in enumerate(self.replies):row['functions']=[dict(function='body',stage='resident'if i>=4 else'current_image_verified')]if row['op']=='link'else[]
 def test_global_one_based_versions_match_their_own_preflight(self):
  self.assertEqual(checked_resident_versions(self.commands,self.replies,self.plan),{5,7})
 def test_wrong_retained_version_is_refused_even_when_name_matches(self):
  self.replies[7]['bindings'][0]['candidate']=1
  self.assertRaisesRegex(AssertionError,'differs',checked_resident_versions,self.commands,self.replies,self.plan)
 def test_unrelated_preflight_cannot_supply_requested_binding(self):
  self.replies[0]['bindings'][0]['function']='peer'
  self.assertRaises(AssertionError,checked_resident_versions,self.commands,self.replies,self.plan)
 def test_warm_label_cannot_hide_a_fresh_offer(self):
  self.replies[5]['functions'][0]['stage']='current_image_verified'
  self.assertRaisesRegex(AssertionError,'re-offered',checked_resident_versions,self.commands,self.replies,self.plan)

class ResidentTransactions(unittest.TestCase):
 def reply(self,version,applied,error=0):
  return dict(op='link',errno=0,recovery_errno=0,recovery_pending=False,active=['body'],bindings=[dict(function='body',candidate=version)],functions=[dict(function='body',candidate=version,errno=error,applied=applied)])
 def test_old_global_silent_selector_ignoring_is_refused(self):
  c=[dict(op='link',functions=['body']),dict(op='link',functions=['body'],candidates={'body':2})]
  self.assertRaisesRegex(RuntimeError,'requested resident',check_replies,c,[self.reply(1,True),self.reply(1,False)])
 def test_actual_matching_version_is_accepted(self):
  c=[dict(op='link',functions=['body']),dict(op='link',functions=['body'],candidates={'body':2})]
  self.assertEqual(check_replies(c,[self.reply(1,True),self.reply(2,True)])['active'],{'body':2})
 def test_explicit_function_refusal_keeps_old_version(self):
  c=[dict(op='link',functions=['body']),dict(op='link',functions=['body'],candidates={'body':999})]
  self.assertEqual(check_replies(c,[self.reply(1,True),self.reply(1,False,-22)])['active'],{'body':1})
 def test_task_candidate_zero_remains_valid(self):
  c=[dict(op='link',functions=['body']),dict(op='link',functions=['body'],candidates={'body':0})]
  self.assertEqual(check_replies(c,[self.reply(0,True),self.reply(0,False)],scope='task')['active'],{'body':0})
 def test_duplicate_marker_does_not_erase_a_function_refusal(self):
  c=[dict(op='link',functions=['body']),dict(op='link',functions=['body','body'],candidates={'body':999})]
  refusal=self.reply(1,False,-22);refusal['functions'].append(dict(function='body',reason='duplicate_request',errno=0,applied=False))
  self.assertEqual(check_replies(c,[self.reply(1,True),refusal])['active'],{'body':1})

if __name__=='__main__':unittest.main()
