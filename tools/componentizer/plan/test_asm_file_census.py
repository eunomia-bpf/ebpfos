#!/usr/bin/env python3
"""Read-only graph recovery must retain M2's direct-call and ABI scope."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

CENSUS = Path(os.environ.get('ASM_FILE_CENSUS', '.build/p-asm-refresh-20261020/census')).resolve()


class CensusRecovery(unittest.TestCase):
    def test_recovered_graph_matches_saved_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
@alias = alias i64 (i64), ptr @root
declare i64 @missing(i64)
define i64 @root(i64 %n) {
 %v = call i64 @missing(i64 %n)
 ret i64 %v
}
define i64 @caller(i64 %n) {
 %v = call i64 @alias(i64 %n)
 ret i64 %v
}
define void @inline_caller(i64 %n) {
 call void asm sideeffect "call missing", "{di},~{memory}"(i64 %n)
 ret void
}
define void @not_in_image() { ret void }
''')
            (work/'input.S').write_text('''.text
.globl missing
.type missing,@function
missing: movq %rdi,%rax
retq
.size missing,.-missing
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64', '-filetype=obj',
                            work/'input.S', '-o', work/'input.o'], check=True, capture_output=True)
            subprocess.run(['ld.lld-18', '-Ttext=0x1000', '--entry=missing',
                            work/'input.o', '-o', work/'image.elf'], check=True, capture_output=True)
            (work/'map').write_text('1000 1000 4 1 missing\n1010 1010 4 1 root\n1020 1020 4 1 caller\n1030 1030 4 1 inline_caller\n')
            (work/'objects').write_text(str(work/'input.o')+'\tinput.S\n')
            (work/'catalog.json').write_text(json.dumps({'functions': [{'function': 'missing'}]}))
            graph = [dict(function=n, declaration=n == 'missing', callees=c) for n, c in
                     [('missing', []), ('root', ['missing']), ('caller', ['root']),
                      ('inline_caller', []), ('not_in_image', [])]]
            (work/'m2.json').write_text(json.dumps(dict(call_graph=graph,
                image_functions=['missing', 'root', 'caller', 'inline_caller'])))
            results = []
            for mode in ('saved', 'recovered'):
                args = ['--from-ir', work/'catalog.json'] if mode == 'recovered' else [work/'m2.json']
                subprocess.run([CENSUS, *args, work/'image.elf', work/'map', '-',
                                work/'objects', work/'input.ll', work/f'{mode}.json'],
                               check=True, capture_output=True)
                results.append(json.loads((work/f'{mode}.json').read_text()))
            for result in results:
                self.assertEqual(result['image_functions'], 4)
                self.assertEqual(result['missing_ir_bodies'], 1)
                row = result['functions'][0]
                self.assertEqual(row['blocked_roots'], ['caller', 'root'])
                self.assertEqual(row['inline_callers'], ['inline_caller'])
                self.assertEqual(row['caller_constraints'][0]['constraints'], '{di},~{memory}')
                self.assertEqual(row['opcodes'], {'MOV64rr': 1, 'RET64': 1})
                self.assertTrue(row['source_candidates'][0]['nonrelocated_bytes_match'])
            self.assertEqual(results[0]['functions'], results[1]['functions'])


if __name__ == '__main__':
    unittest.main()
