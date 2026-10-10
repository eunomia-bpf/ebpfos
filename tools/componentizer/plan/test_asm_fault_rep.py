#!/usr/bin/env python3
"""Host structural controls for REP exception-state binding; KVM is separate."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class FaultRep(unittest.TestCase):
    def test_word_progress_and_nonoverflowing_byte_footprint(self):
        for type in (3,14):
            for calculation, count, accepted in (
                    ('shrq $$3,%rcx;', '%count', True),
                    ('shrq $$4,%rcx;', '%count', True),
                    ('', '2305843009213693951', True),
                    ('', '%count', False),
                    ('', '2305843009213693952', False),
                    ('', '18446744073709551615', False)):
                with self.subTest(type=type,count=count,calculation=calculation), tempfile.TemporaryDirectory() as directory:
                    work=Path(directory)
                    source=fr'''target triple = "x86_64-pc-linux-gnu"
define {{i64,ptr,ptr,i8}} @copy(ptr %dest,ptr %src,i64 %count) {{
%result=call {{i64,ptr,ptr,i8}} asm sideeffect "{calculation}stc;1:rep movsq;2:\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long {type}\0A.popsection", "={{cx}},={{di}},={{si}},={{@ccc}},0,1,2,~{{memory}},~{{flags}}"(i64 {count},ptr %dest,ptr %src)
ret {{i64,ptr,ptr,i8}} %result
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_rep_movsq",i32 102}}
'''
                    (work/'input.ll').write_text(source)
                    result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                        '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                        capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    output=(work/'output.ll').read_text()
                    if accepted:
                        self.assertNotIn('__ex_table',output)
                        self.assertIn('!ebpfos.koperation.func !',output)
                        self.assertIn('mul i64',output)
                        self.assertIn('getelementptr i8',output)
                    else:
                        self.assertIn('__ex_table',output)
                        self.assertIn('nonoverflowing byte footprint',output)
                        self.assertNotIn('!ebpfos.koperation.func !',output)

    def test_valued_goto_retains_progress_on_recovery_edge(self):
        source=r'''target triple = "x86_64-pc-linux-gnu"
define {i64,ptr,ptr} @copy(ptr %dest,ptr %src,i64 %count) {
%result=callbr {i64,ptr,ptr} asm sideeffect "1:rep movsb\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long ${6:l}-.\0A.long 3\0A.popsection", "={cx},={di},={si},0,1,2,!i,~{memory},~{flags}"(i64 %count,ptr %dest,ptr %src) to label %ok [label %bad]
ok: ret {i64,ptr,ptr} %result
bad: ret {i64,ptr,ptr} %result
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"fault_rep_movsb",i32 101}
'''
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'input.ll').write_text(source)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            output=(work/'output.ll').read_text()
            self.assertNotIn('callbr',output)
            self.assertNotIn('__ex_table',output)
            self.assertIn('!ebpfos.koperation.func !',output)
            self.assertIn('switch i32',output)
            self.assertIn('sub i64',output)

    def test_record_progress_flags_and_both_successors(self):
        for type in (3,14):
            with self.subTest(type=type), tempfile.TemporaryDirectory() as directory:
                work=Path(directory)
                source=fr'''target triple = "x86_64-pc-linux-gnu"
define {{i64,ptr,ptr,i8}} @copy(ptr %dest,ptr %src,i64 %count) {{
%result=call {{i64,ptr,ptr,i8}} asm sideeffect "stc;1:rep movsb;2:\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long {type}\0A.popsection", "={{cx}},={{di}},={{si}},={{@ccc}},0,1,2,~{{memory}},~{{flags}}"(i64 %count,ptr %dest,ptr %src)
ret {{i64,ptr,ptr,i8}} %result
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_rep_movsb",i32 101}}
'''
                for probe,accepted in ((source,True),(source.replace('i32 101','i32 0'),False),
                        (source.replace('rep movsb','repne movsb'),False),
                        (source.replace('stc;1:','std;stc;1:'),False),
                        (source.replace('rep movsb','rep movsq'),False),
                        (source.replace(f'.long {type}\\0A', '.long 1\\0A'),False)):
                    (work/'input.ll').write_text(probe)
                    result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                        '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                        capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    output=(work/'output.ll').read_text()
                    if accepted:
                        self.assertNotIn('__ex_table',output)
                        self.assertIn('!ebpfos.koperation.func !',output)
                        self.assertIn('sub i64',output)
                        self.assertIn('getelementptr i8',output)
                        self.assertIn('icmp ne i64',output)
                    else:
                        self.assertIn('__ex_table',output)
                        self.assertNotIn('!ebpfos.koperation.func !',output)


if __name__=='__main__':
    unittest.main()
