#!/usr/bin/env python3
"""Exercise ELF/DWARF storage diagnostics; generate no product code."""
import argparse
import csv
from pathlib import Path
import subprocess
import unittest

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())


class StaticStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work.mkdir(parents=True, exist_ok=True)
        cls.image = cls.work / 'fixture'
        subprocess.run(['clang', '-g', '-O2', '-no-pie',
                        str(Path(__file__).with_name('static-var-fixture.c')),
                        '-o', str(cls.image)], check=True)

    def names(self, global_var):
        data = self.work / ('global.btf' if global_var else 'percpu.btf')
        features = 'var,encode_force' + (',global_var' if global_var else '')
        with data.with_suffix('.log').open('w') as log:
            subprocess.run([str(self.pahole), '--btf_encode_detached=' + str(data),
                            '--btf_features=' + features, str(self.image)],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        output = subprocess.check_output([str(self.probe), str(data), '--names'], text=True)
        return {row['name']: row['type'] for row in csv.DictReader(output.splitlines(), delimiter='\t')}

    def test_global_layout_and_original_native_semantics(self):
        data = self.work / 'global.btf'
        self.names(True)
        output = subprocess.check_output([str(self.probe), str(data), '--layout'], text=True)
        rows = {row['name']:row for row in csv.DictReader(output.splitlines(),delimiter='\t')}
        self.assertEqual((int(rows['native_global']['type_size']),
                          int(rows['native_global']['allocation_size'])),(16,16))
        for arguments,expected in (([],17),(['state'],18)):
            self.assertEqual(subprocess.run([str(self.image),*arguments]).returncode,expected)

    # Upstream pahole v1.31 omits these function-local storage identities.
    # The deleted native metadata patch is not part of this diagnostic.
    @unittest.expectedFailure
    def test_exact_storage_and_honest_omissions(self):
        names = self.names(True)
        self.assertEqual(set(names), {'native_global', 'get_local.local', 'get_other.local'})
        self.assertEqual(names['get_local.local'], names['native_global'])
        self.assertEqual(names['get_other.local'], names['native_global'])
        # The ambiguous alias and the optimized 8-byte -> 1-byte allocation
        # are in the ELF, but neither may acquire an invented BTF identity.

    def test_percpu_feature_does_not_enable_static_storage(self):
        self.assertEqual(self.names(False), {})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pahole', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--work', type=Path, default=ROOT / '.build/i-native-btf/fixture-test')
    args = parser.parse_args()
    StaticStorage.pahole = args.pahole.resolve()
    StaticStorage.probe = args.probe.resolve()
    StaticStorage.work = args.work.resolve()
    unittest.main(argv=['test_static_var_btf.py'])
