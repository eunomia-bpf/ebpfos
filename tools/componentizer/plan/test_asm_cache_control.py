#!/usr/bin/env python3
"""Host controls; fixture descriptor IDs are never used for a load."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class CacheControl(unittest.TestCase):
    def lower(self, opcode, qualifiers='sideeffect', bindings=True):
        text=f'''target triple = "x86_64-pc-linux-gnu"
define i8 @probe() {{
 %flags=call i8 asm {qualifiers} "cmpq %rax,%rax; {opcode}", "={{@ccc}},~{{flags}},~{{rax}},~{{memory}}"()
 ret i8 %flags
}}
'''
        if bindings:
            text+='''!ebpfos.koperation.bindings=!{!0,!1}
!0=!{!"wbinvd",i32 1234}
!1=!{!"wbnoinvd",i32 1235}
'''
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text(text)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,default<O2>,verify','-S',work/'input.ll',
                '-o',work/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (work/'output.ll').read_text()

    def test_distinct_opcodes_keep_the_effect_when_flags_fold(self):
        for opcode,descriptor in [('wbinvd',1234),('wbnoinvd',1235)]:
            with self.subTest(opcode=opcode):
                output=self.lower(opcode)
                self.assertNotIn('cmpq',output)
                self.assertIn('!ebpfos.koperation.func',output)
                self.assertIn('!{i32 '+str(descriptor)+'}',output)
                self.assertIn('ret i8 0',output)

    def test_missing_descriptor_retains_assembly(self):
        for opcode in ('wbinvd','wbnoinvd'):
            output=self.lower(opcode,bindings=False)
            self.assertIn(opcode,output)
            self.assertIn(' asm ',output)

    def test_non_sideeffect_source_is_refused(self):
        for opcode in ('wbinvd','wbnoinvd'):
            output=self.lower(opcode,qualifiers='')
            self.assertIn(' asm ',output)


if __name__=='__main__':
    unittest.main()
