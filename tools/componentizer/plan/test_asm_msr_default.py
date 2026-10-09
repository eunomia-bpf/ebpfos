#!/usr/bin/env python3
"""MC default-MSR recovery controls; native/eBPF execution is a KVM test."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class DefaultMsr(unittest.TestCase):
    def lower(self,source):
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'input.ll').write_text(source)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,default<O2>,verify','-S',work/'input.ll',
                '-o',work/'output.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (work/'output.ll').read_text()
    def source(self,opcode):
        return fr'''target triple="x86_64-pc-linux-gnu"
define {{i64,i64,i64,i8,i8}} @probe(i64 %low,i64 %high,i64 %error,i32 %index) {{
%result=call {{i64,i64,i64,i8,i8}} asm sideeffect "testl %ecx,%ecx;stc;1:{opcode};xor $0,$0;jmp 4f;3:movl $$-5,${{0:k}};4:\0A.pushsection __ex_table,\22a\22\0A.balign 4\0A.long 1b-.\0A.long 3b-.\0A.long 1\0A.popsection", "={{r10}},={{ax}},={{dx}},={{@ccc}},={{@ccz}},0,1,2,{{cx}},~{{flags}}"(i64 %error,i64 %low,i64 %high,i32 %index)
ret {{i64,i64,i64,i8,i8}} %result
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"{opcode}",i32 101}}
'''
    def test_default_handler_preserves_registers_and_decoded_fixup_width(self):
        for opcode in ('rdmsr','wrmsr'):
            with self.subTest(opcode=opcode):
                output=self.lower(self.source(opcode))
                self.assertNotIn('__ex_table',output)
                self.assertIn('!ebpfos.koperation.func !',output)
                # The decoded MOV32 fixup zero-extends -EIO, unlike a safe
                # handler's full-register signed assignment.
                self.assertIn('4294967291',output)
                self.assertNotIn('sext i32',output)
                for register in ('low','high'):
                    self.assertRegex(output,rf'(?:phi i64[^\n]*\[ %{register},|insertvalue[^\n]*i64 %{register},)')
    def test_missing_descriptor_and_nondefault_handler_data_stay_unbound(self):
        for opcode in ('rdmsr','wrmsr'):
            source=self.source(opcode)
            for probe in (source.replace('i32 101','i32 0'),
                    source.replace(r'.long 1\0A',r'.long 257\0A'),
                    source.replace(r'.long 1\0A',r'.long 14\0A')):
                self.assertIn('__ex_table',self.lower(probe))
    def test_faulting_rdmsr_cannot_invent_an_output_only_register(self):
        source=self.source('rdmsr')
        source=source.replace('0,1,2,{cx}','0,{cx}')
        source=source.replace('i64 %error,i64 %low,i64 %high,i32 %index)',
            'i64 %error,i32 %index)')
        self.assertIn('__ex_table',self.lower(source))

if __name__=='__main__':unittest.main()
