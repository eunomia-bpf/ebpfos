#!/usr/bin/env python3
"""Host orchestration checks using real LLVM tools; no admission claims."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import unified_cohort as pipeline

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path(os.environ.get('ROUTE_ENTRY_PLUGIN', ROOT / '.build/i-indirect/route_entry.so'))


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='r-unified-')
        self.work = Path(self.temp.name)
        self.out = self.work / 'results'
        self.out.mkdir()
        (self.work / 'units').mkdir()
        (self.work / 'fixture.c').write_text('unsigned long increment(unsigned long x) { return x+1; }\n')
        for mode, output in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
            subprocess.run(['clang', '-O1', '-g', *mode, '-c', str(self.work / 'fixture.c'),
                            '-o', str(self.work / output)], check=True)
        subprocess.run(['pahole', '-J', str(self.work / 'source.o')], check=True)
        (self.work / 'cohort.tsv').write_text('function\nincrement\nabsent\n')
        (self.work / 'units/functions.tsv').write_text('id\tfunction\tunit\n0\tincrement\t' + str(self.work / 'source.bc') + '\n')
        self.cfg = {'cohort': str(self.work / 'cohort.tsv'), 'input': str(self.work / 'source.bc'),
                    'btf': str(self.work / 'source.o'), 'entry_plugin': str(PLUGIN)}

    def tearDown(self):
        self.temp.cleanup()

    def test_inspect_is_not_admission(self):
        pipeline.inspect(self.cfg, self.work, self.out)
        result = json.loads((self.out / 'summary.json').read_text())
        self.assertEqual(result['entry_ready'], 1)
        self.assertEqual(result['entry_failures'], {'source_definition_missing': 1})
        self.assertIsNone(result['built'])
        self.assertIsNone(result['running'])

    def test_one_codegen_and_missing_unit_stage(self):
        pipeline.build(self.cfg, self.work, self.out)
        rows = pipeline.table(self.out / 'build.tsv')
        self.assertEqual([r['stage'] for r in rows], ['built', 'extract'])
        self.assertEqual(rows[0]['entry'], 'ebpfos_function_entry')
        self.assertTrue(Path(rows[0]['object']).exists())
        # Confirm the sole object contains the real typed entry from C++.
        symbols = subprocess.check_output(['llvm-nm', rows[0]['object']], text=True)
        self.assertIn('ebpfos_function_entry', symbols)
        self.assertIn('increment', symbols)
        result = json.loads((self.out / 'summary.json').read_text())
        self.assertIsNone(result['accepted'])
        self.assertIsNone(result['running'])
        self.assertFalse(list((self.work / 'functions').rglob('*.bc')))

    def test_codegen_failure_removes_partial_object(self):
        (self.work / 'fixture.c').write_text('unsigned long increment(unsigned long x) { asm volatile("nop"); return x+1; }\n')
        subprocess.run(['clang', '-O1', '-g', '-emit-llvm', '-c', str(self.work / 'fixture.c'),
                        '-o', str(self.work / 'source.bc')], check=True)
        (self.work / 'objects').mkdir()
        (self.work / 'objects/0.o').write_bytes(b'stale')
        pipeline.build(self.cfg, self.work, self.out)
        rows = pipeline.table(self.out / 'build.tsv')
        self.assertEqual(rows[0]['stage'], 'codegen')
        self.assertIn('error:', rows[0]['reason'])
        self.assertFalse((self.work / 'objects/0.o').exists())
        self.assertEqual(pipeline.table(self.out / 'outcomes.tsv')[0]['first_failure_stage'], 'codegen')

    def test_missing_guest_does_not_claim_execution(self):
        with self.assertRaisesRegex(ValueError, 'execution remains unmeasured'):
            pipeline.run_guest(self.cfg, self.work, self.out)


if __name__ == '__main__':
    unittest.main()
