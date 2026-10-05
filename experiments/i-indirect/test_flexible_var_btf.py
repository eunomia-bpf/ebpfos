#!/usr/bin/env python3
"""Check actual initialized C flexible-array storage, using libbpf diagnostics."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import unittest


class FlexibleStorage(unittest.TestCase):
    def test_initialized_tail_preserves_prefix_type_and_real_extent(self):
        self.work.mkdir(parents=True, exist_ok=True)
        image = self.work / 'fixture'
        source = Path(__file__).with_name('flexible-var-fixture.c')
        subprocess.run(['clang', '-g', '-O2', '-no-pie', str(source),
                        '-o', str(image)], check=True)
        subprocess.run([str(image)], check=True)
        data = self.work / 'fixture.btf'
        with (self.work / 'encoder.log').open('w') as log:
            subprocess.run([str(self.pahole), '--btf_features=var,global_var,encode_force',
                            '--btf_encode_detached=' + str(data), str(image)],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        output = subprocess.check_output([str(self.probe), str(data), '--layout'], text=True)
        rows = list(csv.DictReader(output.splitlines(), delimiter='\t'))
        sizes = {r['name']: (int(r['type_size']), int(r['allocation_size'])) for r in rows}
        self.assertEqual(sizes, {'extended': (8, 24), 'qualified': (8, 16),
                                 'ordinary': (16, 16)})
        subprocess.run([str(self.probe), str(data), '--inventory'], check=True)

    def test_import_uses_exact_flexible_allocation_and_preserves_type(self):
        self.work.mkdir(parents=True, exist_ok=True)
        source = Path(__file__).with_name('flexible-var-fixture.c')
        image = self.work / 'import-native'
        data = self.work / 'import-native.btf'
        bitcode = self.work / 'import.bc'
        subprocess.run(['clang', '-g', '-O2', '-no-pie', str(source),
                        '-o', str(image)], check=True)
        subprocess.run(['clang', '-g', '-O2', '-emit-llvm', '-c', str(source),
                        '-o', str(bitcode)], check=True)
        subprocess.run([str(self.pahole), '--btf_features=var,global_var,encode_force',
                        '--btf_encode_detached=' + str(data), str(image)], check=True)
        symbols = self.work / 'import-symbols.tsv'

        def addresses(native):
            rows = subprocess.check_output(['llvm-nm', '--defined-only', str(native)], text=True)
            symbols.write_text(''.join(parts[2] + ' ' + parts[0] + '\n'
                for line in rows.splitlines() if len(parts := line.split()) == 3
                and parts[2] in {'extended', 'qualified', 'ordinary'}))

        addresses(image)
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(symbols),
               'EBPFOS_ROUTE_BTF': str(data)}
        fixed = self.work / 'import-fixed.bc'
        command = ['opt', '-load-pass-plugin=' + str(self.plugin),
                   '-passes=ebpfos-native-globals,globaldce,verify', str(bitcode),
                   '-o', str(fixed)]
        subprocess.run(command, env=env, check=True)
        output = self.work / 'import-fixed.o'
        subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        str(fixed), '-o', str(output)], check=True)
        layout = subprocess.check_output([str(self.probe), str(output), '--layout'], text=True)
        rows = list(csv.DictReader(layout.splitlines(), delimiter='\t'))
        imported = next(row for row in rows if row['name'] == 'extended')
        self.assertEqual(imported['section'], '.ksyms')
        self.assertEqual(int(imported['type_size']), 8)

        # A different target allocation cannot satisfy the source's 24-byte
        # definition merely because it has the same flexible prefix type.
        short_source = self.work / 'short.c'
        short_source.write_text('struct flexible { unsigned long prefix; unsigned long tail[]; };\n'
                                'struct flexible extended = {7, {11}};\n'
                                'int main(void) { return extended.tail[0] != 11; }\n')
        short_image = self.work / 'short'
        short_data = self.work / 'short.btf'
        subprocess.run(['clang', '-g', '-O2', '-no-pie', str(short_source),
                        '-o', str(short_image)], check=True)
        subprocess.run([str(self.pahole), '--btf_features=var,global_var,encode_force',
                        '--btf_encode_detached=' + str(short_data), str(short_image)], check=True)
        addresses(short_image)
        env['EBPFOS_ROUTE_BTF'] = str(short_data)
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('native_global_btf_storage_mismatch: extended', result.stderr)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--globals-plugin', type=Path, required=True)
    args = parser.parse_args()
    FlexibleStorage.pahole = args.pahole.resolve()
    FlexibleStorage.probe = args.probe.resolve()
    FlexibleStorage.work = args.work.resolve()
    FlexibleStorage.plugin = args.globals_plugin.resolve()
    unittest.main(argv=['test_flexible_var_btf.py'])
