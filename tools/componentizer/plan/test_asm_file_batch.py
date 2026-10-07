#!/usr/bin/env python3
"""Batch binding and overlay diagnostics; host runs do not claim admission."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BUILD = Path(os.environ.get('ASM_FILE_BATCH_BUILD', '.build/p-asm-batch')).resolve()


class AssemblyBatch(unittest.TestCase):
    def test_partial_batch_predeclares_callees_and_preserves_original_callers(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            HERE/'fixtures/asm_files.S', '-o', work/'fixture.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('''
target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
@original = internal global i64 42
declare i64 @tail_forward(i64, i64)
declare i64 @tail_leaf(i64, i64)
declare i64 @unbound()
declare ptr @constant_address_a()
declare ptr @constant_address_b()
define i64 @unrelated() { ret i64 99 }
define i64 @entry(i64 %value) {
  %seed = load i64, ptr @original
  %v = call i64 asm sideeffect "call fixed", "={ax},{di},~{memory},~{cc}"(i64 %value)
  %r = add i64 %v, %seed
  ret i64 %r
}
define i64 @side_instructions(i64 %value) {
  %v = call i64 asm sideeffect "xorq %rdi, %rdi; call sum_loop", "={ax},{di},~{memory},~{cc}"(i64 %value)
  ret i64 %v
}
''')
            names = ['tail_forward', 'tail_leaf', 'fixed', 'unbound', 'sum_loop',
                     'constant_address_a', 'constant_address_b']
            rows = [dict(function=name, size=1, closures_blocked=0,
                         source_candidates=[dict(object=str(work/'fixture.o'), nonrelocated_bytes_match=True)])
                    for name in names]
            rows.append(dict(function='__SCT__excluded', size=1))
            rows.append(dict(function='weak_alias', size=17, module_asm_alias_target='unrelated'))
            (work/'catalog.json').write_text(json.dumps(dict(functions=rows)))
            (work/'features.tsv').write_text('7 0\n8 0\n')
            subprocess.run([BUILD/'batch', work/'input.ll', work/'catalog.json', work/'features.tsv',
                            'none', work/'overlay.bc', work/'report.json'], check=True, capture_output=True)
            report = json.loads((work/'report.json').read_text())
            self.assertEqual(report['selected'], 8)
            self.assertEqual(report['lifted'], 5)
            self.assertEqual(report['assembly_aliases'], 1)
            self.assertEqual(report['rebound_callers'], ['entry'])
            outcomes = {row['function']: row for row in report['functions']}
            self.assertEqual(outcomes['weak_alias']['alias_target'], 'unrelated')
            self.assertIn('incoming state', outcomes['unbound']['failure'])
            self.assertEqual(outcomes['sum_loop']['abi_failure'], 'no observed caller ABI')
            self.assertGreater(outcomes['sum_loop']['decoded_instructions'], 0)
            self.assertEqual(outcomes['sum_loop']['unresolved_inline_call_sites'], 1)
            overlay = subprocess.check_output(['llvm-dis-18', work/'overlay.bc', '-o', '-'], text=True)
            self.assertNotIn('@original', overlay)
            self.assertNotIn('@entry', overlay)
            self.assertNotIn('@unrelated', overlay)
            self.assertNotIn('@__SCT__excluded', overlay)
            self.assertEqual(overlay.count('private constant'), 1)
            env = dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                       EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'), EBPFOS_ASM_FILES_IMAGE='none',
                       EBPFOS_ASM_FILES_REPORT=str(work/'pass-report.json'))
            subprocess.run(['opt-18', '-load-pass-plugin', BUILD/'batch.so',
                            '-passes=ebpfos-asm-file-batch,verify', work/'input.ll',
                            '-S', '-o', work/'prepared.ll'], check=True, env=env, capture_output=True)
            prepared = (work/'prepared.ll').read_text()
            self.assertIn('call i64 @fixed(i64 %value)', prepared)
            self.assertIn('%seed = load i64, ptr @original', prepared)
            self.assertIn('asm sideeffect "xorq %rdi, %rdi; call sum_loop"', prepared)
            self.assertEqual(json.loads((work/'pass-report.json').read_text())['definitions'], report['definitions'])


if __name__ == '__main__':
    unittest.main()
