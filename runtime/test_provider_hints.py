#!/usr/bin/env python3
"""Host diagnostics: stale name hints cannot transfer old code or admissions."""
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run_provider_bound_round as driver

ROOT = Path(__file__).resolve().parents[1]


class ProviderHintsTest(unittest.TestCase):
    def test_cross_pin_hints_use_current_source_body(self):
        splitter = Path(os.environ.get('CUT_SPLITTER',
                         ROOT / '.build/r-636e-route/compiler/cut-splitter'))
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source = work / 'current.bc'
            fixture = ROOT / 'tests/component-provider-hints'
            subprocess.run(['clang', '-O0', '-g', '-emit-llvm', '-c',
                            fixture / 'current.c', '-o', source], check=True)
            addresses, functions = work / 'addresses.tsv', work / 'functions.txt'
            addresses.write_text('hinted\t0000000000100000\nconsumer\t0000000000200000\n')
            functions.write_text('hinted\nconsumer\n')
            coverage = work / 'old-stock.tsv'
            coverage.write_text('function\taccepted\nhinted\t1\nabsent_old_name\t1\n')
            output = work / 'cut'
            subprocess.run([splitter, '--input', source, '--out', output,
                            '--start', '1', '--count', '1', '--cut-native-callees',
                            '--native-addresses', addresses, '--native-btf-functions', functions,
                            '--provider-coverage', coverage], check=True, capture_output=True)
            with (output / 'functions.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            row = next(row for row in rows if row['function'] == 'consumer')
            self.assertEqual(row['native_imports'], '0')
            self.assertEqual(row['compiled_exports'], '1')
            binary = work / 'diagnostic'
            subprocess.run(['clang', row['unit'], fixture / 'driver.c', '-o', binary], check=True)
            subprocess.run([binary], check=True)

    def test_prior_verdicts_do_not_become_current_admissions(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            out = work / 'out'
            image = work / 'current/arch/x86/boot/bzImage'
            image.parent.mkdir(parents=True)
            image.write_bytes(b'current image')
            cohort = work / 'cohort.tsv'
            cohort.write_text('function\nfirst\nsecond\n')
            coverage = work / 'old-stock.tsv'
            coverage.write_text('function\taccepted\nfirst\t1\nsecond\t1\n')
            config = work / 'config.json'
            config.write_text(json.dumps(dict(input='current.bc', btf='current BTF',
                cohort=str(cohort), load_command=['loader', '--image', str(image), '--work', 'old'])))
            old_config = work / 'old-config.json'
            old_config.write_text(json.dumps(dict(input='old.bc', btf='old BTF')))
            old_hash = work / 'old.sha256'
            old_hash.write_text('old image hash')

            def completed_round(command, log):
                self.assertEqual(Path(command[0]).name, 'run_native_round.py')
                self.assertEqual(Path(driver.option(command, '--native-build')), work / 'current')
                self.assertEqual(Path(driver.option(command, '--provider-coverage')), coverage)
                (out / 'composed').mkdir()
                (out / 'load-summary.json').write_text('{"built": 2, "accepted": 1}')
                (out / 'composed/load-summary.json').write_text(json.dumps(dict(
                    running=0, compiled_calls=0, fallbacks=0, native_control_equal=True)))

            argv = ['provider-round', '--config', str(config), '--coverage-stock', str(coverage),
                    '--coverage-config', str(old_config), '--coverage-image-sha256', str(old_hash),
                    '--native-build', str(work / 'current'),
                    '--work', str(work / 'round'), '--out', str(out)]
            with patch('sys.argv', argv), patch.object(driver, 'run', side_effect=completed_round):
                driver.main()
            summary = json.loads((out / 'provider-round.json').read_text())
            self.assertFalse(summary['paired_baseline'])
            self.assertIsNone(summary['baseline_admitted'])
            self.assertEqual(summary['seed_admitted_names'], 2)
            self.assertEqual(summary['admitted'], 1)
            self.assertEqual(summary['running'], 0)


if __name__ == '__main__':
    unittest.main()
