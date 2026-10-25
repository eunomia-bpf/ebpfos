"""Observed missing imports may select checked declarations, never invent them."""
import gzip,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from runtime.link.imports import compiled_imports,prepare_imports,select_imports,ordinary_call_abi,extend_image_catalog
class Imports(unittest.TestCase):
 def test_prototype_registration_excludes_nonordinary_and_pending_contracts(self):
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
    self.assertEqual(Path(command[1]).read_text(),'ordinary\n')
    self.assertEqual(Path(command[2]).read_text(),original)
    Path(command[-1]).write_text(original+'NATIVE_FUNCTION(ordinary, ordinary, KF_DESTRUCTIVE)\n')
    return subprocess.CompletedProcess(command,0,stdout='{}',stderr='')
   with patch('runtime.link.imports.probe_call_abis',side_effect=probe),patch('runtime.link.imports.subprocess.run',side_effect=register):
    result=extend_image_catalog(catalog,root/'image',report,{'pending'},'probe','registrar',root)
   self.assertTrue(result.startswith(original));self.assertIn('ordinary, ordinary',result)
   self.assertEqual(catalog.read_text(),original)
 def test_image_symbol_alone_cannot_request_a_new_prototype(self):
  with self.assertRaisesRegex(ValueError,'BTF function probe'):
   extend_image_catalog(None,None,[],set(),None,'registrar',None)
 def test_ordinary_call_transport_does_not_promote_other_native_abis(self):
  for signature in ['void ()','ptr (ptr, i32)','i64 (i1, i8, i16, i32, i64)']:
   self.assertTrue(ordinary_call_abi(dict(status='abi_shape',abi_signature=signature)))
  for signature in ['void (ptr, ptr, ptr, ptr, ptr, ptr)','i128 ()','double (ptr)',
                    'void (ptr, ...)','void (void)']:
   self.assertFalse(ordinary_call_abi(dict(status='abi_shape',abi_signature=signature)))
  self.assertFalse(ordinary_call_abi(dict(status='missing_function',abi_signature='void ()')))
 def test_source_admission_receipts_keep_nested_missing_extern_diagnostics(self):
  diagnostic="libbpf: failed to find BTF for extern 'lock' [9] section: -2"
  failures=[[dict(function='changed',version='fix',verdict=dict(
      verifier_message=diagnostic,load_verifier_message=diagnostic,libbpf_log=diagnostic))]]
  catalog='NATIVE_FUNCTION(lock, lock, KF_SLEEPABLE)\nNATIVE_ARG(lock, 0, "arg:nonnull")\n'
  result,rows=select_imports('',catalog,failures,{'lock'})
  self.assertEqual(len(rows),1)
  self.assertEqual(rows[0]['roots'],'changed')
  self.assertEqual(rows[0]['affected'],1)
  self.assertEqual(rows[0]['status'],'selected')
  self.assertIn('NATIVE_ARG(lock, 0, "arg:nonnull")',result)
 def test_source_receipts_do_not_invent_missing_contracts_or_image_code(self):
  failures=[[dict(function='changed',verdict=dict(
      libbpf_log="failed to find BTF for extern 'unknown'\nfailed to find BTF for extern 'absent'"))]]
  result,rows=select_imports('','NATIVE_FUNCTION(absent, absent, 0)\n',failures,{'unknown'})
  self.assertEqual({r['function']:r['status']for r in rows},
      {'unknown':'missing_checked_declaration','absent':'checked_provider_not_in_current_image'})
  self.assertNotIn('NATIVE_FUNCTION',result)
 def test_unmodeled_source_contract_withholds_source_or_adapter_without_rewriting_base(self):
  base='NATIVE_FUNCTION(existing, existing, KF_SLEEPABLE)\n'
  catalog=('NATIVE_FUNCTION(lock, checked_lock, KF_SLEEPABLE)\n'
           'NATIVE_ARG(checked_lock, 0, "arg:nonnull")\n'
           'NATIVE_FUNCTION(unlock, checked_unlock, KF_DESTRUCTIVE)\n'
           'NATIVE_FUNCTION(ordinary, ordinary, KF_SLEEPABLE)\n')
  result,rows=select_imports(base,catalog,self.failures('lock','unlock','ordinary','existing'),
      {'checked_lock','checked_unlock','ordinary','existing'},pending_contracts={'lock','checked_unlock','existing'})
  self.assertEqual({r['function']:r['status']for r in rows},dict(existing='already_declared',lock='source_context_contract_pending',ordinary='selected',unlock='source_context_contract_pending'))
  self.assertEqual(result,base+'\nNATIVE_FUNCTION(ordinary, ordinary, KF_SLEEPABLE)\n')
 def test_image_functions_expose_uncatalogued_later_calls_without_data_or_contracts(self):
  with tempfile.TemporaryDirectory()as directory:
   root=Path(directory);source=root/'caller.c';obj=root/'caller.o';native=root/'native.c';image=root/'native.o'
   source.write_text('extern void first(void), hidden_later(void); extern unsigned data; unsigned caller(void) { first(); hidden_later(); return data; }')
   native.write_text('void first(void) {} void hidden_later(void) {} unsigned data;')
   for code,output in [(source,obj),(native,image)]:
    subprocess.run(['clang-18','-O2','-c',str(code),'-o',str(output)],check=True,capture_output=True)
   base=root/'base.def';base.write_text('');catalog=root/'catalog.def'
   catalog.write_text('NATIVE_FUNCTION(first, first, KF_SLEEPABLE)\n')
   receipt=root/'compiled.json';receipt.write_text(json.dumps([dict(function='caller',ready=True,object=str(obj))]))
   failures=root/'prepared.json';failures.write_text(json.dumps(self.failures('first')[0]))
   out=root/'out';selected=prepare_imports(base,catalog,[failures],image,out,[receipt])
   import csv
   with(out/'refusals.csv').open()as stream:actual={row['function']:row for row in csv.DictReader(stream)}
   self.assertEqual(set(actual),{'first','hidden_later'})
   self.assertEqual(actual['hidden_later']['status'],'missing_checked_declaration')
   self.assertEqual(actual['first']['status'],'selected')
   self.assertIn('KF_SLEEPABLE',selected.read_text())
   self.assertNotIn('hidden_later',selected.read_text())
   self.assertNotIn('data',selected.read_text())
   context=root/'contexts.json.gz';context.write_bytes(gzip.compress(json.dumps(dict(pending_native_contracts=[dict(function='first',registration_permitted=False)])).encode()))
   checked=prepare_imports(base,catalog,[failures],image,root/'checked',[receipt],[context])
   self.assertNotIn('NATIVE_FUNCTION',checked.read_text())
   with(root/'checked/refusals.csv').open()as stream:pending={row['function']:row for row in csv.DictReader(stream)}
   self.assertEqual(pending['first']['status'],'source_context_contract_pending')
   self.assertEqual(pending['hidden_later']['status'],'missing_checked_declaration')
 def failures(self,*names):return [[dict(function='caller',reason="libbpf: failed to find BTF for extern '"+name+"' [8] section: -2")for name in names]]
 def test_quoted_compiler_catalog_produces_kernel_macro_tokens(self):
  catalog=('NATIVE_FUNCTION("copy", "checked_copy", "KF_SLEEPABLE | KF_RET_NULL")\n'
           'NATIVE_ARG("copy", "0", "arg:sz:1")\n'
           'NATIVE_POINTEE_TAG("checked_copy", "0", "user")\n'
           'NATIVE_ALIAS("copy", "checked_copy")\n'
           'NATIVE_PROTOTYPE("copy")\n')
  result,rows=select_imports('',catalog,self.failures('copy'),{'checked_copy'})
  self.assertEqual(rows[0]['status'],'selected')
  self.assertIn('NATIVE_FUNCTION(copy, checked_copy, KF_SLEEPABLE | KF_RET_NULL)',result)
  self.assertIn('NATIVE_ARG(copy, 0, "arg:sz:1")',result)
  self.assertIn('NATIVE_POINTEE_TAG(checked_copy, 0, "user")',result)
  self.assertIn('NATIVE_ALIAS(copy, checked_copy)',result)
  self.assertIn('NATIVE_PROTOTYPE(copy)',result)
  # The actual failure was a kernel macro token-paste error,not a compiler
  # reader error. Exercise that C preprocessor operation too.
  with tempfile.TemporaryDirectory()as directory:
   source=Path(directory)/'catalog.c'
   source.write_text('enum { KF_SLEEPABLE = 1, KF_RET_NULL = 2 };\n'
                     '#define NATIVE_FUNCTION(s,n,f) int binding_##n = f;\n'
                     '#define NATIVE_ARG(n,i,t) const char *tag_##n##_##i = t;\n'
                     '#define NATIVE_POINTEE_TAG(n,i,t) const char *pointee_##n##_##i = t;\n'
                     '#define NATIVE_ALIAS(s,n)\n#define NATIVE_PROTOTYPE(s)\n'+result)
   subprocess.run(['clang-18','-Werror','-fsyntax-only',str(source)],capture_output=True,check=True)

 def test_whole_contract_is_retained_with_existing_provider(self):
  base='NATIVE_FUNCTION(old, old, 0)\n';catalog='NATIVE_FUNCTION(copy, checked_copy, KF_SLEEPABLE | KF_RET_NULL)\nNATIVE_ARG(copy, 0, "arg:sz:1")\nNATIVE_ARG(checked_copy, 0, "arg:readonly")\nNATIVE_POINTEE_TAG(copy, 0, "user")\nNATIVE_ALIAS(copy, checked_copy)\nNATIVE_FUNCTION(other, other, 0)\nNATIVE_ARG(other, 0, "arg:trusted")\n'
  result,rows=select_imports(base,catalog,self.failures('copy'),{'checked_copy'})
  self.assertEqual(result,base+'\n'+catalog[:catalog.index('NATIVE_FUNCTION(other')]);self.assertEqual(rows[0]['status'],'selected')
 def test_missing_ambiguous_and_absent_providers_remain_explicit(self):
  catalog='NATIVE_FUNCTION(ambiguous, one, 0)\nNATIVE_FUNCTION(ambiguous, two, 0)\nNATIVE_FUNCTION(adapted, absent_adapter, KF_SLEEPABLE)\n'
  result,rows=select_imports('',catalog,self.failures('absent','ambiguous','adapted'),{'one','two'})
  self.assertNotIn('NATIVE_FUNCTION',result);self.assertEqual({v['function']:v['status']for v in rows},{'absent':'missing_checked_declaration','ambiguous':'ambiguous_checked_declaration','adapted':'checked_provider_not_in_current_image'})
 def test_already_declared_is_not_replaced_or_relaxed(self):
  base='NATIVE_FUNCTION(copy, copy, KF_SLEEPABLE)\n';result,rows=select_imports(base,'NATIVE_FUNCTION(copy, copy, 0)\n',self.failures('copy'),{'copy'})
  self.assertIn('KF_SLEEPABLE',result);self.assertNotIn(', 0)',result);self.assertEqual(rows[0]['status'],'already_declared')
 def test_import_of_an_existing_physical_adapter_retains_its_original_contract(self):
  base='NATIVE_FUNCTION(source, checked_source, KF_SLEEPABLE)\nNATIVE_ARG(checked_source, 0, "arg:nonnull")\n'
  result,rows=select_imports(base,'',self.failures('checked_source'),{'checked_source'})
  self.assertEqual(rows[0]['status'],'already_declared');self.assertEqual(result.strip(),base.strip())
 def test_verifier_registration_refusals_keep_contracts_and_existing_restrictions(self):
  base='NATIVE_FUNCTION(restricted, restricted, KF_SLEEPABLE)\n'
  catalog=('NATIVE_FUNCTION(ps2_command, ps2_command, KF_DESTRUCTIVE | KF_SLEEPABLE)\n'
           'NATIVE_ARG(ps2_command, 0, "arg:nonnull")\n'
           'NATIVE_FUNCTION(restricted, restricted, 0)\n'
           'NATIVE_FUNCTION(absent, absent, 0)\n')
  failures=[[dict(function='first',reason='calling kernel function ps2_command is not allowed'),
             dict(function='second',reason='calling kernel function ps2_command is not allowed'),
             dict(function='first',reason='calling kernel function restricted is not allowed'),
             dict(function='first',reason='calling kernel function absent is not allowed'),
             dict(function='first',reason='calling kernel function unknown is not allowed')]]
  result,rows=select_imports(base,catalog,failures,{'ps2_command','restricted'})
  actual={row['function']:row for row in rows}
  self.assertEqual(actual['ps2_command']['status'],'selected')
  self.assertEqual(actual['ps2_command']['affected'],2)
  self.assertIn('KF_DESTRUCTIVE | KF_SLEEPABLE',result)
  self.assertIn('NATIVE_ARG(ps2_command, 0, "arg:nonnull")',result)
  self.assertEqual(actual['restricted']['status'],'already_declared')
  self.assertEqual(result.count('NATIVE_FUNCTION(restricted,'),1)
  self.assertIn(base,result)
  self.assertEqual(actual['absent']['status'],'checked_provider_not_in_current_image')
  self.assertEqual(actual['unknown']['status'],'missing_checked_declaration')
 def test_only_actual_missing_imports_are_selected_and_roots_are_deduplicated(self):
  failures=self.failures('selected','selected');failures[0]+=[dict(function='other',reason='R1 invalid mem access'),dict(function='other',reason='missing_native_entry')]
  result,rows=select_imports('','NATIVE_FUNCTION(selected, selected, 0)\nNATIVE_FUNCTION(other, other, 0)\n',failures,{'selected','other'})
  self.assertEqual(len(rows),1);self.assertEqual(rows[0]['affected'],1);self.assertNotIn('other',result)
 def test_compiled_elf_exposes_import_after_first_load_error(self):
  with tempfile.TemporaryDirectory()as directory:
   out=Path(directory);source=out/'caller.c';obj=out/'caller.o'
   source.write_text('extern void first(void), later(void), present(void), unknown(void); extern unsigned data; unsigned caller(void) { first(); later(); present(); unknown(); return data; }')
   subprocess.run(['clang-18','-O2','-c',str(source),'-o',str(obj)],check=True,capture_output=True)
   receipt=out/'verified.json';receipt.write_text(json.dumps([dict(function='caller',ready=True,object=str(obj)),dict(function='failed',ready=False,object='absent',component_closure=True)]))
   base='NATIVE_FUNCTION(present, present, KF_SLEEPABLE)\n'
   catalog='NATIVE_FUNCTION(first, first, 0)\nNATIVE_FUNCTION(later, later, KF_SLEEPABLE)\nNATIVE_ARG(later, 0, "arg:readonly")\nNATIVE_FUNCTION(present, present, 0)\n'
   imports,members=compiled_imports([receipt],base,catalog,out)
   self.assertEqual(imports,{'first':{'caller'},'later':{'caller'}})
   self.assertEqual(members,{'failed'})
   result,rows=select_imports(base,catalog,self.failures('first'),{'first','later','present'},imports)
   self.assertEqual({v['function']for v in rows},{'first','later'})
   self.assertIn('NATIVE_ARG(later, 0, "arg:readonly")',result)
   self.assertIn('NATIVE_FUNCTION(present, present, KF_SLEEPABLE)',result)
   self.assertNotIn('unknown',result);self.assertNotIn('data',result)
 def test_unreadable_compiled_object_is_build_failure(self):
  with tempfile.TemporaryDirectory()as directory:
   out=Path(directory);receipt=out/'verified.json';receipt.write_text(json.dumps([dict(function='caller',ready=True,object=str(out/'absent.o'))]))
   with self.assertRaises(subprocess.CalledProcessError):compiled_imports([receipt],'','NATIVE_FUNCTION(call, call, 0)\n',out)
   rows=json.loads(gzip.decompress((out/'object-imports.json.gz').read_bytes()))
   self.assertNotEqual(rows[0]['rc'],0)
 def test_component_member_cannot_become_native_forwarding(self):
  catalog='NATIVE_FUNCTION(internal, internal, KF_SLEEPABLE)\nNATIVE_FUNCTION(outside, outside, 0)\n'
  result,rows=select_imports('',catalog,self.failures('internal'),{'internal','outside'},dict(outside={'caller'},internal={'caller'}),{'internal','caller'})
  self.assertNotIn('NATIVE_FUNCTION(internal',result);self.assertIn('NATIVE_FUNCTION(outside',result)
  self.assertEqual({r['function']:r['status']for r in rows},{'internal':'component_body_required','outside':'selected'})
if __name__=='__main__':unittest.main()
