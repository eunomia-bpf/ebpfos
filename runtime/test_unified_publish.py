#!/usr/bin/env python3
"""Emit the typed export and tracing load entry together; host only."""
import json
import ctypes
import os
from pathlib import Path
import subprocess
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

PLUGINS = Path(os.environ.get('UNIFIED_PUBLISH_PLUGINS', fixtures.ROOT / '.build/r-f696-route/unified-current'))


def open_error(path):
    library = ctypes.CDLL(str(fixtures.ROOT / '.build/libbpf-syscall-probe/build/libbpf.so'))
    library.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    library.bpf_object__open_file.restype = ctypes.c_void_p
    library.libbpf_get_error.argtypes = [ctypes.c_void_p]
    library.libbpf_get_error.restype = ctypes.c_long
    library.bpf_object__close.argtypes = [ctypes.c_void_p]
    obj = library.bpf_object__open_file(os.fsencode(path), None)
    error = library.libbpf_get_error(obj)
    if not error:
        library.bpf_object__close(obj)
    return error


class PublishRecipeTest(unittest.TestCase):
    setUp = fixtures.PipelineTest.setUp
    tearDown = fixtures.PipelineTest.tearDown

    def typed_recipe(self):
        self.cfg.update(entry_mode='typed-export', program_type='TRACING',
            entry_steps=[{'plugins': [str(PLUGINS / 'route_publish.so')],
                          'passes': 'ebpfos-route-publish-entry,verify', 'report': True}],
            steps=[{'stage': 'lower', 'plugins': [str(PLUGINS / 'abi.so')],
                    'passes': 'ebpfos-pack-defined-return,ebpfos-pack-defined-abi,internalize,globaldce,verify',
                    'args': ['-internalize-public-api-list=ebpfos_function_entry,ebpfos_program,ebpfos_entry_license']}])

    def test_one_object_keeps_typed_export_and_load_entry(self):
        self.typed_recipe()
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(row['entry'], 'ebpfos_program')
        report = json.loads((self.out / '0-program-entry.json').read_text())['increment']
        self.assertEqual(report['typed_entry'], 'ebpfos_function_entry')
        self.assertEqual(report['entry_mode'], 'typed-export')
        self.assertEqual(report['program_type'], 26)
        symbols = subprocess.check_output(['llvm-nm', row['object']], text=True)
        for symbol in ('ebpfos_function_entry', 'ebpfos_program', 'ebpfos_entry_license'):
            self.assertIn(symbol, symbols)
        sections = subprocess.check_output(['llvm-readelf', '-S', row['object']], text=True)
        self.assertIn('fentry/increment', sections)
        # LLVM emitted an unusable call relocation when the typed export kept
        # .text.ebpfos.entry. Open the exact object through libbpf as well.
        self.assertEqual(open_error(row['object']), 0)
        self.assertEqual(len(list((self.work / 'objects').glob('*.o'))), 1)
        self.assertIsNone(json.loads((self.out / 'summary.json').read_text())['running'])

    def test_native_global_is_imported_before_private_abi_lowering(self):
        self.typed_recipe()
        (self.work / 'fixture.c').write_text(
            'unsigned long live_counter __attribute__((section("native_counter"))) = 9;\n'
            'unsigned long increment(unsigned long x) { return live_counter + x; }\n')
        for flags, output in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
            subprocess.run(['clang', '-O1', '-g', *flags, '-c', self.work / 'fixture.c',
                            '-o', self.work / output], check=True)
        subprocess.run(['pahole', '-J', self.work / 'source.o'], check=True)
        before = (self.work / 'source.bc').read_bytes()
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(open_error(row['object']), -4005)
        addresses = self.work / 'native-addresses.tsv'
        addresses.write_text('live_counter\t0\n')  # Host ELF symbol membership, not runtime authority.
        self.cfg['env'] = {'EBPFOS_NATIVE_ADDRESSES': str(addresses)}
        self.cfg['steps'].insert(0, {'stage': 'lower',
            'plugins': [str(PLUGINS / 'route_globals.so')],
            'passes': 'ebpfos-native-globals,globaldce,verify'})
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(open_error(row['object']), 0)
        symbols = subprocess.check_output(['llvm-nm', row['object']], text=True)
        self.assertIn('U live_counter', symbols)
        self.assertEqual((self.work / 'source.bc').read_bytes(), before)
        self.assertIsNone(json.loads((self.out / 'summary.json').read_text())['accepted'])


if __name__ == '__main__':
    unittest.main()
