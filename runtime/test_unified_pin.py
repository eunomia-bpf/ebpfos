#!/usr/bin/env python3
"""Published input-path diagnostics; no admission or execution claims."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from prepare_unified import ROOT, canonical_inputs


class PublishedPinTest(unittest.TestCase):
    def test_assembly_constants_and_ambiguous_targets_are_not_addresses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tool = root / 'native-symbols'
            subprocess.run(['nice', '-n', '10', 'clang++', '-std=c++17', '-O2',
                            ROOT / 'runtime/native_symbols.cpp', '-o', tool], check=True)
            symbols = root / 'System.map'
            symbols.write_text('0000000000000000 a _XFER\n'
                               '0000000000000010 a _XFER\n'
                               'ffffffff81000000 T target\n'
                               'ffffffff81000000 T target\n'
                               '0000000000000000 D per_cpu_first\n'
                               'ffffffff81001000 t duplicate\n'
                               'ffffffff81002000 t duplicate\n')
            output = root / 'addresses.tsv'
            result = subprocess.run([tool, symbols, output], check=True,
                                    text=True, capture_output=True)
            self.assertEqual(output.read_text(), 'per_cpu_first\t0000000000000000\n'
                             'target\tffffffff81000000\n')
            self.assertIn('native_symbol_unavailable duplicate', result.stderr)

    def test_manifest_filenames_and_cohort_survive_repin(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pin = root / 'pin'
            pin.mkdir()
            cohort = pin / 'executed.tsv'
            cohort.write_text('function\nfirst\n')
            # The mutable publication location may already describe a repin.
            (root / 'executed.tsv').write_text('function\nother-pin\n')
            native_functions = pin / 'native-btf-functions.txt'
            native_functions.write_text('first\n')
            manifest = root / 'canonical.json'
            inputs = {'functions': cohort.name, 'image': str(pin / 'image.bzImage'),
                      'ir': str(pin / 'linked-ir.bc'), 'vmlinux': str(pin / 'vmlinux'),
                      'native_addresses': str(pin / 'native-addresses.tsv'),
                      'system_map': str(pin / 'System.map'),
                      'koperation_ids': str(pin / 'koperation-ids.tsv'),
                      'feature_bits': str(pin / 'feature-bits.tsv'),
                      'libbpf_static': str(pin / 'libbpf-current.a')}
            manifest.write_text(json.dumps(inputs))
            build = root / 'build'
            build.mkdir()
            args = argparse.Namespace(canonical_manifest=manifest, canonical=None,
                                      cohort=None, native_btf_functions=None,
                                      p_table=root / 'compiler-rules.tsv')
            config = canonical_inputs(args, build)
            cohort.write_text('function\nsecond\n')
            native_functions.write_text('second\n')
            self.assertEqual(config['kop_ids'], inputs['koperation_ids'])
            self.assertEqual(config['libbpf_static'], inputs['libbpf_static'])
            self.assertEqual(Path(config['cohort']).read_text(), 'function\nfirst\n')
            self.assertEqual(Path(config['native_btf_functions']).read_text(), 'first\n')
            self.assertEqual(config['p_table'], str(root / 'compiler-rules.tsv'))

            # A published pin may retain the compiler table under its own name.
            # The default runner must consume that input, without an override
            # pointing into a previous canonical image directory.
            inputs['compiler_rule_table'] = str(pin / 'retained-rules.tsv')
            manifest.write_text(json.dumps(inputs))
            args.p_table = None
            config = canonical_inputs(args, build)
            self.assertEqual(config['p_table'], inputs['compiler_rule_table'])


if __name__ == '__main__':
    unittest.main()
