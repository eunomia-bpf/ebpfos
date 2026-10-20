#!/usr/bin/env python3
"""Assembly definitions change structural barriers, never imply admission."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

BATCH = Path(os.environ.get('ASM_FILE_BATCH', '.build/p-asm-refresh-20261020/batch')).resolve()


class AssemblyClosure(unittest.TestCase):
    def test_missing_and_indirect_dependencies_survive_lifting(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.S').write_text('''.text
.globl sum
.type sum,@function
sum: leaq (%rdi,%rsi),%rax
retq
.size sum,.-sum
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64', '-filetype=obj',
                            work/'input.S', '-o', work/'input.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
declare i64 @sum(i64, i64)
declare i64 @missing()
define i64 @caller(i64 %a, i64 %b) {
 %v = call i64 @sum(i64 %a, i64 %b)
 ret i64 %v
}
define i64 @bad() {
 %v = call i64 @missing()
 ret i64 %v
}
define i64 @indirect(ptr %target) {
 %v = call i64 %target()
 ret i64 %v
}
''')
            (work/'features').write_text('7 0\n')
            (work/'catalog.json').write_text(json.dumps({'functions': [dict(
                function='sum', size=1, source_candidates=[dict(
                    object=str(work/'input.o'), nonrelocated_bytes_match=True)])]}))
            subprocess.run([BATCH, work/'input.ll', work/'catalog.json', work/'features',
                            'none', work/'overlay.bc', work/'report.json',
                            '--closure-report', work/'closure.json'], check=True, capture_output=True)
            report = json.loads((work/'closure.json').read_text())
            self.assertEqual(report['image_functions'], 4)
            self.assertEqual(report['before'], dict(no_root_ir_body=1,
                closure_reaches_unavailable_body=2, closure_reaches_unresolved_indirect_call=1))
            self.assertEqual(report['after'], dict(closed_direct_graph_unverified=2,
                closure_reaches_unavailable_body=1, closure_reaches_unresolved_indirect_call=1))
            self.assertEqual(report['left_closure_reaches_unavailable_body'], 1)
            self.assertEqual(report['entered_closure_reaches_unavailable_body'], 0)
            self.assertEqual({row['function'] for row in report['transitions']}, {'caller', 'sum'})
            self.assertFalse(report['admission_measured'])
            self.assertFalse(report['closure_complete_admission_measured'])


if __name__ == '__main__':
    unittest.main()
