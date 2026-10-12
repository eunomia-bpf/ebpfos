#!/usr/bin/env python3
"""Structural controls for decoded MOV stores with Linux recovery records."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class FaultStore(unittest.TestCase):
    def test_immediate_width_sign_extension_and_recovery(self):
        for width,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            for kind in (1,3):
                for immediate in (2**(min(width,32)-1)-1,-2**(min(width,32)-1)):
                    with self.subTest(width=width,kind=kind,immediate=immediate),tempfile.TemporaryDirectory() as directory:
                        work=Path(directory)
                        source=fr'''target triple = "x86_64-pc-linux-gnu"
define i8 @store(ptr %dest) {{
%carry=callbr i8 asm sideeffect "stc;1:mov{suffix} $2,$1\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${{3:l}}-.\0A.long {kind}\0A.popsection", "={{@ccc}},=*m,i,!i,~{{memory}},~{{flags}}"(ptr elementtype(i{width}) %dest,i32 {immediate}) to label %ok [label %bad]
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
                                self.assertIn(f'i64 {immediate if width==64 else immediate%(2**width)}',output)
                                self.assertIn(f'!{{i32 1, i32 {width//8}, i1 true}}',output)
                                self.assertIn('switch i32',output)
                            else:self.assertIn('__ex_table',output)

    def test_late_output_load_retains_input_address_on_fault(self):
        # Canonical arch_get_kernel_nofault stores this asm-goto lvalue output
        # on the recovery edge too. The destination's initializer is not a
        # register input, and EX_TYPE_UACCESS preserves the destination bank.
        # A late output may share the real memory-input address; an early
        # clobber output cannot use that allocation.
        for width,suffix in ((16,'w'),(32,'l'),(64,'q')):
            for through_phi in (False,True):
                with self.subTest(width=width,phi=through_phi),tempfile.TemporaryDirectory() as directory:
                    work=Path(directory)
                    fault_value='%recovered' if through_phi else '%value'
                    phi=f'%recovered=phi i{width} [ %value, %entry ]\n' if through_phi else ''
                    source=fr'''target triple = "x86_64-pc-linux-gnu"
define i32 @nofault(ptr %src,ptr %dest) {{
entry:
store i{width} 17,ptr %dest
%value=callbr i{width} asm sideeffect "1:mov{suffix} $1,$0\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${{2:l}}-.\0A.long 3\0A.popsection", "=r,*m,!i,~{{memory}},~{{flags}}"(ptr elementtype(i{width}) %src) to label %ok [label %bad]
ok:
store i{width} %value,ptr %dest
ret i32 0
bad:
{phi}store i{width} {fault_value},ptr %dest
ret i32 -14
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_mov{width}",i32 101}}
'''
                    for constraint,accepted in (('=r',True),('=&r',False)):
                        with self.subTest(constraint=constraint):
                            (work/'input.ll').write_text(source.replace('"=r,*m','"'+constraint+',*m'))
                            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                                '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                                capture_output=True,text=True)
                            self.assertEqual(result.returncode,0,result.stderr)
                            output=(work/'output.ll').read_text()
                            if accepted:
                                self.assertNotIn('callbr',output)
                                self.assertNotIn('unbound.register.',output)
                                # The general MC path retains a real helper
                                # argument; the single-load path uses %src.
                                self.assertIn('ptrtoint ptr',output)
                                self.assertIn('ptr %src',output)
                                if width<64:self.assertIn(f'trunc i64',output)
                                self.assertIn(f'!{{i32 1, i32 {width//8}, i1 false}}',output)
                                self.assertIn(f'store i{width}',output)
                                self.assertIn('load i32',output)
                            else:
                                self.assertIn('callbr',output)
                                self.assertIn('unbound.register.',output)
                                self.assertIn(f'store i{width} {fault_value}, ptr %dest',output)
                            self.assertIn('ret i32 -14',output)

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
                        (source.replace(',1,!i',',r,!i'),True),
                        (source.replace('=r,*m,1,!i','=&r,*m,r,!i'),False)):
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
