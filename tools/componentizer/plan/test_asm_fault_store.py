#!/usr/bin/env python3
"""Structural controls for decoded MOV stores with Linux recovery records."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class FaultStore(unittest.TestCase):
    def test_streaming_store_fence_bindings_and_footprints(self):
        for width,part in ((32,'k'),(64,'q')):
            for kind in (1,3):
                with self.subTest(width=width,kind=kind),tempfile.TemporaryDirectory() as directory:
                    work=Path(directory)
                    source=fr'''target triple = "x86_64-pc-linux-gnu"
define i8 @stream(ptr %dest,i64 %value) {{
%carry=callbr i8 asm sideeffect "stc;1:movnti ${{2:{part}}},$1;sfence\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${{3:l}}-.\0A.long {kind}\0A.popsection", "={{@ccc}},=*m,r,!i,~{{memory}},~{{flags}}"(ptr elementtype(i{width}) %dest,i64 %value) to label %ok [label %bad]
ok: ret i8 %carry
bad: ret i8 %carry
}}
!ebpfos.koperation.bindings=!{{!0,!1}}
!0=!{{!"fault_ntstore{width}",i32 101}}
!1=!{{!"sfence",i32 102}}
'''
                    for probe,accepted in ((source,True),(source.replace('i32 101','i32 0'),False),
                            (source.replace('i32 102','i32 0'),False),
                            (source.replace(f'.long {kind}\\0A','.long 2\\0A'),False),
                            (source.replace('stc;1:','1:'),False),
                            (source.replace(';sfence',';mfence'),False)):
                        (work/'input.ll').write_text(probe)
                        result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                            '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                            capture_output=True,text=True)
                        self.assertEqual(result.returncode,0,result.stderr)
                        output=(work/'output.ll').read_text()
                        if accepted:
                            self.assertNotIn('callbr',output)
                            self.assertIn(f'!{{i32 1, i32 {width//8}, i1 true}}',output)
                            self.assertIn('i32 102',output)
                            self.assertIn('switch i32',output)
                        else:self.assertIn('__ex_table',output)

    def test_load_success_only_writes_and_recovery_keeps_tied_register(self):
        for width,suffix,part in ((8,'b','b'),(16,'w','w'),(32,'l','k'),(64,'q','q')):
            with self.subTest(width=width),tempfile.TemporaryDirectory() as directory:
                work=Path(directory)
                source=fr'''target triple = "x86_64-pc-linux-gnu"
define {{i8,i64}} @load(ptr %src,i64 %previous) {{
%value=callbr {{i8,i64}} asm sideeffect "stc;1:mov{suffix} $2,${{1:{part}}}\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${{4:l}}-.\0A.long 3\0A.popsection", "={{@ccc}},=r,*m,1,!i,~{{memory}},~{{flags}}"(ptr elementtype(i{width}) %src,i64 %previous) to label %ok [label %bad]
ok: ret {{i8,i64}} %value
bad: ret {{i8,i64}} %value
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_mov{width}",i32 101}}
'''
                for probe,accepted in ((source,True),(source.replace('i32 101','i32 0'),False),
                        (source.replace('.long 3\\0A','.long 1\\0A'),False),
                        (source.replace(',1,!i',',r,!i'),False)):
                    (work/'input.ll').write_text(probe)
                    result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                        '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                        capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    output=(work/'output.ll').read_text()
                    if accepted:
                        self.assertNotIn('callbr',output)
                        self.assertIn(f'!{{i32 1, i32 {width//8}, i1 false}}',output)
                        self.assertIn('asm.load.success',output)
                        self.assertIn('switch i32',output)
                    else:self.assertIn('__ex_table',output)

    def test_width_handler_successors_and_preserved_carry(self):
        for width,suffix,part in ((8,'b','b'),(16,'w','w'),(32,'l','k'),(64,'q','q')):
            for kind in (1,3):
                with self.subTest(width=width,kind=kind),tempfile.TemporaryDirectory() as directory:
                    work=Path(directory)
                    source=fr'''target triple = "x86_64-pc-linux-gnu"
define i8 @store(ptr %dest,i64 %value) {{
%carry=callbr i8 asm sideeffect "stc;1:mov{suffix} ${{2:{part}}},$1\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${{3:l}}-.\0A.long {kind}\0A.popsection", "={{@ccc}},=*m,r,!i,~{{memory}},~{{flags}}"(ptr elementtype(i{width}) %dest,i64 %value) to label %ok [label %bad]
ok: ret i8 %carry
bad: ret i8 %carry
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_store{width}",i32 101}}
'''
                    for probe,accepted in ((source,True),(source.replace('i32 101','i32 0'),False),
                            (source.replace(f'.long {kind}\\0A','.long 2\\0A'),False),
                            (source.replace('stc;1:','1:'),False)):
                        (work/'input.ll').write_text(probe)
                        result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                            '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                            capture_output=True,text=True)
                        self.assertEqual(result.returncode,0,result.stderr)
                        output=(work/'output.ll').read_text()
                        if accepted:
                            self.assertNotIn('callbr',output)
                            self.assertIn('!ebpfos.koperation.func !',output)
                            self.assertIn(f'!{{i32 1, i32 {width//8}, i1 true}}',output)
                            self.assertIn('icmp ne i32',output)
                            self.assertIn('switch i32',output)
                        else:self.assertIn('__ex_table',output)


if __name__=='__main__':unittest.main()
