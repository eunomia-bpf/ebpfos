#!/usr/bin/env python3
"""Host diagnostics only: UD2 is kept until its exception context is bound."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()
LIFTER = Path(os.environ['ASM_FILE_LIFTER']).resolve()
REQUIRED = 'typed invalid-opcode exception context'


class TrapContext(unittest.TestCase):
    def inline(self, body):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source = f'''target triple = "x86_64-pc-linux-gnu"
define void @probe() {{
 call void asm sideeffect "{body}", "~{{dirflag}},~{{fpsr}},~{{flags}}"()
 ret void
}}
'''
            (work/'input.ll').write_text(source)
            lower = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify', '-S', work/'input.ll',
                '-o', work/'output.ll'], capture_output=True, text=True)
            self.assertEqual(lower.returncode, 0, lower.stderr)
            output = (work/'output.ll').read_text()
            check = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered', '-disable-output', work/'output.ll'],
                capture_output=True, text=True)
            return output, check

    def test_literal_encoded_and_later_traps_keep_the_source(self):
        for body in ('ud2', '.byte 0x0f,0x0b', 'movq $$0,%r8;ud2'):
            with self.subTest(body=body):
                output, check = self.inline(body)
                self.assertNotEqual(check.returncode, 0)
                self.assertIn('opcode=TRAP; '+REQUIRED, check.stderr)
                self.assertIn('compiled Linux handler required', check.stderr)
                self.assertNotIn('memory instruction requires', check.stderr)
                self.assertIn(body, output)
                self.assertNotIn('!ebpfos.koperation.func', output)
                self.assertNotIn('define private', output)

    def test_bug_records_and_dead_trap_have_distinct_requirements(self):
        body = (r'1:ud2\0A.pushsection __bug_table,\22aw\22\0A'
                r'.long 1b-.\0A.long 0\0A.long 0\0A.word 0\0A.word 1\0A.popsection')
        output, check = self.inline(body)
        self.assertIn(REQUIRED, check.stderr)
        self.assertIn('Linux bug-table binding', check.stderr)
        self.assertIn('__bug_table', output)
        output, check = self.inline('jmp 1f;ud2;1:nop')
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertNotIn(' asm ', output)
        # A breakpoint remains a different instruction and exception family.
        _, check = self.inline('int3')
        self.assertNotIn(REQUIRED, check.stderr)

    def test_file_functions_use_the_same_context_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'probe.S').write_text('''.text
.globl probe
.type probe,@function
probe:
ud2
retq
.size probe,.-probe
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu',
                '-filetype=obj', work/'probe.S', '-o', work/'probe.o'],
                check=True, capture_output=True)
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ndeclare void @probe()\n')
            (work/'names').write_text('probe\n')
            run = subprocess.run([LIFTER, work/'input.ll', work/'probe.o',
                work/'names', work/'output.bc', work/'report.json'],
                capture_output=True, text=True)
            self.assertEqual(run.returncode, 3, run.stderr)
            row = json.loads((work/'report.json').read_text())['functions'][0]
            self.assertFalse(row['lifted'])
            self.assertIn(REQUIRED, row['failure'])
            output = subprocess.check_output(['llvm-dis-18', work/'output.bc',
                '-o', '-'], text=True)
            self.assertIn('declare void @probe()', output)
            self.assertNotIn('!ebpfos.koperation.func', output)


if __name__ == '__main__':
    unittest.main()
