#!/usr/bin/env python3
"""Host controls for memory CMOV's unconditionally executed source load."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class CmovAccess(unittest.TestCase):
    def lower(self, bits, predicate, source='($1)', qualifier=''):
        suffix={16:'w',32:'l',64:'q'}[bits]
        modifier={16:'w',32:'k',64:'q'}[bits]
        compare='cmpq $2,$2' if predicate=='false' else 'cmpq $$1,$2'
        body=f'''target triple = "x86_64-pc-linux-gnu"
define i64 @probe(ptr %p,i64 %old) {{
 %v=call i64 asm {qualifier} "{compare}; cmovne{suffix} {source},${{0:{modifier}}}", "=r,r,r,0,~{{flags}}"(ptr %p,i64 0,i64 %old)
 ret i64 %v
}}
'''
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text(body)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,default<O2>,verify','-S',work/'input.ll',
                '-o',work/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (work/'output.ll').read_text()

    def test_false_memory_predicate_keeps_the_source_access(self):
        for bits in (16,32,64):
            with self.subTest(bits=bits):
                output=self.lower(bits,'false')
                self.assertNotIn(' asm ',output)
                self.assertIn(f'load volatile i{bits}',output)
                self.assertNotIn('br i1',output)

    def test_true_and_side_effecting_forms_keep_one_access(self):
        for predicate in ('true','false'):
            for qualifier in ('','sideeffect'):
                with self.subTest(predicate=predicate,qualifier=qualifier):
                    output=self.lower(64,predicate,qualifier=qualifier)
                    self.assertEqual(output.count('load volatile i64'),1)

    def test_register_source_creates_no_memory_effect(self):
        output=self.lower(64,'false',source='$2')
        self.assertNotIn('load ',output)
        self.assertNotIn(' asm ',output)


if __name__=='__main__':
    unittest.main()
