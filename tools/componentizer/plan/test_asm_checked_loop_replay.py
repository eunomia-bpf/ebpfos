#!/usr/bin/env python3
"""Replay the producer's stock BPF escape without decoding it as source x86."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()
ASSEMBLY = ('1:.byte 0xe5,0,1,0; .long 0\\0A'
            '.byte 0x05,0,1,0; .long 0\\0A'
            '.byte 0x06,0,0,0; .long (${0:l} - 1b - 24) / 8')


def source(assembly=ASSEMBLY, constraints='!i', effect='sideeffect',
           triple='bpf', continuation='br label %header'):
    return f'''target triple = "{triple}"
define i32 @body(i32 %n) {{
entry:
  br label %header
header:
  %i = phi i32 [0, %entry], [%next, %continue]
  %next = add i32 %i, 1
  %done = icmp eq i32 %next, %n
  br i1 %done, label %exit, label %gate
gate:
  callbr void asm {effect} "{assembly}", "{constraints}"()
          to label %continue [label %failure]
continue:
  {continuation}
exit:
  ret i32 %next
failure:
  ret i32 -1
}}
'''


class CheckedLoopReplay(unittest.TestCase):
    def check(self, text, accepted):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            input = work / 'input.ll'
            input.write_text(text)
            output = work / 'output.ll'
            command = ['opt-18', '-load-pass-plugin=' + str(PLUGIN),
                       '-passes=p-x86-lower,p-x86-require-lowered,verify',
                       '-S', input, '-o', output]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, accepted, result.stderr)
            if accepted:
                lowered = output.read_text()
                self.assertIn(ASSEMBLY, lowered)
                self.assertNotIn('ebpfos.asm.mc-refusal', lowered)
                # A second lowering must preserve the same executable branch.
                again = subprocess.run(command[:-3] + [output, '-o', work / 'again.ll'],
                                       capture_output=True, text=True)
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertEqual(lowered.splitlines()[1:],
                                 (work / 'again.ll').read_text().splitlines()[1:])
            else:
                self.assertIn('unlowered x86 assembly', result.stderr)

    def test_stock_branch_survives_replay(self):
        self.check(source(), True)
        self.check(source(continuation='%unused = add i32 %n, 1\n  br label %header'), True)

    def test_changed_instruction_bytes_and_offsets_stay_refused(self):
        for before, after in [('0xe5', '0xe4'), ('0x05', '0x04'),
                              ('0x06', '0x07'), ('1,0;', '2,0;'),
                              (' - 24)', ' - 16)'), (' / 8', ' / 4')]:
            with self.subTest(before=before):
                self.check(source(assembly=ASSEMBLY.replace(before, after)), False)

    def test_source_x86_and_changed_effects_stay_refused(self):
        self.check(source(triple='x86_64-pc-linux-gnu'), False)
        self.check(source(effect=''), False)
        self.check(source(constraints='!i,~{memory}'), False)

    def test_failed_x86_prefix_cannot_become_a_bpf_escape_on_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'source.ll').write_text(source(triple='x86_64-pc-linux-gnu'))
            base = ['opt-18', '-load-pass-plugin=' + str(PLUGIN)]
            first = subprocess.run(base + ['-passes=p-x86-lower,verify',
                '-S', work / 'source.ll', '-o', work / 'failed-prefix.ll'],
                capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn('ebpfos.asm.mc-refusal', (work / 'failed-prefix.ll').read_text())
            retry = subprocess.run(base + ['-passes=p-x86-lower,p-x86-require-lowered,verify',
                work / 'failed-prefix.ll', '-o', work / 'retry.bc'],
                capture_output=True, text=True)
            self.assertNotEqual(retry.returncode, 0, retry.stderr)
            self.assertIn('unlowered x86 assembly', retry.stderr)


if __name__ == '__main__':
    unittest.main()
