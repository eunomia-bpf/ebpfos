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
LOWERING = Path(os.environ.get('UNIFIED_LOWERING_DIR', ROOT / '.build/r-unified/lowering'))
OLD_ABI = Path(os.environ.get('ROUTE_ABI_CONTROL_PLUGIN', ROOT / '.build/r-f696-route/normal-entry/abi.so'))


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
                    'btf': str(self.work / 'source.o'), 'entry_plugin': str(PLUGIN),
                    'native_abi_plugin': str(PLUGIN.with_name('route_native_abi.so'))}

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
        compiler = json.loads((self.out / 'compiler-config.json').read_text())
        self.assertEqual(compiler['btf'], self.cfg['btf'])
        self.assertTrue(Path(compiler['native_abi']).is_file())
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

    def test_native_ipo_mismatch_is_an_entry_failure(self):
        (self.work / 'fixture.c').write_text('unsigned long increment(void) { return 42; }\n')
        subprocess.run(['clang', '-O1', '-g', '-emit-llvm', '-c', str(self.work / 'fixture.c'),
                        '-o', str(self.work / 'source.bc')], check=True)
        pipeline.build(self.cfg, self.work, self.out)
        rows = pipeline.table(self.out / 'build.tsv')
        self.assertEqual(rows[0]['stage'], 'entry')
        self.assertEqual(rows[0]['reason'], 'native_argument_count')
        self.assertFalse(list((self.work / 'objects').glob('*.o')))

    @unittest.skipUnless((LOWERING / 'lifter.so').exists(), 'build C++ lowering plugins first')
    def test_native_fentry_is_removed_before_bpf_codegen(self):
        subprocess.run(['clang', '-O1', '-g', '-pg', '-mfentry', '-emit-llvm', '-c',
                        str(self.work / 'fixture.c'), '-o', str(self.work / 'source.bc')], check=True)
        # This native instrumentation reaches LLVM's BPF object writer unless
        # the compiler removes its target attribute. Check the real rejection.
        pipeline.build(self.cfg, self.work, self.out)
        self.assertIn('MCInst 26', pipeline.table(self.out / 'build.tsv')[0]['reason'])
        forms = self.work / 'forms.tsv'
        forms.write_text('id\tkind\tunused\tasm_or_intrinsic_b64\tconstraints_b64\t'
                         'signature_b64\tside_effect\tcall_kind\tu8\tu9\tu10\tlowering\n')
        cfg = {**self.cfg, 'env': {'P_X86_TABLE': str(forms)},
               'lowering': {name: str(LOWERING / (name + '.so'))
                            for name in ('sections', 'machine', 'lifter')}}
        pipeline.build(cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertTrue(Path(row['object']).exists())

    def test_missing_guest_does_not_claim_execution(self):
        with self.assertRaisesRegex(ValueError, 'execution remains unmeasured'):
            pipeline.run_guest(self.cfg, self.work, self.out)

    def test_native_baseline_cannot_enter_context_guest(self):
        marker = self.work / 'called'
        cfg = {**self.cfg, 'entry_mode': 'native',
               'guest_command': ['touch', str(marker)]}
        for phase in (pipeline.run_guest, pipeline.round_run):
            with self.assertRaisesRegex(ValueError, 'not L1 context programs'):
                phase(cfg, self.work, self.out)
        self.assertFalse(marker.exists())
        self.assertFalse((self.out / 'extract.log').exists())

    def test_denied_declaration_is_reported_as_an_import(self):
        row = {'id': '1', 'function': 'root', 'unit': '',
               'unavailable_native_imports': '1'}
        result = pipeline.build_one(row, self.cfg, self.work, self.out)
        self.assertEqual((result['stage'], result['reason']),
                         ('extract', 'unavailable_native_import'))

    @unittest.skipUnless(OLD_ABI.exists(), 'old private ABI packer needed for regression')
    def test_changed_native_entry_is_rejected_before_codegen(self):
        (self.work / 'fixture.c').write_text('unsigned long increment(unsigned long a, '
            'unsigned long b, unsigned long c, unsigned long d, unsigned long e, '
            'unsigned long f, unsigned long g) { return a+b+c+d+e+f+g; }\n')
        for mode, output in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
            subprocess.run(['clang', '-O1', '-g', *mode, '-c', str(self.work / 'fixture.c'),
                            '-o', str(self.work / output)], check=True)
        subprocess.run(['pahole', '-J', str(self.work / 'source.o')], check=True)
        cfg = {**self.cfg, 'steps': [{'stage': 'lower', 'plugins': [str(OLD_ABI)],
                                    'passes': 'ebpfos-pack-defined-abi,verify'}]}
        pipeline.build(cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'entry_abi', row['reason'])
        self.assertIn('native entry ABI changed during lowering', row['reason'])
        self.assertFalse(list((self.work / 'objects').glob('*.o')))
        self.assertFalse((self.out / '0-codegen.log').exists())


if __name__ == '__main__':
    unittest.main()
