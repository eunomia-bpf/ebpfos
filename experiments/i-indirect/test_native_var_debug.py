#!/usr/bin/env python3
"""Test whole-link native debug metadata without generating product code."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]


class NativeDebug(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).with_name('native-var-link-fixture.c')
        definition = source.with_name('native-var-definition-fixture.c')
        subprocess.run(['clang', '-g', '-O2', '-c', str(definition),
                        '-o', str(cls.work / 'nonlto.o')], check=True)
        subprocess.run(['clang', '-g', '-O2', '-flto', '-c', str(source),
                        '-o', str(cls.work / 'lto.o')], check=True)
        env = {**os.environ, 'EBPFOS_NATIVE_VAR_DEBUG_PLUGIN': str(cls.plugin)}
        for name, linker in [('control', 'ld.lld'), ('debug', ROOT / 'scripts/lld-native-vars.sh')]:
            image = cls.work / name
            with (cls.work / (name + '-link.log')).open('w') as log:
                subprocess.run(['clang', '-no-pie', '--ld-path=' + str(linker),
                                '-Wl,-T,' + str(source.with_name('native-var-fixture.lds')),
                                str(cls.work / 'lto.o'), str(cls.work / 'nonlto.o'),
                                '-o', str(image)], env=env, check=True,
                               stdout=log, stderr=subprocess.STDOUT)
            subprocess.run([str(image.resolve())], check=True)
            subprocess.run(['llvm-objcopy', '--dump-section=.text=' + str(image) + '.text',
                            str(image)], check=True)
            with (cls.work / (name + '-btf.log')).open('w') as log:
                subprocess.run([str(cls.pahole), '--btf_features=var,encode_force',
                                '--btf_encode_detached=' + str(image) + '.btf', str(image)],
                               check=True, stdout=log, stderr=subprocess.STDOUT)

    def rows(self, name):
        output = subprocess.check_output([str(self.probe), str(self.work / (name + '.btf')),
                                          '--names'], text=True)
        return list(csv.DictReader(output.splitlines(), delimiter='\t'))

    def test_assembly_storage_and_honest_omissions(self):
        control = {r['name'] for r in self.rows('control')}
        debug = self.rows('debug')
        names = [r['name'] for r in debug]
        self.assertNotIn('assembly_scalar', control)
        self.assertIn('assembly_scalar', names)
        self.assertEqual(names.count('assembly_scalar'), 1)
        self.assertEqual(names.count('assembly_alias'), 1)
        for omitted in ['assembly_pointer', 'assembly_short', 'missing_weak',
                        'short_alias', 'percpu_alias']:
            self.assertNotIn(omitted, names)

    def test_native_definition_type_wins(self):
        rows = self.rows('debug')
        genuine = {r['type'] for r in rows if r['name'] == 'genuine_signed_type'}
        # pahole can retain duplicate defining VAR records. Every record must
        # use the real C definition's type, regardless of CU encoding order.
        self.assertEqual({r['type'] for r in rows if r['name'] == 'defined_nonlto'}, genuine)

    def test_native_instructions_unchanged(self):
        self.assertEqual((self.work / 'control.text').read_bytes(),
                         (self.work / 'debug.text').read_bytes())

    def test_not_registered_at_per_file_optimization(self):
        source = Path(__file__).with_name('native-var-link-fixture.c')
        image = self.work / 'perfile.o'
        subprocess.run(['clang', '-g', '-O2', '-fpass-plugin=' + str(self.plugin),
                        '-c', str(source), '-o', str(image)], check=True)
        dump = subprocess.check_output(['llvm-dwarfdump', '--name=assembly_scalar',
                                         str(image)], text=True)
        self.assertNotIn('DW_TAG_variable', dump)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--work', type=Path, default=ROOT / '.build/i-native-btf/link-fixture')
    args = parser.parse_args()
    NativeDebug.plugin = args.plugin.resolve()
    NativeDebug.pahole = args.pahole.resolve()
    NativeDebug.probe = args.probe.resolve()
    NativeDebug.work = args.work.resolve()
    unittest.main(argv=['test_native_var_debug.py'])
