"""Successful admission logs must not replace a real later-stage refusal."""
import unittest
from runtime.batch_report import refusal_detail,throughput,source_refusal_category,source_refusal_reason

class BatchReportTests(unittest.TestCase):
 def test_source_compiler_dump_uses_error_without_mutating_raw_record(self):
  raw='{"bindings":['+'{"symbol":"unused"},'*10000+']}\nLLVM ERROR: live Linux allocation lacks real kernel storage\ncrash frame 0x1234'
  item=dict(ready=False,diagnostic=raw)
  self.assertEqual(source_refusal_reason(item,raw),'LLVM ERROR: live Linux allocation lacks real kernel storage')
  self.assertEqual(item['diagnostic'],raw)
 def test_admission_and_entry_reasons_are_not_compiler_summaries(self):
  reason='native-entry: no patch space\nretained detail'
  for item in [{},dict(ready=True)]:self.assertEqual(source_refusal_reason(item,reason),reason)
 def test_missing_imports_group_across_names_and_native_btf_ids(self):
  for name,index in [('alpha',7),('beta',601)]:
   self.assertEqual(source_refusal_category('admission',f"libbpf: failed to find BTF for extern '{name}' [{index}] section: -2"),'source:missing_native_import')
 def test_storage_and_callback_crash_frames_do_not_split_a_class(self):
  for frame in ['0x1234','0x5555']:
   self.assertEqual(source_refusal_category('kernel-globals','{"unbound_kernel_storage":[]}\nLLVM ERROR\n'+frame),'source:unbound_native_storage')
   self.assertEqual(source_refusal_category('types','unresolved indirect call in function\n'+frame),'source:indirect_target_set')
 def test_early_type_stop_is_not_reclassified_as_a_verifier_failure(self):
  self.assertEqual(source_refusal_category('types','pointer_result_abi\nactual type failure'),'source:types')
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
 def test_native_result_refusal_is_not_an_instruction_statistic(self):
  log='replacement requires a scalar or void result\nprocessed 0 insns (limit 1000000) max_states_per_insn 0\n'
  self.assertEqual(refusal_detail('program_load','not_verified_current_image',[log]),('replacement requires a scalar or void result','program_load:return_abi'))
 def test_native_call_permission_is_independent_of_function_name(self):
  for name in ['do_mlock','__sys_setuid']:
   message='calling kernel function '+name+' is not allowed'
   self.assertEqual(refusal_detail('program_load','not_verified_current_image',[message]),(message,'program_load:native_call_permission'))
 def test_revalidated_functions_are_not_headline_growth(self):
  report=throughput(dict(jobs=2,arms=[dict(ok=True),dict(ok=True)],wall_seconds=60,scope='guest interval'),100,80,40,0)
  self.assertEqual(report['linked_revalidations_per_hour'],2400)
  self.assertEqual(report['new_linked_per_hour'],0)
 def test_failed_pair_cannot_report_successful_throughput(self):
  with self.assertRaises(ValueError):throughput(dict(jobs=2,arms=[dict(ok=False)],wall_seconds=60,scope='guest interval'),100,80,40,3)

if __name__=='__main__':unittest.main()
