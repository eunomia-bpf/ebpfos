#!/usr/bin/env python3
"""MC controls for FS-base reads; placeholder IDs are never loaded."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class FsbaseRead(unittest.TestCase):
    def lower(self,width,bindings=True,sideeffect=True,prefix=''):
        part='k' if width==32 else 'q'
        source=fr'''target triple = "x86_64-pc-linux-gnu"
define {{i64,i8}} @read(i64 %previous) {{
 %r=call {{i64,i8}} asm {'sideeffect' if sideeffect else ''} "stc;{prefix}rdfsbase ${{0:{part}}}", "=r,={{@ccc}},0,~{{flags}}"(i64 %previous)
 ret {{i64,i8}} %r
}}
'''
        if bindings:source+='''!ebpfos.koperation.bindings=!{!0,!1}
!0=!{!"rdfsbase32",i32 101}
!1=!{!"rdfsbase64",i32 102}
'''
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'input.ll').write_text(source)
            r=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,default<O2>,verify','-S',work/'input.ll',
                '-o',work/'output.ll'],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            return (work/'output.ll').read_text()

    def test_destination_width_and_preserved_carry(self):
        for width,descriptor in ((32,101),(64,102)):
            with self.subTest(width=width):
                out=self.lower(width)
                self.assertNotIn('rdfsbase ${',out)
                self.assertIn('!ebpfos.koperation.func',out)
                self.assertIn('!{i32 '+str(descriptor)+'}',out)
                self.assertIn('i8 1',out)
                if width==32:self.assertIn('4294967295',out)

    def test_missing_binding_nonvolatile_and_prefix_stay_refused(self):
        for width in (32,64):
            for kwargs in ({'bindings':False},{'sideeffect':False},{'prefix':'lock;'}):
                with self.subTest(width=width,**kwargs):
                    self.assertIn(' asm ',self.lower(width,**kwargs))


if __name__=='__main__':unittest.main()
