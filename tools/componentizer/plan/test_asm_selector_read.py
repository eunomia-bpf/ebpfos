#!/usr/bin/env python3
"""MC selector-read controls; placeholder descriptor IDs are never loaded."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()
SEGMENTS=('cs','ss','ds','es','fs','gs')

class SelectorRead(unittest.TestCase):
    def lower(self,segment,bindings=True,sideeffect=True,prefix='',store=False):
        instruction=f'movl %{segment},${{0:k}}' if not store else f'movw ${{0:w}},%{segment}'
        text=fr'''target triple = "x86_64-pc-linux-gnu"
define {{i64,i8}} @read(i64 %previous) {{
 %r=call {{i64,i8}} asm {'sideeffect' if sideeffect else ''} "stc;{prefix}{instruction}", "=r,={{@ccc}},0,~{{flags}}"(i64 %previous)
 ret {{i64,i8}} %r
}}
'''
        if bindings:
            text+='!ebpfos.koperation.bindings=!{'+','.join('!'+str(i) for i in range(6))+'}\n'
            text+=''.join(f'!{i}=!{{!"read_selector_{s}",i32 {101+i}}}\n' for i,s in enumerate(SEGMENTS))
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'input.ll').write_text(text)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,default<O2>,verify','-S',p/'input.ll','-o',p/'out.ll'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (p/'out.ll').read_text()

    def test_reads_clear_high_half_and_keep_carry(self):
        for i,segment in enumerate(SEGMENTS):
            with self.subTest(segment=segment):
                out=self.lower(segment)
                self.assertNotIn('movl %'+segment,out)
                self.assertIn('!{i32 '+str(101+i)+'}',out)
                self.assertIn('4294967295',out)
                self.assertIn('i8 1',out)

    def test_unbound_nonvolatile_prefixed_and_segment_writes_refuse(self):
        for segment in SEGMENTS:
            for kwargs in ({'bindings':False},{'sideeffect':False},{'prefix':'lock;'}, {'store':True}):
                with self.subTest(segment=segment,**kwargs):
                    self.assertIn(' asm ',self.lower(segment,**kwargs))

if __name__=='__main__':unittest.main()
