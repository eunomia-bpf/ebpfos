#!/usr/bin/env python3
"""MC controls for Linux safe-WRMSR recovery; execution evidence is in KVM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class SafeWrmsr(unittest.TestCase):
    def lower(self,source):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\n'+source)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,verify','-S',p/'input.ll','-o',p/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (p/'output.ll').read_text()
    def source(self,register,number):
        # Each full register is both an input and an output. The native
        # handler changes only the encoded error register on failure.
        outputs=['ax','dx','cx'];inputs=['%low','%high','%index']
        if register not in outputs:outputs.insert(0,register);inputs.insert(0,'%error')
        result='{'+','.join('i64' for _ in outputs)+',i8}'
        constraints=','.join('={'+r+'}' for r in outputs)+',={@ccc},'+','.join(str(i) for i in range(len(outputs)))+',~{flags}'
        arguments=','.join('i64 '+v for v in inputs)
        return fr'''define {result} @probe(i64 %index,i64 %low,i64 %high,i64 %error) {{
%value=call {result} asm sideeffect "stc;1:wrmsr;2:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long {10|(number<<8)}\0A.popsection", "{constraints}"({arguments})
ret {result} %value
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"wrmsr",i32 101}}
'''
    def test_register_and_flag_transfers(self):
        for register,number in (('r10',10),('bx',3),('cx',1),('ax',0),('dx',2)):
            with self.subTest(register=register):
                source=self.source(register,number);out=self.lower(source)
                self.assertNotIn('__ex_table',out)
                self.assertIn('asm.msr.recovery',out)
                self.assertIn('sext i32',out)
                # Low/high/index values survive except the selected error
                # output; compare this against RDMSR's full AX/DX clearing.
                self.assertIn('%low',out);self.assertIn('%high',out)
                self.assertNotIn('asm.msr.error',out)
                self.assertNotIn('!ebpfos.koperation.memory',out)
    def test_descriptor_handler_and_execution_stack_controls(self):
        source=self.source('r10',10);data=10|(10<<8)
        for probe in (source.replace('i32 101','i32 0'),
                source.replace(f'.long {data}\\0A','.long 8\\0A'),
                source.replace(f'.long {data}\\0A',f'.long {data|0x1000}\\0A'),
                source.replace(f'.long {data}\\0A',f'.long {10|(4<<8)}\\0A'),
                source.replace(f'.long {data}\\0A',f'.long {10|(5<<8)}\\0A')):
            self.assertIn('__ex_table',self.lower(probe))
    def test_unprotected_write_remains_unavailable(self):
        source='''define void @probe(i32 %index,i32 %low,i32 %high) {
call void asm sideeffect "wrmsr", "{cx},{ax},{dx},~{flags}"(i32 %index,i32 %low,i32 %high)
ret void
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"wrmsr",i32 101}
'''
        self.assertIn('"wrmsr"',self.lower(source))

if __name__=='__main__':unittest.main()
