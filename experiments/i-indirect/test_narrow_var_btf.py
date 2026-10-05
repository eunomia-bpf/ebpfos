#!/usr/bin/env python3
"""Check optimized native scalar storage and imports, without a guest claim."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
NAMES = ('narrow_large', 'read_warned.narrow_warned')


class NarrowStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).with_name('native-var-narrow-fixture.c')
        subprocess.run(['clang', '-g', '-O2', '-flto', '-c', str(source),
                        '-o', str(cls.work / 'lto.o')], check=True)
        # Keep another CU first: the narrowed globals retain their own
        # source scopes rather than acquiring the builder's default CU.
        unrelated = cls.work / 'unrelated.c'
        unrelated.write_text('__attribute__((used,noinline)) unsigned unrelated(unsigned x) '
                             '{ return x + 3; }\n')
        subprocess.run(['clang', '-g', '-O2', '-flto', '-c', str(unrelated),
                        '-o', str(cls.work / 'first.o')], check=True)
        env = {**os.environ, 'EBPFOS_NATIVE_VAR_DEBUG_PLUGIN': str(cls.native_plugin)}
        for name, linker in [('control', 'ld.lld'), ('debug', ROOT / 'scripts/lld-native-vars.sh')]:
            image = cls.work / name
            with (cls.work / (name + '-link.log')).open('w') as log:
                subprocess.run(['clang', '-no-pie', '--ld-path=' + str(linker),
                                '-Wl,--save-temps', str(cls.work / 'first.o'), str(cls.work / 'lto.o'),
                                '-o', str(image)], env=env, check=True,
                               stdout=log, stderr=subprocess.STDOUT)
            for arguments in ([], ['state']):
                subprocess.run([str(image), *arguments], check=True)
            subprocess.run(['llvm-objcopy', '--dump-section=.text=' + str(image) + '.text',
                            str(image)], check=True)
            with (cls.work / (name + '-btf.log')).open('w') as log:
                subprocess.run([str(cls.pahole), '--btf_features=var,global_var,encode_force',
                                '--btf_encode_detached=' + str(image) + '.btf', str(image)],
                               check=True, stdout=log, stderr=subprocess.STDOUT)

    def layout(self, image):
        output = subprocess.check_output([str(self.probe), str(image), '--layout'], text=True)
        return {row['name']: row for row in csv.DictReader(output.splitlines(), delimiter='\t')}

    def test_real_storage_and_native_semantics(self):
        control = self.layout(self.work / 'control.btf')
        debug = self.layout(self.work / 'debug.btf')
        for name in NAMES:
            self.assertNotIn(name, control)
            self.assertEqual(int(debug[name]['type_size']), 1)
            self.assertEqual(int(debug[name]['allocation_size']), 1)
        self.assertEqual((self.work / 'control.text').read_bytes(),
                         (self.work / 'debug.text').read_bytes())
        maps = [subprocess.check_output(['llvm-nm', '-n', '--print-size', str(self.work / name)])
                for name in ('control', 'debug')]
        self.assertEqual(*maps)
        subprocess.run([str(self.probe), str(self.work / 'debug.btf'), '--inventory'], check=True)

    def test_matching_runtime_storage_import_keeps_llvm_reconstruction(self):
        symbols = self.work / 'symbols.tsv'
        output = subprocess.check_output(['llvm-nm', '--defined-only', str(self.work / 'debug')],
                                         text=True)
        symbols.write_text(''.join(parts[2] + ' ' + parts[0] + '\n'
            for line in output.splitlines() if len(parts := line.split()) == 3
            and parts[2] in NAMES))
        # Source BTF has no VARs for these globals. Actual runtime BTF wins.
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(symbols),
               'EBPFOS_ROUTE_BTF': str(self.work / 'control.btf'),
               'EBPFOS_ROUTE_RUNTIME_BTF': str(self.work / 'debug.btf')}
        source = self.work / 'control.0.5.precodegen.bc'
        fixed = self.work / 'imports.bc'
        subprocess.run(['opt', '-load-pass-plugin=' + str(self.globals_plugin),
                        '-passes=ebpfos-native-globals,globaldce,verify', str(source),
                        '-o', str(fixed)], env=env, check=True)
        bpf = self.work / 'imports.o'
        subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        str(fixed), '-o', str(bpf)], check=True)
        rows = self.layout(bpf)
        for name in NAMES:
            self.assertEqual(rows[name]['section'], '.ksyms')
            self.assertEqual(int(rows[name]['type_size']), 1)
        # Host diagnostic: the transformed IR still reconstructs both C
        # values from the same byte storage schema. No kernel code is replaced.
        storage = self.work / 'storage.c'
        storage.write_text('unsigned char narrow_large;\n'
                           'unsigned char narrow_warned __asm__("read_warned.narrow_warned");\n')
        subprocess.run(['clang', '-no-pie', str(fixed), str(storage),
                        '-o', str(self.work / 'imports-host')],
                       check=True, capture_output=True)
        for arguments in ([], ['state']):
            subprocess.run([str(self.work / 'imports-host'), *arguments], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-plugin', type=Path, required=True)
    parser.add_argument('--globals-plugin', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    for key, value in vars(args).items():
        setattr(NarrowStorage, key, value.resolve())
    unittest.main(argv=['test_narrow_var_btf.py'])
