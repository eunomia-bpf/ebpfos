#!/usr/bin/env python3
"""Configured MC control-flow diagnostics; execution evidence is separate KVM."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_FILE_BATCH_PLUGIN']).resolve()


class ConfiguredCFG(unittest.TestCase):
    def run_batch(self, assembly, ir, names, feature=0):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.S').write_text(assembly)
            subprocess.run(['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
                            work/'input.S', '-o', work/'input.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('target triple = "x86_64-linux-gnu"\n'+ir)
            (work/'features.tsv').write_text(f'7 {feature}\n')
            (work/'catalog.json').write_text(json.dumps(dict(functions=[dict(function=name,
                size=1, source_candidates=[dict(object=str(work/'input.o'),
                    nonrelocated_bytes_match=True)]) for name in names])))
            env=dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                     EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),
                     EBPFOS_ASM_FILES_IMAGE='none', EBPFOS_ASM_FILES_REPORT=str(work/'report.json'))
            subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                            '-passes=ebpfos-asm-file-batch,verify', work/'input.ll',
                            '-S', '-o', work/'output.ll'], check=True, capture_output=True, env=env)
            return json.loads((work/'report.json').read_text()), (work/'output.ll').read_text()

    def test_only_unreachable_instructions_and_fault_records_are_removed(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf:
1: jmp 3f
2: rdmsr
4: ud2
3: leaq 17(%rdi,%rdi,2),%rax
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 2b-.
.long 4b-.
.long 9
.popsection
'''
        report, ir=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertNotIn('asm ', ir)
        for control in (source.replace('1: jmp 3f', '1: testq %rdi,%rdi\njz 3f'),
                        source.replace('1: jmp 3f', '1: nop')):
            report, _=self.run_batch(control, 'declare i64 @leaf(i64)\n', ['leaf'])
            self.assertEqual(report['lifted'], 0, report)
            self.assertIn('exception recovery required', report['functions'][0]['failure'])

    def test_alternative_selection_precedes_reachability(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf:
1: jmp 3f
2: ud2
3: leaq 17(%rdi,%rdi,2),%rax
retq
.size leaf,.-leaf
.pushsection .altinstr_replacement,"ax"
4: .byte 0x90,0x90
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.
.long 4b-.
.long 7
.byte 2b-1b,5b-4b
.popsection
'''
        report, _=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'], 0)
        self.assertEqual(report['lifted'], 1, report)
        report, _=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'], 1)
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('TRAP', report['functions'][0]['failure'])

    def test_reachable_recovery_enters_the_original_shared_symbol_offset(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: ud2
handler: movq $-14,%rax
retq
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long handler-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, lowered=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertIn('-14', lowered)
        report, _=self.run_batch(source.replace('.long handler-.', '.long shared-.'), ir, ['leaf'])
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('TRAP', report['functions'][0]['failure'])

    def test_recovery_reachability_includes_a_back_branch_into_the_body(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: jmp dead
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
retq
dead: ud2
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long shared-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, _=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('TRAP', report['functions'][0]['failure'])

    def test_two_fault_sites_enter_different_offsets_of_one_shared_symbol(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: ud2
handler1: movq $-14,%rax
retq
handler2: movq $-5,%rax
retq
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
testq %rsi,%rsi
jz 3f
2: movq (%rdi),%rax
3: retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long handler1-.
.long 3
.long 2b-.
.long handler2-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr,i64)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, lowered=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertIn('-14', lowered)
        self.assertIn('-5', lowered)

    def test_configured_call_binds_abi_without_removing_caller_metadata(self):
        source=''.join(f'''.text
.globl leaf{i}
.type leaf{i},@function
leaf{i}: leaq {i}(%rdi),%rax
retq
.size leaf{i},.-leaf{i}
''' for i in (1,2))
        template='''1: call leaf1
2:
.pushsection .altinstr_replacement,"ax"
4: call leaf2
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.
.long 4b-.
.long 7
.byte 2b-1b,5b-4b
.popsection
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long 2b-.
.long 3
.popsection'''
        def call_ir(text):
            escaped=text.replace('"','\\22').replace('\n','\\0A')
            return f'''define i64 @caller(i64 %v) {{
%r=call i64 asm sideeffect "{escaped}", "={{ax}},{{di}},~{{memory}},~{{flags}}"(i64 %v)
ret i64 %r
}}
'''
        for feature, chosen in ((0,'leaf1'),(1,'leaf2')):
            report, ir=self.run_batch(source, call_ir(template), ['leaf1','leaf2'], feature)
            rows={r['function']:r for r in report['functions']}
            self.assertTrue(rows[chosen]['lifted'], report)
            self.assertEqual(rows['leaf2' if chosen=='leaf1' else 'leaf1']['lifted'], bool(feature), report)
            self.assertIn('__ex_table', ir)
            self.assertIn('asm sideeffect', ir)
            self.assertEqual(report['rebound_callers'], [])
        for control in (template.replace('.long 3\n','.long 1\n'),
                        template.replace('.long 2b-.\n.long 3','.long 1b-.\n.long 3'),
                        'xorq %rdi,%rdi\n'+template):
            report, _=self.run_batch(source, call_ir(control), ['leaf1','leaf2'], 1)
            self.assertEqual(report['lifted'], 0, report)


if __name__ == '__main__':
    unittest.main()
