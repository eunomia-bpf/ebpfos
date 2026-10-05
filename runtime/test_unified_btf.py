#!/usr/bin/env python3
"""Real pipeline emission must consume native BTF import recovery."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

sys.path.insert(0, str(fixtures.ROOT / 'tools/componentizer'))
from test_btf_types import run
from test_elf_types import sections

BTF_PLUGIN = Path(os.environ.get('UNIFIED_BTF_PLUGIN', fixtures.ROOT / '.build/v-btf-types/btf-types.so'))
SOURCE = r'''
struct child { unsigned long value; struct child *next; };
#ifdef NATIVE
struct child *native_child(struct child *p) { return p->next; }
#else
extern struct child *native_child(struct child *p) __attribute__((section(".ksyms")));
#endif
int increment(struct child *p) { return native_child(p)->value; }
'''


class BTFRecipeTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown

    def fixture(self):
        (self.work / 'fixture.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', self.work / 'fixture.c',
            '-o', self.work / 'precise.bc')
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE', '-c',
            self.work / 'fixture.c', '-o', self.work / 'source.o')
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs',
                    'core', 'irreader', 'bitwriter').stdout.split()
        lib = fixtures.ROOT / '.build/libbpf-syscall-probe/build'
        run('clang++', fixtures.ROOT / 'tools/componentizer/test_btf_type_ir.cpp',
            '-I', fixtures.ROOT / 'kernel/tools/lib', '-L', lib, '-lbpf',
            '-Wl,-rpath,' + str(lib), '-o', self.work / 'inspect', *flags)
        run(self.work / 'inspect', '--erase-imports', self.work / 'precise.bc',
            self.work / 'source.bc')
        self.cfg['native_abi'] = str(self.work / 'precise.bc')
        self.cfg['env'] = {'EBPFOS_TYPE_BTF': self.cfg['btf']}
        return {'stage': 'lower', 'plugins': [str(BTF_PLUGIN)],
                'passes': 'ebpfos-btf-types,verify'}

    def test_recovered_import_reaches_the_single_emitted_object(self):
        step = self.fixture()
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        object_path = Path(row['object'])
        control = sections(object_path.read_bytes())[1]
        comparison = [self.work / 'inspect', self.work / 'source.o',
                      self.work / 'source.bc', object_path, 'imports-only']
        self.assertNotEqual(subprocess.run(comparison, capture_output=True).returncode, 0)
        self.cfg['pre_entry_steps'] = [step]
        self.cfg['steps'] = [step]
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        run(*comparison)
        candidate = sections(object_path.read_bytes())[1]
        self.assertNotEqual(control['.BTF'][1], candidate['.BTF'][1])
        self.assertTrue(all(data == candidate[name][1] for name, (header, data)
                            in control.items() if header[2] & 4))
        first = json.loads((self.out / '0-before-entry-0.stdout').read_text())
        second = json.loads((self.out / '0-0.stdout').read_text())
        self.assertEqual(first['import_prototypes'], 1)
        self.assertEqual(second['import_prototypes'], 0)
        self.assertFalse(list((self.work / 'functions').rglob('*.bc')))
        self.assertTrue((self.work / 'source.bc').exists())
        self.assertIsNone(json.loads((self.out / 'summary.json').read_text())['accepted'])

    def test_failed_recovery_preserves_the_cut_input_and_reports_lowering(self):
        step = self.fixture()
        before = (self.work / 'source.bc').read_bytes()
        self.cfg['pre_entry_steps'] = [{**step, 'env': {'EBPFOS_TYPE_BTF': str(self.work / 'absent.btf')}}]
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'lower')
        self.assertFalse(list((self.work / 'objects').glob('*.o')))
        self.assertFalse(list((self.work / 'functions').rglob('*.bc')))
        self.assertEqual((self.work / 'source.bc').read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
