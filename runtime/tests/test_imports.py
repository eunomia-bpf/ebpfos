"""Observed missing imports may select checked declarations, never invent them."""
import gzip,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.link.imports import compiled_imports,prepare_imports,select_imports,ordinary_call_abi,extend_image_catalog,kernel_directive
class Imports(unittest.TestCase):
 def test_prototype_registration_delegates_selection_to_the_tools(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);catalog=root/'catalog.def'
   original='NATIVE_FUNCTION(existing, existing, KF_SLEEPABLE)\nNATIVE_ARG(existing, 0, "arg:nonnull")\n'
   catalog.write_text(original)
   report=[dict(function=n,status='missing_checked_declaration')for n in ['ordinary','wide','missing','pending']]
   report.append(dict(function='component',status='component_body_required'))
   def register(command,**kwargs):
    self.assertEqual(Path(command[1]).read_text(),'missing\nordinary\npending\nwide\n')
    self.assertEqual(Path(command[2]).read_text(),original)
    Path(command[-1]).write_text(original+'NATIVE_FUNCTION(ordinary, ordinary, KF_DESTRUCTIVE)\n')
    return subprocess.CompletedProcess(command,0,stdout='{}',stderr='')
   with patch('runtime.link.imports.probe_call_abis',side_effect=AssertionError('registrar owns prototype lookup')),patch('runtime.link.imports.subprocess.run',side_effect=register):
    result=extend_image_catalog(catalog,root/'image',report,{'pending'},'probe','registrar',root)
   self.assertTrue(result.startswith(original));self.assertIn('ordinary, ordinary',result)
   self.assertEqual(catalog.read_text(),original)
   declarations='NATIVE_FUNCTION(wanted, provider, KF_SLEEPABLE)\nNATIVE_FUNCTION(wanted, alternate, KF_DESTRUCTIVE)\nNATIVE_ARG(provider, 0, "arg:nonnull")\n'
   selected,rows=select_imports('',declarations,[],set(),{'wanted':{'caller'}},
      component_members={'wanted'},pending_contracts={'wanted','provider'})
   self.assertIn('wanted, provider, KF_SLEEPABLE',selected)
   self.assertIn('wanted, alternate, KF_DESTRUCTIVE',selected)
   self.assertIn('NATIVE_ARG(provider, 0, "arg:nonnull")',selected)
   self.assertEqual([row['status']for row in rows],['selected','selected'])
   # Kernel compilation interprets a valid flag expression; token selection
   # must not reject its parentheses and shift before invoking the compiler.
   directive=kernel_directive('NATIVE_FUNCTION("existing", "existing", "KF_SLEEPABLE | (1 << 8)")','NATIVE_FUNCTION')
   source=root/'flags.c';binary=root/'flags'
   source.write_text('#define NATIVE_FUNCTION(a,b,flags) static unsigned a=flags;\n'
      'enum { KF_SLEEPABLE=4 };\n'+directive+'\n'
      'int main(void) { return existing==260 ? 0 : 1; }\n')
   subprocess.run(['clang-18',source,'-o',binary],check=True)
   subprocess.run([binary],check=True)
   # Register from actual compiler BTF even when the original definition is
   # init text. Eligibility belongs to the subsequent compiler/load operation.
   from tools import toolchain
   source.write_text('__attribute__((btf_decl_tag("bpf_kfunc"),section(".init.text"))) int transient(int x) { return x+1; }\n')
   btf=root/'types.o';native=root/'native.o'
   subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',source,'-o',btf],check=True)
   subprocess.run(['clang-18','-O0','-c',source,'-o',native],check=True)
   requests=root/'requests.txt';requests.write_text('transient\n')
   empty=root/'empty.def';empty.write_text('')
   registered=root/'registered.def'
   registrar=toolchain.path('test-native_set-register_boundary',jobs=4)
   result=json.loads(subprocess.check_output([registrar,requests,empty,btf,native,registered],text=True))
   self.assertEqual(result['entries'][0]['status'],'selected')
   self.assertIn('transient',registered.read_text())
 def failures(self,*names):return [[dict(function='caller',reason="libbpf: failed to find BTF for extern '"+name+"' [8] section: -2")for name in names]]
