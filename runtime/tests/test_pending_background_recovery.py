"""A recovery barrier blocks new work without draining or replacing a live job."""
import unittest
from runtime.link.transactions import check_replies
class PendingBackgroundRecovery(unittest.TestCase):
 def sequence(self):
  commands=[dict(op='spawn'),dict(op='link',expect_errno=-1,expect_recovery_pending=True),dict(op='exec',expect_errno=-130),dict(op='rollback'),dict(op='join')]
  settled=dict(active=[],bindings=[],functions=[],history_depth=0,recovery_pending=False,selection_known=True)
  replies=[dict(op='spawn',errno=0,pid=123,children_drained=False,retained_offer_leases=0),dict(settled,op='link',errno=-1,recovery_pending=True,selection_known=False),dict(op='exec',errno=-130,recovery_pending=True,selection_known=False),dict(settled,op='rollback',errno=0,recovered_pending=True),dict(op='join',errno=0,pid=123,children_drained=True,retained_offer_leases=0,released_offer_leases=0)]
  return commands,replies
 def check(self,commands,replies):return check_replies(commands,replies,scope='task')
 def test_guarded_refusal_keeps_job_until_its_join(self):
  result=self.check(*self.sequence());self.assertEqual(result['pending_recoveries'],1)
 def test_guarded_refusal_cannot_claim_a_started_child(self):
  commands,replies=self.sequence();replies[2].update(pid=125,supervisor_pid=124,children_drained=True,retained_offer_leases=0,released_offer_leases=0)
  with self.assertRaisesRegex(RuntimeError,'pending recovery permitted workload'):self.check(commands,replies)
 def test_unknown_or_absent_recovery_state_cannot_bypass_owner_check(self):
  for update in [dict(selection_known=True),dict(recovery_pending=False)]:
   commands,replies=self.sequence();replies[2].update(update)
   with self.assertRaises(RuntimeError):self.check(commands,replies)
if __name__=='__main__':unittest.main()
