"""Successful admission logs must not replace a real later-stage refusal."""
import unittest
from runtime.batch_report import refusal_detail

class BatchReportTests(unittest.TestCase):
 def test_cold_abi_refusal_retains_its_actual_reason(self):
  log='Func#1 (\'write_null\') is safe for any args that match its prototype\nprocessed 13 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0\n'
  self.assertEqual(refusal_detail('cold_link','entry_check',[log]),('entry_check','cold_link:entry_check'))
 def test_missing_export_is_not_a_verifier_rejection(self):
  self.assertEqual(refusal_detail('program_load','missing_compiled_export',['processed 13 insns']),('missing_compiled_export','program_load:missing_compiled_export'))
 def test_resource_refusal_keeps_the_loader_reason(self):
  self.assertEqual(refusal_detail('program_load','runtime_refusal',['allocation failed']),('runtime_refusal','program_load:runtime_refusal'))
 def test_actual_verifier_failure_still_uses_shared_parser(self):
  reason,category=refusal_detail('program_load','not_verified_current_image',['R1 type=scalar expected=fp\nprocessed 2 insns (limit 1000000)\n'])
  self.assertIn('R1 type=scalar',reason)
  self.assertTrue(category.startswith('program_load:'))
  self.assertNotEqual(category,'program_load:not_verified_current_image')
 def test_absent_verifier_log_preserves_actual_loader_outcome(self):
  self.assertEqual(refusal_detail('program_load','not_verified_current_image',[]),('not_verified_current_image','program_load:not_verified_current_image'))

if __name__=='__main__':unittest.main()
