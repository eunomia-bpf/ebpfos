"""A verified control program cannot stand in for verified replacement bodies."""
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from runtime.measure.measurement import report_object_link


class ObjectAdmission(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root=Path(self.directory.name)
        self.commands=[dict(op='prepare',name='change',expect_errno=-95)]
        self.reply=dict(step=1,op='prepare',errno=-95,mode='protected',kernel_publications=0,
                        descriptor=-1,resident_views=0,changed_function_verification=False,
                        guard_fault_rollback=False)

    def report(self):
        boot=self.root/'object-link';boot.mkdir(exist_ok=True)
        for name,data in [('controller.rc','0'),('clock-before','tsc'),('clock-after','tsc'),('kernel.log',''),
                          ('object-session.jsonl',json.dumps(self.reply)+'\n')]:
            (boot/(name+'.gz')).write_bytes(gzip.compress(data.encode()))
        (self.root/'prepared-session.jsonl.gz').write_bytes(gzip.compress(('\n'.join(map(json.dumps,self.commands))+'\n').encode()))
        return report_object_link(self.root,self.root/'extract')

    def test_protected_refusal_has_zero_publications(self):
        self.assertEqual(self.report()['native_publications'],0)

    def test_native_publication_cannot_be_reported_as_protected(self):
        self.commands[0]['expect_errno']=0
        self.reply.update(errno=0,kernel_publications=1,descriptor=9,resident_views=1)
        with self.assertRaisesRegex(ValueError,'protected path'):self.report()

    def test_comparison_is_explicit_and_not_verification(self):
        self.commands[0]['expect_errno']=0
        self.reply.update(errno=0,mode='native-comparison',kernel_publications=1,descriptor=9,resident_views=1)
        result=self.report()
        self.assertEqual(result['native_publications'],1)
        self.assertEqual(result['changed_function_verification'],0)

    def test_false_replacement_verification_claim_refuses(self):
        self.reply['changed_function_verification']=True
        with self.assertRaisesRegex(ValueError,'cannot claim'):self.report()

    def test_false_guard_fault_rollback_claim_refuses(self):
        self.reply['guard_fault_rollback']=True
        with self.assertRaisesRegex(ValueError,'cannot claim'):self.report()

    def test_missing_mode_cannot_be_promoted(self):
        del self.reply['mode']
        with self.assertRaisesRegex(ValueError,'unknown object admission mode'):self.report()

    def test_missing_refusal_is_not_a_pass(self):
        self.reply['errno']=0
        with self.assertRaisesRegex(ValueError,'unexpected object session result'):self.report()

    def verified(self):
        self.commands[0].update(expect_errno=0,bindings=[dict(function='noop_llseek')])
        self.reply.update(errno=0,mode='verified-comparison',kernel_publications=1,descriptor=9,
                          resident_views=1,replacement_verified=True,program_ids=[32])
        boot=self.root/'object-link';boot.mkdir(exist_ok=True)
        (boot/'verifier-1-0.log.gz').write_bytes(gzip.compress(b'processed 3 insns\n'))

    def test_verified_callback_stays_outside_complete_guarantee(self):
        self.verified();result=self.report()
        self.assertEqual(result['verified_publications'],1)
        self.assertEqual(result['native_publications'],0)
        self.assertEqual(result['guard_fault_rollback'],0)

    def test_manager_verification_cannot_replace_callback_admission(self):
        self.verified();self.reply['replacement_verified']=False
        with self.assertRaisesRegex(ValueError,'replacement admission'):self.report()

    def test_partial_verified_batch_is_not_reported_as_complete(self):
        self.verified();self.commands[0]['bindings'].append(dict(function='second'))
        with self.assertRaisesRegex(ValueError,'replacement admission'):self.report()

    def test_verifier_log_is_required_for_callback_claim(self):
        self.verified();(self.root/'object-link/verifier-1-0.log.gz').write_bytes(gzip.compress(b''))
        with self.assertRaisesRegex(ValueError,'verifier output missing'):self.report()

    def test_refused_batch_cannot_publish_partial_view(self):
        self.reply.update(mode='verified-comparison',kernel_publications=1,descriptor=9)
        with self.assertRaisesRegex(ValueError,'partial view'):self.report()

    def test_mixed_native_member_stays_trusted(self):
        self.commands[0].update(expect_errno=0,backend='native')
        self.reply.update(errno=0,mode='mixed-comparison',backend='native',kernel_publications=1,
                          descriptor=9,resident_views=1,replacement_verified=False,program_ids=[])
        result=self.report()
        self.assertEqual((result['native_publications'],result['verified_publications']),(1,0))

    def test_mixed_verified_member_needs_its_own_admission(self):
        self.verified();self.commands[0]['backend']='verified'
        self.reply.update(mode='mixed-comparison',backend='verified')
        result=self.report()
        self.assertEqual((result['native_publications'],result['verified_publications']),(0,1))

    def test_mixed_member_cannot_infer_backend(self):
        self.reply.update(mode='mixed-comparison')
        with self.assertRaisesRegex(ValueError,'explicit member backend'):self.report()

    def test_mixed_backend_cannot_change_in_report(self):
        self.verified();self.commands[0]['backend']='native'
        self.reply.update(mode='mixed-comparison',backend='verified')
        with self.assertRaisesRegex(ValueError,'explicit member backend'):self.report()

    def test_failed_composition_cannot_publish(self):
        self.commands=[dict(op='compose',expect_errno=-76)]
        self.reply.update(op='compose',errno=-76,mode='mixed-comparison',descriptor=9,kernel_publications=1)
        with self.assertRaisesRegex(ValueError,'partial view'):self.report()

    def test_composition_stays_outside_protected_admission(self):
        self.commands=[dict(op='compose',expect_errno=0)]
        self.reply.update(op='compose',errno=0,descriptor=9,kernel_publications=1,functions=2)
        with self.assertRaisesRegex(ValueError,'invalid composed publication'):self.report()


if __name__=='__main__':unittest.main()
