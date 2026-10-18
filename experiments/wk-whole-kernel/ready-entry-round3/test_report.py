#!/usr/bin/env python3
"""Controls for observed pre-body refusals, not synthetic kernel admissions."""
import importlib.util,json,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('entry_report',Path(__file__).with_name('report.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Attribution(unittest.TestCase):
 def test_noreturn_attachment_is_before_any_body_or_instruction(self):
  text="Attaching fexit/fsession/fmod_ret to __noreturn function '__x64_sys_exit' is rejected."
  self.assertEqual(m.verifier_failure(text+'\nprocessed 0 insns (limit 1000000)\n'),(text,None))
  self.assertEqual(m.classify(text),'attachment')
  r,_=m.load_stop('__x64_sys_exit',text+'\nprocessed 0 insns (limit 1000000)\n',False)
  self.assertEqual((r['own'],r['instruction'],r['owner']),('not checked','','RT/P'))
 def test_structured_text_variant_refusal_keeps_its_preload_scope(self):
  row=dict(function='mm_free_global_asid',stage='native-text-variants',reason='native-text-variants: 1',diagnostic=json.dumps(dict(accepted=False,constant_source=True,refusal='constant_source_has_unresolved_native_text_variants')))
  self.assertEqual(m.cold_stop(row),('native_text: unresolved runtime text variants','P'))
  row['diagnostic']=json.dumps(dict(accepted=True,constant_source=True,refusal='constant_source_has_unresolved_native_text_variants'))
  with self.assertRaises(ValueError):m.cold_stop(row)
 def test_native_template_abort_is_a_host_preparation_refusal(self):
  row=dict(function='cpu_detect',stage='native-boundary',reason='native-boundary: -6',diagnostic=json.dumps(dict(host_stop='native inline template target differs from source module')))
  self.assertEqual(m.cold_stop(row),('native-boundary: native inline template target differs from source module','P'))
  row['diagnostic']='{}'
  with self.assertRaises(ValueError):m.cold_stop(row)
 def test_cold_result_abi_refusal_keeps_the_existing_abi_class(self):
  row=dict(function='trace_pid_next',stage='emit',reason='native-entry: replacement_result_not_scalar_or_void',diagnostic='{}')
  self.assertEqual(m.cold_stop(row),('native_entry: replacement result ABI is not scalar or void','P/RT'))
 def test_saved_scalar_stop_keeps_the_rejected_root_and_pc(self):
  r,_=m.load_stop('irq_finalize_oneshot',"Validating irq_finalize_oneshot() func#1...\n27: (79) r1 = *(u64 *)(r1 +120)\nR1 invalid mem access 'scalar'\nprocessed 26 insns (limit 1000000)\n",False)
  self.assertEqual((r['own'],r['instruction'],r['owner']),('rejected','27','U/V'))
  self.assertEqual(r['cause'],"pointer_provenance: # invalid mem access 'scalar'")
 def test_registration_refusal_before_body_has_no_instruction(self):
  r,_=m.load_stop('rcu_all_qs','kfunc btf_id 41185 is not registered as a KOperation\nprocessed 0 insns (limit 1000000)\n',False)
  self.assertEqual((r['own'],r['instruction'],r['owner']),('not checked','','P'))
 def test_replacement_result_refusal_does_not_check_the_root(self):
  r,_=m.load_stop('umount_check','replacement requires a scalar or void result\nprocessed 0 insns (limit 1000000)\n',False);self.assertEqual((r['own'],r['instruction'],r['owner']),('not checked','','P/RT'))
 def test_attachment_before_zero_is_not_a_rejected_body(self):
  r,_=m.load_stop('f',"Attaching tracing programs to function 'f' is rejected.\nprocessed 0 insns (limit 1000000)\n",False);self.assertEqual(r['own'],'not checked');self.assertEqual(r['instruction'],'')
 def test_invalid_caller_does_not_check_the_callee(self):
  r,_=m.load_stop('f',"0: (85) call pc+2\narg#1 reference type('UNKNOWN ') size cannot be determined: -22\nCaller passes invalid args into func#1 ('f')\nprocessed 1 insns (limit 1000000)\n",False);self.assertEqual(r['own'],'not checked')
 def test_explicit_root_failure_has_a_body_and_pc(self):
  r,_=m.load_stop('f','Validating f() func#1...\n37: (1f) r2 -= r1\nmath between mem pointer and register with unbounded min value is not allowed\nprocessed 102 insns (limit 1000000)\n',False);self.assertEqual((r['own'],r['instruction']),('rejected','37'))
 def test_safe_root_survives_real_helper_refusal(self):
  text="Func#1 ('root') is safe for any args that match its prototype\nValidating helper() func#2...\n33: (85) call pc+0\nPossibly NULL pointer passed to trusted arg4\nprocessed 42 insns (limit 1000000)\n"
  r,safe=m.load_stop('root',text,False)
  self.assertEqual((r['own'],r['stop_subprogram'],r['instruction']),('admitted','helper','33'))
  self.assertEqual(safe,[('1','root')])
 def test_complete_real_load_implies_root_admission(self):
  r,_=m.load_stop('f',"Func#2 ('callee') is safe for any args that match its prototype\nprocessed 9 insns (limit 1000000)\n",True);self.assertEqual(r['own'],'admitted')
if __name__=='__main__':unittest.main()
