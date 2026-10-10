#!/usr/bin/env python3
"""MC controls for a current-CR3 reload in one source asm site."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class ReloadPair(unittest.TestCase):
    def lower(self,body,clobber='rax',binding=101,sideeffect=True):
        source=f'''target triple="x86_64-pc-linux-gnu"
define i64 @probe() {{
 call void asm {'sideeffect' if sideeffect else ''} "{body}", "~{{{clobber}}},~{{memory}},~{{flags}}"()
 ret i64 0
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"reload_cr3",i32 {binding}}}
'''
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder);(work/'input.ll').write_text(source)
            p=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            return (work/'output.ll').read_text()

    def test_all_general_register_temporaries_except_stack_pointer(self):
        for reg in ('rax','rcx','rdx','rbx','rbp','rsi','rdi',*(f'r{i}' for i in range(8,16))):
            with self.subTest(reg=reg):
                ir=self.lower(f'mov %cr3,%{reg};mov %{reg},%cr3',reg)
                self.assertNotIn('mov %cr3',ir)
                self.assertIn('!ebpfos.koperation.func !',ir)
                self.assertIn('ret i64 0',ir)

    def test_other_sources_writes_and_extra_instructions_remain_open(self):
        for body in ('mov %cr4,%rax;mov %rax,%cr3',
                     'mov %cr3,%rax;mov %rax,%cr4',
                     'mov %cr3,%rax;mov %rbx,%cr3',
                     'mov %cr3,%rax;xor %rax,%rax;mov %rax,%cr3',
                     'mov %cr3,%rax;nop;mov %rax,%cr3',
                     'mov %cr3,%rax;mov %rax,%cr3;nop',
                     'mov %rax,%cr3',
                     'mov %cr3,%rsp;mov %rsp,%cr3',
                     'mov %cr3,%rax;mov %rax,%cr3\\0A.pushsection __ex_table,\\22a\\22\\0A.long 0,0,1\\0A.popsection'):
            with self.subTest(body=body):
                ir=self.lower(body,'rsp' if '%rsp' in body else 'rax')
                self.assertNotIn('!ebpfos.koperation.func !',ir)
                self.assertIn(' asm ',ir)

    def test_descriptor_clobber_and_side_effect_contract_are_required(self):
        body='mov %cr3,%rax;mov %rax,%cr3'
        for kwargs in ({'binding':0},{'clobber':'rbx'},{'sideeffect':False}):
            with self.subTest(kwargs=kwargs):
                ir=self.lower(body,**kwargs)
                self.assertIn('mov %cr3',ir)
                self.assertNotIn('!ebpfos.koperation.func !',ir)

if __name__=='__main__': unittest.main()
