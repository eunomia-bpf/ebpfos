"""Finishing one implementation must not delete another implementation's input."""
from concurrent.futures import Future
from pathlib import Path
import tempfile,unittest
from ondemand_prepare import completed_preparations


class PreparationVersions(unittest.TestCase):
 def test_same_function_versions_keep_the_unfinished_compiler_input(self):
  with tempfile.TemporaryDirectory()as temporary:
   work=Path(temporary)
   for ident in ['1','2']:
    directory=work/ident;directory.mkdir()
    (directory/'component-null-uses-0.bc').write_bytes(b'actual pending input '+ident.encode())
    (directory/'component-final.bc').write_bytes(b'final '+ident.encode())
   first,second=Future(),Future()
   first.set_result(dict(function='__x64_sys_getgroups',status='emitted'))
   results=completed_preparations({first:'1',second:'2'},work,True)
   self.assertEqual(next(results)['status'],'emitted')
   self.assertFalse((work/'1/component-null-uses-0.bc').exists())
   self.assertEqual((work/'2/component-null-uses-0.bc').read_bytes(),b'actual pending input 2')
   second.set_result(dict(function='__x64_sys_getgroups',status='emitted'))
   self.assertEqual(next(results)['status'],'emitted')
   self.assertFalse((work/'2/component-null-uses-0.bc').exists())
   self.assertTrue(all((work/ident/'component-final.bc').exists()for ident in ['1','2']))

 def test_retaining_intermediates_keeps_all_versions(self):
  with tempfile.TemporaryDirectory()as temporary:
   work=Path(temporary);(work/'1').mkdir();source=work/'1/pending.bc';source.write_bytes(b'input')
   job=Future();job.set_result(dict(function='body',status='native'))
   self.assertEqual(len(list(completed_preparations({job:'1'},work,False))),1)
   self.assertEqual(source.read_bytes(),b'input')


if __name__=='__main__':unittest.main()
