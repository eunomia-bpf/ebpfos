"""A fully refused cut is not a successful switch or a lost rollback."""
import unittest
from runtime.link.transactions import check_replies

class EmptyHistory(unittest.TestCase):
 def reply(self,op,error=0,**extra):return dict(op=op,errno=error,recovery_errno=0,recovery_pending=False,active=[],bindings=[],functions=[],**extra)
 def test_all_refused_keeps_actual_no_transaction(self):
  commands=[dict(op='link_all'),dict(op='unlink',functions=['entry']),dict(op='rollback',allow_empty_history=True)]
  replies=[self.reply('link_all'),self.reply('unlink'),self.reply('rollback',-2)]
  result=check_replies(commands,replies,require_bindings=True)
  self.assertEqual(result['active'],{});self.assertEqual(result['history_depth'],0)
 def test_empty_history_cannot_invent_success(self):
  with self.assertRaisesRegex(RuntimeError,'named transition failed'):
   check_replies([dict(op='rollback',allow_empty_history=True)],[self.reply('rollback')])
 def test_existing_history_still_requires_successful_rollback(self):
  link=self.reply('link');link.update(active=['entry'],bindings=[dict(function='entry',candidate=0)],functions=[dict(function='entry',candidate=0,applied=True,errno=0)])
  with self.assertRaisesRegex(RuntimeError,'named transition failed'):
   check_replies([dict(op='link',functions=['entry']),dict(op='rollback',allow_empty_history=True)],[link,self.reply('rollback',-2)])
 def test_explicit_rollback_remains_strict(self):
  with self.assertRaisesRegex(RuntimeError,'named transition failed'):
   check_replies([dict(op='rollback')],[self.reply('rollback',-2)])
 def test_bad_conditional_policy_is_refused(self):
  for command in [dict(op='link',allow_empty_history=True),dict(op='rollback',allow_empty_history='true'),dict(op='rollback',allow_empty_history=True,expect_errno=-2)]:
   with self.assertRaisesRegex(RuntimeError,'invalid conditional rollback'):
    check_replies([command],[self.reply(command['op'],-2)])

if __name__=='__main__':unittest.main()
