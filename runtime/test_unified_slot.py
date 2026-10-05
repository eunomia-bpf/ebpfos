#!/usr/bin/env python3
"""Exercise C++ scalar slot programs and re-entry; host diagnostics only."""
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

PLUGINS = Path(os.environ.get('UNIFIED_SLOT_PLUGINS', fixtures.LOWERING))


class SlotRecipeTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown
    def source(self, function):
        (self.work / 'fixture.c').write_text(
            'struct ebpfos_component_irq_frame { unsigned long long args[12]; };\n'
            'struct ebpfos_component_irq_frame keep_frame;\n'
            'volatile unsigned long sample, limit;\n' + function + '\n')
        for mode, output in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
            subprocess.run(['clang', '-O1', '-g', *mode, '-c', self.work / 'fixture.c',
                            '-o', self.work / output], check=True)
        subprocess.run(['pahole', '-J', self.work / 'source.o'], check=True)
        self.cfg['entry_steps'] = [{'plugins': [str(PLUGINS / 'route_slot.so')],
                                   'passes': 'ebpfos-route-slot-program,verify', 'report': True}]
        self.cfg['entry_validation'] = {'plugin': str(PLUGINS / 'route_slot.so'),
                                       'passes': 'ebpfos-route-validate-slot,verify'}

    def row(self):
        pipeline.build(self.cfg, self.work, self.out)
        result = json.loads((self.out / 'summary.json').read_text())
        self.assertIsNone(result['accepted'])
        self.assertIsNone(result['running'])
        return pipeline.table(self.out / 'build.tsv')[0]

    def test_scalar_is_built_in_its_slot_form(self):
        self.source('int increment(unsigned long x) { return x + 1; }')
        row = self.row()
        self.assertEqual(row['stage'], 'built', row['reason'])
        sections = subprocess.check_output(['llvm-readelf', '-S', row['object']], text=True)
        self.assertIn('raw_tracepoint', sections)
        report = json.loads((self.out / '0-program-entry.json').read_text())['increment']
        self.assertEqual(report['entry'], row['entry'])
        self.assertEqual(report['context_bytes'], 96)
        self.assertEqual(report['result_bits'], 32)
        self.assertGreater(report['role'], 0)
        self.assertFalse(list((self.work / 'functions').rglob('*.bc')))

    def test_context_entry_keeps_resumable_calls(self):
        self.source('int increment(unsigned long x) { unsigned long i = 0; '
                    'do { x += ++i; sample = x; } while (i < limit); return x; }')
        self.cfg['steps'] = [{'stage': 'lower', 'plugins': [str(PLUGINS / 'loops.so')],
                              'passes': 'p-loop-iterators,p-loop-steps,verify'}]
        row = self.row()
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertIn('P_LOOP_STEP\tincrement', (self.out / '0-0.log').read_text())
        symbols = subprocess.check_output(['llvm-nm', row['object']], text=True)
        for service in ('bpf_ebpfos_function_step_read', 'bpf_ebpfos_function_step_save'):
            self.assertIn(service, symbols)

    def test_lost_context_export_is_rejected_before_codegen(self):
        self.source('int increment(unsigned long x) { return x + 1; }')
        self.cfg['steps'] = [{'stage': 'lower', 'plugins': [],
                              'passes': 'internalize,globaldce,verify',
                              'args': ['-internalize-public-api-list=absent']}]
        row = self.row()
        self.assertEqual(row['stage'], 'entry_abi', row['reason'])
        self.assertIn('slot entry ABI changed', row['reason'])
        self.assertFalse((self.out / '0-codegen.log').exists())

    def test_wide_result_is_an_explicit_entry_failure(self):
        metadata = self.out / '0-program-entry.json'
        metadata.write_text('{"obsolete": true}')
        self.source('unsigned long increment(unsigned long x) { return x + 1; }')
        row = self.row()
        self.assertEqual(row['stage'], 'entry', row['reason'])
        self.assertIn('slot_result_not_u32_or_void', row['reason'])
        self.assertFalse(metadata.exists())


if __name__ == '__main__':
    unittest.main()
