"""Observed missing imports may select checked declarations, never invent them."""
import unittest
from runtime.imports import select_imports
class Imports(unittest.TestCase):
 def failures(self,*names):return [[dict(function='caller',reason="libbpf: failed to find BTF for extern '"+name+"' [8] section: -2")for name in names]]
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
 def test_only_actual_missing_imports_are_selected_and_roots_are_deduplicated(self):
  failures=self.failures('selected','selected');failures[0]+=[dict(function='other',reason='R1 invalid mem access'),dict(function='other',reason='missing_native_entry')]
  result,rows=select_imports('','NATIVE_FUNCTION(selected, selected, 0)\nNATIVE_FUNCTION(other, other, 0)\n',failures,{'selected','other'})
  self.assertEqual(len(rows),1);self.assertEqual(rows[0]['affected'],1);self.assertNotIn('other',result)
if __name__=='__main__':unittest.main()
