#!/usr/bin/env python3
"""Exercise real typed entries through the unified C++ loop recipe."""
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

LOOPS = Path(os.environ.get('UNIFIED_LOOPS_PLUGIN', fixtures.LOWERING / 'loops.so'))


@unittest.skipUnless(LOOPS.exists() and (fixtures.LOWERING / 'lifter.so').exists(),
                     'build C++ lowering and loop plugins first')
class LoopRecipeTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown

    def compile_loop(self, condition, marker, helpers):
        (self.work / 'fixture.c').write_text(
            'volatile unsigned long sample, limit;\n'
            'unsigned long increment(unsigned long x) {\n'
            '  unsigned long i = 0;\n'
            '  do { x += ++i; sample = x; } while (' + condition + ');\n'
            '  return x;\n}\n')
        subprocess.run(['clang', '-O1', '-g', '-emit-llvm', '-c',
                        self.work / 'fixture.c', '-o', self.work / 'source.bc'], check=True)
        forms = self.work / 'forms.tsv'
        forms.write_text('id\tkind\tunused\tasm_or_intrinsic_b64\tconstraints_b64\t'
                         'signature_b64\tside_effect\tcall_kind\tu8\tu9\tu10\tlowering\n')
        cfg = {**self.cfg, 'env': {'P_X86_TABLE': str(forms)},
               'lowering': {name: str(fixtures.LOWERING / (name + '.so'))
                            for name in ('sections', 'machine', 'lifter')}}
        cfg['lowering']['loops'] = str(LOOPS)
        pipeline.build(cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertIn(marker, (self.out / '0-4.log').read_text())
        symbols = subprocess.check_output(['llvm-nm', row['object']], text=True)
        self.assertIn('ebpfos_function_entry', symbols)
        for helper in helpers:
            self.assertIn(helper, symbols)
        result = json.loads((self.out / 'summary.json').read_text())
        self.assertIsNone(result['accepted'])
        self.assertIsNone(result['running'])

    def test_derived_bound_reaches_bpf_object(self):
        self.compile_loop('i < 1000000', 'P_LOOP_ITERATOR\tincrement\t999999',
                          ['bpf_iter_num_new', 'bpf_iter_num_next', 'bpf_iter_num_destroy'])

    def test_unbounded_steps_reach_bpf_object(self):
        self.compile_loop('i < limit', 'P_LOOP_STEP\tincrement',
                          ['bpf_ebpfos_function_step_read', 'bpf_ebpfos_function_step_save'])


if __name__ == '__main__':
    unittest.main()
