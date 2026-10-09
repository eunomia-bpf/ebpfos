#!/usr/bin/env python3
"""MC binding and flag-contract controls for one unlocked memory AND/OR."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class MemoryLogical(unittest.TestCase):
    def lower(self,source):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'input.ll').write_text('target triple="x86_64-pc-linux-gnu"\n'+source)
            r=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,default<O2>,verify','-S',p/'input.ll','-o',p/'output.ll'],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr);return (p/'output.ll').read_text()
    def test_width_immediates_registers_and_missing_descriptors(self):
        for bits,suffix,maskbits in ((8,'b',32),(16,'w',32),(32,'l',32),(64,'q',64)):
            for operation in ('and','or'):
                with self.subTest(bits=bits,operation=operation):
                    binding=f'!ebpfos.koperation.bindings=!{{!0}}\n!0=!{{!"local_{operation}{bits}",i32 101}}\n'
                    immediate=f'''define void @probe(ptr %p) {{
call void asm sideeffect "{operation}{suffix} $$-128,$0", "=*m,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,ptr elementtype(i{bits}) %p)
ret void
}}
'''+binding
                    register=f'''define void @probe(ptr %p,i{bits} %mask) {{
call void asm sideeffect "{operation}{suffix} $1,$0", "=*m,r,*m,~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %mask,ptr elementtype(i{bits}) %p)
ret void
}}
'''+binding
                    for source in (immediate,register):
                        output=self.lower(source)
                        self.assertNotIn(f'"{operation}{suffix}',output)
                        self.assertIn('!ebpfos.koperation.func !',output)
                        self.assertIn(f'!{{i32 0, i32 {bits//8}, i1 true}}',output)
                        self.assertNotIn(f'load volatile i{bits}',output)
                        self.assertNotIn('freeze',output)
                        self.assertIn(f'"{operation}{suffix}',self.lower(source.replace('i32 101','i32 0')))
    def test_observed_flags_need_the_instruction_result(self):
        binding='!ebpfos.koperation.bindings=!{!0}\n!0=!{!"local_or8",i32 101}\n'
        def source(condition,mask):
            return f'''define i8 @probe(ptr %p) {{
%flag=call i8 asm sideeffect "orb $${mask},$0", "=*m,={{@cc{condition}}},*m,~{{flags}}"(ptr elementtype(i8) %p,ptr elementtype(i8) %p)
ret i8 %flag
}}
'''+binding
        for condition,result in (('b',0),('o',0),('no',1),('z',0)):
            output=self.lower(source(condition,1));self.assertNotIn('"orb',output);self.assertIn(f'ret i8 {result}',output)
        # A definite result can determine flags without rereading shared memory.
        for condition,result in (('s',1),('z',0),('p',1),('l',1),('le',1)):
            output=self.lower(source(condition,-1));self.assertNotIn('"orb',output);self.assertIn(f'ret i8 {result}',output)
        for condition in ('s','p','l','le'):
            self.assertIn('"orb',self.lower(source(condition,1)))
    def test_segment_lock_and_unknown_opcode_are_not_ordinary_updates(self):
        binding='!ebpfos.koperation.bindings=!{!0}\n!0=!{!"local_or8",i32 101}\n'
        for assembly in ('lock orb $$1,$0','orb $$1,%gs:$0','xorb $$1,$0'):
            source=f'''define void @probe(ptr %p) {{
call void asm sideeffect "{assembly}", "=*m,*m,~{{flags}}"(ptr elementtype(i8) %p,ptr elementtype(i8) %p)
ret void
}}
'''+binding
            self.assertIn(' asm sideeffect ',self.lower(source))

if __name__=='__main__':unittest.main()
