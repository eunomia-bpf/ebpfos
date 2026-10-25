"""A complete-component receipt must not silently award a partial switch."""
import unittest
from runtime.link.transactions import check_replies

class CompleteSelection(unittest.TestCase):
 def reply(self,**kwargs):
  return dict(op='link',errno=0,recovery_errno=0,recovery_pending=False,
              active=[],bindings=[],functions=[],**kwargs)
 def check(self,c,r):return check_replies([c],[r],require_bindings=True)
 def test_refusal_has_no_publication(self):
  c=dict(op='link',functions=['read','write'],require_all=True,expect_errno=-125)
  r=self.reply();r.update(errno=-125,functions=[dict(function='read',errno=-125,applied=False,reason='component_incomplete'),dict(function='write',errno=-2,applied=False,reason='missing_native_entry')])
  self.assertEqual(self.check(c,r)['active'],{})
 def test_refusal_cannot_hide_applied_member(self):
  c=dict(op='link',functions=['read','write'],require_all=True,expect_errno=-125)
  r=self.reply();r.update(errno=-125,functions=[dict(function='read',errno=0,applied=True,candidate=1)])
  with self.assertRaisesRegex(RuntimeError,'refused command reported applied'):self.check(c,r)
 def test_success_cannot_keep_partial_flag(self):
  c=dict(op='link',functions=['read','write'],require_all=True)
  r=self.reply();r['partial']=True
  with self.assertRaisesRegex(RuntimeError,'complete component accepted'):self.check(c,r)
 def test_success_cannot_keep_refused_member(self):
  c=dict(op='link',functions=['read','write'],require_all=True)
  r=self.reply();r['functions']=[dict(function='write',errno=-2)]
  with self.assertRaisesRegex(RuntimeError,'complete component accepted'):self.check(c,r)
 def test_success_requires_every_named_member(self):
  c=dict(op='link',functions=['read','write'],require_all=True)
  with self.assertRaisesRegex(RuntimeError,'selection is incomplete'):self.check(c,self.reply())
 def test_success_preserves_normal_history(self):
  c=dict(op='link',functions=['read','write'],require_all=True)
  r=self.reply();r.update(active=['read','write'],bindings=[dict(function=n,candidate=1)for n in c['functions']],functions=[dict(function=n,errno=0,applied=True,candidate=1)for n in c['functions']])
  self.assertEqual(self.check(c,r)['history_depth'],1)
 def test_ordinary_partial_selection_remains_supported(self):
  c=dict(op='link',functions=['read','write'])
  r=self.reply();r.update(partial=True,active=['read'],bindings=[dict(function='read',candidate=1)],functions=[dict(function='read',errno=0,applied=True,candidate=1),dict(function='write',errno=-2,applied=False)])
  self.assertEqual(self.check(c,r)['active'],{'read':1})
if __name__=='__main__':unittest.main()
