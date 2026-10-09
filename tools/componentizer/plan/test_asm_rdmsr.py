#!/usr/bin/env python3
"""MC and exception-state controls. RDMSR execution is tested in KVM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class SafeRdmsr(unittest.TestCase):
    def test_linux_encoded_error_register_and_original_fixup(self):
        # Fixed constraints make the handler register and full-width output
        # visible. Fault AX/DX clearing and sign extension are checked in IR.
        for register,number in (('r10',10),('bx',3),('cx',1),('ax',0),('dx',2)):
            with self.subTest(register=register),tempfile.TemporaryDirectory() as directory:
                work=Path(directory)
                source=fr'''target triple="x86_64-pc-linux-gnu"
define {{i64,i64,i64,i8}} @probe(i32 %index) {{
%value=call {{i64,i64,i64,i8}} asm sideeffect "stc;1:rdmsr;xor $0,$0;2:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long {11|(number<<8)}\0A.popsection", "={{{register}}},={{ax}},={{dx}},={{@ccc}},{{cx}},~{{flags}}"(i32 %index)
ret {{i64,i64,i64,i8}} %value
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"rdmsr",i32 101}}
'''
                # AX/DX cannot have two overlapping output constraints; use
                # the same underlying output for the error on those cases.
                if number in (0,2):
                    source=source.replace('{i64,i64,i64,i8}','{i64,i64,i8}')
                    source=source.replace(f'={{{register}}},','',1).replace('xor $0,$0',f'xor ${0 if number==0 else 1},${0 if number==0 else 1}')
                for probe,accepted in ((source,True),(source.replace('i32 101','i32 0'),False),
                        (source.replace(f'.long {11|(number<<8)}\\0A','.long 9\\0A'),False),
                        (source.replace(f'.long {11|(number<<8)}\\0A',f'.long {0x1000|11|(number<<8)}\\0A'),False),
                        (source.replace(f'.long {11|(number<<8)}\\0A','.long 1035\\0A'),False),
                        (source.replace(f'.long {11|(number<<8)}\\0A','.long 1291\\0A'),False)):
                    (work/'input.ll').write_text(probe)
                    result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                        '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    output=(work/'output.ll').read_text()
                    if accepted:
                        self.assertNotIn(' asm sideeffect "stc',output)
                        self.assertIn('asm.msr.recovery',output)
                        self.assertIn('sext i32',output)
                        self.assertIn('!{i32 1, i32 4, i1 true}',output)
                    else:self.assertIn('__ex_table',output)

    def test_unprotected_rdmsr_remains_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory)
            (work/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\ndefine i32 @probe(i32 %index) {\n %v=call i32 asm sideeffect "rdmsr", "={ax},{cx},~{dx}"(i32 %index)\n ret i32 %v\n}\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"rdmsr",i32 101}\n')
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('"rdmsr"',(work/'output.ll').read_text())

if __name__=='__main__':unittest.main()
