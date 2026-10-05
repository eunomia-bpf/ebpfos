#!/usr/bin/env python3
"""Real pipeline emission must consume native BTF import recovery."""
import json
import ctypes
import os
from pathlib import Path
import subprocess
import struct
import sys
import unittest

import test_unified as fixtures
import unified_cohort as pipeline

sys.path.insert(0, str(fixtures.ROOT / 'tools/componentizer'))
from test_btf_types import run
from test_elf_types import sections
from test_abi_frame_types import btf_types

BTF_PLUGIN = Path(os.environ.get('UNIFIED_BTF_PLUGIN', fixtures.ROOT / '.build/v-btf-types/btf-types.so'))
PUBLISH_PLUGIN = Path(os.environ.get('UNIFIED_PUBLISH_PLUGIN', fixtures.ROOT / '.build/i-indirect/route_publish.so'))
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

    def publish_recipe(self):
        self.cfg.update(
            entry_mode='typed-export', program_type='TRACING',
            entry_steps=[{'plugins': [str(PUBLISH_PLUGIN)],
                          'passes': 'ebpfos-route-publish-entry,verify', 'report': True}],
            steps=[{'stage': 'lower', 'plugins': [],
                    'passes': 'internalize,globaldce,verify',
                    'args': ['-internalize-public-api-list=ebpfos_function_entry,'
                             'ebpfos_program,ebpfos_entry_license']}])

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

    @unittest.skipUnless(PUBLISH_PLUGIN.exists(), 'build the C++ tracing admission pass first')
    def test_recovered_import_survives_typed_export_and_tracing_admission(self):
        step = self.fixture()
        self.publish_recipe()
        comparison = [self.work / 'inspect', self.work / 'source.o',
                      self.work / 'source.bc', self.work / 'objects/0.o', 'imports-only']
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertNotEqual(subprocess.run(comparison, capture_output=True).returncode, 0)
        control = sections(Path(row['object']).read_bytes())[1]
        self.cfg['pre_entry_steps'] = [step]
        self.cfg['steps'] = [step, step, *self.cfg['steps']]
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(row['entry'], 'ebpfos_program')
        run(*comparison)
        candidate = sections(Path(row['object']).read_bytes())[1]
        self.assertNotEqual(control['.BTF'][1], candidate['.BTF'][1])
        self.assertTrue(all(data == candidate[name][1] for name, (header, data)
                            in control.items() if header[2] & 4))
        types = btf_types(Path(row['object']))
        export = next(t for t in types.values() if t['kind'] == 12 and t['name'] == 'ebpfos_function_entry')
        prototype = types[export['target']]
        self.assertEqual(prototype['count'], 1)
        _, parameter = struct.unpack_from('<II', prototype['payload'])
        self.assertEqual(types[parameter]['kind'], 2)
        record = types[types[parameter]['target']]
        self.assertEqual((record['kind'], record['name'], record['target']), (4, 'child', 16))
        tags = [t for t in types.values() if t['kind'] == 17 and t['target'] ==
                next(i for i, t in types.items() if t is export)]
        self.assertEqual([(t['name'], struct.unpack('<i', t['payload'])[0]) for t in tags],
                         [('arg:untrusted', 0)])
        self.assertEqual(json.loads((self.out / '0-0.stdout').read_text())['call_parameters'], 2)
        self.assertEqual(json.loads((self.out / '0-1.stdout').read_text())['call_parameters'], 0)
        self.assertIn('fentry/increment', candidate)
        self.assertEqual(candidate['license'][1], b'GPL\0')
        # IR verification and BTF parsing do not catch a subprogram emitted
        # outside .text: libbpf then rejects the admission root's call relocation.
        lib = ctypes.CDLL(str(fixtures.ROOT / '.build/libbpf-syscall-probe/build/libbpf.so'))
        lib.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        lib.bpf_object__open_file.restype = ctypes.c_void_p
        lib.libbpf_get_error.argtypes = [ctypes.c_void_p]
        lib.libbpf_get_error.restype = ctypes.c_long
        lib.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = lib.bpf_object__open_file(os.fsencode(row['object']), None)
        error = lib.libbpf_get_error(obj)
        if not error:
            lib.bpf_object__close(obj)
        self.assertEqual(error, 0)
        report = json.loads((self.out / '0-program-entry.json').read_text())['increment']
        self.assertEqual(report['typed_entry'], 'ebpfos_function_entry')
        self.assertIsNone(json.loads((self.out / 'summary.json').read_text())['accepted'])

    @unittest.skipUnless(PUBLISH_PLUGIN.exists(), 'build the C++ tracing admission pass first')
    def test_incompatible_or_erased_export_record_gets_no_call_contract(self):
        step = self.fixture()
        self.publish_recipe()
        self.cfg['pre_entry_steps'] = [step]
        self.cfg['steps'] = [step, *self.cfg['steps']]
        for source in (
                'struct child { unsigned long other; struct child *next; };'
                'int increment(struct child *p) { return p->other; }',
                'struct child { unsigned long value; struct child *next; };'
                'int increment(void *p) { return ((struct child *)p)->value; }'):
            with self.subTest(source=source):
                (self.work / 'wrong.c').write_text(source)
                run('clang', '-O1', '-g', '-emit-llvm', '-c', self.work / 'wrong.c',
                    '-o', self.work / 'source.bc')
                pipeline.build(self.cfg, self.work, self.out)
                row = pipeline.table(self.out / 'build.tsv')[0]
                self.assertEqual(row['stage'], 'built', row['reason'])
                self.assertEqual(json.loads((self.out / '0-0.stdout').read_text())['call_parameters'], 0)
                self.assertFalse(any(t['kind'] == 17 and t['name'] == 'arg:untrusted'
                                     for t in btf_types(Path(row['object'])).values()))

    @unittest.skipUnless(PUBLISH_PLUGIN.exists(), 'build the C++ tracing admission pass first')
    def test_anonymous_native_record_gets_no_call_contract(self):
        step = self.fixture()
        source = 'typedef struct { unsigned long value; } node; int increment(node *p) { return p->value; }'
        (self.work / 'anonymous.c').write_text(source)
        for mode, output in [(['-emit-llvm'], 'source.bc'), (['-target', 'bpf'], 'source.o')]:
            run('clang', '-O1', '-g', *mode, '-c', self.work / 'anonymous.c', '-o', self.work / output)
        self.cfg['native_abi'] = str(self.work / 'source.bc')
        self.publish_recipe()
        self.cfg['pre_entry_steps'] = [step]
        self.cfg['steps'] = [step, *self.cfg['steps']]
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        self.assertEqual(json.loads((self.out / '0-0.stdout').read_text())['call_parameters'], 0)
        self.assertFalse(any(t['kind'] == 17 and t['name'] == 'arg:untrusted'
                             for t in btf_types(Path(row['object'])).values()))

    @unittest.skipUnless(PUBLISH_PLUGIN.exists(), 'build the C++ tracing admission pass first')
    def test_native_parameter_identity_retains_partial_source_graph(self):
        native = ('struct leaf { unsigned long value; }; '
                  'struct child { unsigned long value; struct leaf '
                  '__attribute__((btf_type_tag("user"))) *next; char tail[]; }; '
                  'int increment(struct child *p) { return p->value; } '
                  'unsigned long leaf_value(struct leaf *p) { return p->value; }')
        (self.work / 'native.c').write_text(native)
        run('clang', '-O1', '-g', '-target', 'bpf', '-c', self.work / 'native.c',
            '-o', self.work / 'source.o')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', self.work / 'native.c',
            '-o', self.work / 'native.bc')
        self.cfg['native_abi'] = str(self.work / 'native.bc')
        self.cfg['env'] = {'EBPFOS_TYPE_BTF': self.cfg['btf']}
        self.publish_recipe()
        step = {'stage': 'lower', 'plugins': [str(BTF_PLUGIN)],
                'passes': 'ebpfos-btf-types,verify'}
        self.cfg['pre_entry_steps'] = [step]
        self.cfg['steps'] = [step, step, *self.cfg['steps']]
        cases = [
            ('struct leaf; struct child { unsigned long value; struct leaf *next; char tail[]; };', 1),
            ('struct leaf; struct child { unsigned long other; struct leaf *next; char tail[]; };', 0),
            ('struct leaf { unsigned long other; }; struct child { unsigned long value; struct leaf *next; char tail[]; };', 0),
            ('struct leaf; struct child { unsigned long value; struct leaf __attribute__((btf_type_tag("wrong"))) *next; char tail[]; };', 0),
            ('struct child;', 0),
        ]
        for declaration, expected in cases:
            with self.subTest(declaration=declaration):
                (self.work / 'partial.c').write_text(declaration +
                    ' int increment(struct child *p) { return p != 0; }')
                run('clang', '-O1', '-g', '-emit-llvm', '-c', self.work / 'partial.c',
                    '-o', self.work / 'source.bc')
                pipeline.build(self.cfg, self.work, self.out)
                row = pipeline.table(self.out / 'build.tsv')[0]
                self.assertEqual(row['stage'], 'built', row['reason'])
                self.assertEqual(json.loads((self.out / '0-0.stdout').read_text())['call_parameters'], 2 * expected)
                self.assertEqual(json.loads((self.out / '0-1.stdout').read_text())['call_parameters'], 0)
                types = btf_types(Path(row['object']))
                export_id = next(i for i, t in types.items() if t['kind'] == 12 and
                                 t['name'] == 'ebpfos_function_entry')
                tags = [t for t in types.values() if t['kind'] == 17 and t['target'] == export_id]
                self.assertEqual([(t['name'], struct.unpack('<i', t['payload'])[0]) for t in tags],
                                 [('arg:untrusted', 0)] if expected else [])
                if expected:
                    # No native graph is substituted: the nested source leaf
                    # remains a forward declaration in emitted object BTF.
                    self.assertTrue(any(t['kind'] == 7 and t['name'] == 'leaf'
                                        for t in types.values()))

    @unittest.skipUnless(PUBLISH_PLUGIN.exists(), 'build the C++ tracing admission pass first')
    def test_original_global_definition_has_its_own_native_contract(self):
        step = self.fixture()
        self.publish_recipe()
        self.cfg['pre_entry_steps'] = [step]
        # Retain the original definition's global linkage to exercise the
        # independently verified global body as well as its generated export.
        self.cfg['steps'] = [step, step]
        pipeline.build(self.cfg, self.work, self.out)
        row = pipeline.table(self.out / 'build.tsv')[0]
        self.assertEqual(row['stage'], 'built', row['reason'])
        types = btf_types(Path(row['object']))
        for name in ('increment', 'ebpfos_function_entry'):
            ident, function = next((i, t) for i, t in types.items()
                                   if t['kind'] == 12 and t['name'] == name)
            self.assertEqual(function['count'], 1)  # BTF_FUNC_GLOBAL
            tags = [t for t in types.values() if t['kind'] == 17 and t['target'] == ident]
            self.assertEqual([(t['name'], struct.unpack('<i', t['payload'])[0]) for t in tags],
                             [('arg:untrusted', 0)])
        self.assertEqual(json.loads((self.out / '0-before-entry-0.stdout').read_text())['call_parameters'], 0)
        self.assertEqual(json.loads((self.out / '0-0.stdout').read_text())['call_parameters'], 2)
        self.assertEqual(json.loads((self.out / '0-1.stdout').read_text())['call_parameters'], 0)


if __name__ == '__main__':
    unittest.main()
