"""Observed missing imports may select checked declarations, never invent them."""
import gzip,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.link.imports import compiled_imports,prepare_imports,select_imports,ordinary_call_abi,extend_image_catalog
class Imports(unittest.TestCase):
 def test_prototype_registration_delegates_abi_support_and_keeps_pending_contracts(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);catalog=root/'catalog.def'
   original='NATIVE_FUNCTION(existing, existing, KF_SLEEPABLE)\nNATIVE_ARG(existing, 0, "arg:nonnull")\n'
   catalog.write_text(original)
   report=[dict(function=n,status='missing_checked_declaration')for n in ['ordinary','wide','missing','pending']]
   report.append(dict(function='component',status='component_body_required'))
   def probe(tool,image,names,receipt):
    self.assertEqual(names,{'ordinary','wide','missing'})
    return {n:dict(status='abi_shape',abi_signature=s)for n,s in [
        ('ordinary','i32 (ptr)'),('wide','void (ptr, ptr, ptr, ptr, ptr, ptr)')]}
   def register(command,**kwargs):
    self.assertEqual(Path(command[1]).read_text(),'ordinary\nwide\n')
    self.assertEqual(Path(command[2]).read_text(),original)
    Path(command[-1]).write_text(original+'NATIVE_FUNCTION(ordinary, ordinary, KF_DESTRUCTIVE)\n')
    return subprocess.CompletedProcess(command,0,stdout='{}',stderr='')
   with patch('runtime.link.imports.probe_call_abis',side_effect=probe),patch('runtime.link.imports.subprocess.run',side_effect=register):
    result=extend_image_catalog(catalog,root/'image',report,{'pending'},'probe','registrar',root)
   self.assertTrue(result.startswith(original));self.assertIn('ordinary, ordinary',result)
   self.assertEqual(catalog.read_text(),original)
 def failures(self,*names):return [[dict(function='caller',reason="libbpf: failed to find BTF for extern '"+name+"' [8] section: -2")for name in names]]
