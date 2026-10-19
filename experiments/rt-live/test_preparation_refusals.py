"""Keep the actual root refusal after nested emission and scratch retirement."""
import gzip,json,tempfile,unittest
from concurrent.futures import Future
from pathlib import Path
from ondemand_prepare import completed_preparations,primary_refusal_reason,refusal_details

class PreparationRefusals(unittest.TestCase):
 def setup_reports(self,root,register,abi):
  out=root/'out';build=root/'build';(out/'component').mkdir(parents=True);(build/'component').mkdir(parents=True)
  closure={'refused':[dict(function='root',status='native_entry_dependency',dependencies=[dict(function='root',status='needs_register_abi_lowering')])]}
  (out/'component/closure-selection.json.gz').write_bytes(gzip.compress(json.dumps(closure).encode()))
  (build/'component/register-report-0.json').write_text(json.dumps(register))
  (build/'component/abi-selection-0.json').write_text(json.dumps(dict(functions=abi)))
  return out,build
 def test_real_register_limit_survives_generic_closure_and_retirement(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);out,build=self.setup_reports(root,[dict(function='root',status='native_register_limit')],[dict(function='root',status='needs_register_abi_lowering')])
   (build/'scratch.bc').write_bytes(b'compiler scratch')
   detail=refusal_details(out,'root',build);self.assertEqual(primary_refusal_reason(detail),'emit: native_register_limit')
   job=Future();job.set_result(dict(status='native',diagnostic=detail));list(completed_preparations({job:'build'},root,True))
   self.assertFalse((build/'scratch.bc').exists())
   self.assertEqual(refusal_details(out,'root',build),detail)
 def test_abi_reason_used_when_register_restore_succeeded(self):
  with tempfile.TemporaryDirectory()as temporary:
   out,build=self.setup_reports(Path(temporary),[dict(function='root',status='registers_restored')],[dict(function='root',status='logical_argument_layout')])
   self.assertEqual(primary_refusal_reason(refusal_details(out,'root',build)),'emit: logical_argument_layout')
 def test_helper_refusal_is_not_reported_as_root_abi(self):
  with tempfile.TemporaryDirectory()as temporary:
   out,build=self.setup_reports(Path(temporary),[dict(function='helper',status='native_register_limit')],[dict(function='helper',status='logical_argument_layout')])
   detail=refusal_details(out,'root',build);self.assertNotIn('register_refusals',detail);self.assertNotIn('abi_refusals',detail)
   self.assertEqual(primary_refusal_reason(detail),'emit: native_entry_dependency')
 def test_no_structured_refusal_keeps_original_error(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);self.assertIsNone(refusal_details(root,'root'));self.assertIsNone(primary_refusal_reason({}))

if __name__=='__main__':unittest.main()
