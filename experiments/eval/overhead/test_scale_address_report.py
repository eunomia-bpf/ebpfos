#!/usr/bin/env python3
"""Readback of the actual typed-task/no-fault observer pilot; no guests."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_scale_report import HERE, ROOT, ScaleReadback

RAW = ROOT/'results/u-overhead-witnesses-20261019/address-typed-pilot'


class AddressReadback(unittest.TestCase):
    replace = ScaleReadback.replace
    alter = ScaleReadback.alter
    tearDown = ScaleReadback.tearDown

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='address-readback-',
            dir=ROOT/'.build/u-overhead-witnesses-20261019')
        self.directory = Path(self.tmp.name)
        self.raw = self.directory/'raw'
        self.raw.mkdir()
        for name in ['inputs.zip', 'method.json.gz']:
            (self.raw/name).symlink_to((RAW/name).resolve())
        for source in RAW.glob('repeat-*/*/*.gz'):
            target = self.raw/source.relative_to(RAW)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source.resolve())

    def report(self, succeeds=True):
        out = self.directory/'report'
        result = subprocess.run([sys.executable, HERE/'scale_report.py',
            '--raw', self.raw, '--out', out, '--scope', HERE/'scale-current-scope.csv'],
            capture_output=True)
        self.assertEqual(result.returncode == 0, succeeds, (result.stdout+result.stderr).decode())
        return out

    def test_actual_address_words_and_both_predicate_results(self):
        out = self.report()
        values = list(csv.DictReader((out/'scale-matched-classes-00.csv').read_text().splitlines()))
        self.assertEqual(len(values), 2)
        self.assertEqual({r['job'] for r in values}, {'faultreads'})
        self.assertEqual({r['arg0'] == '0' for r in values}, {False, True})
        for row in values:
            self.assertEqual(row['context_switched'], '0')
            self.assertEqual(row['sampled_result_sets_equal'], '1')
            self.assertEqual(row['native_result_min'], '0' if row['arg0'] == '0' else '1')
        summary = next(csv.DictReader((out/'scale-summary.csv').read_text().splitlines()))
        self.assertEqual(summary['observer_recursion_misses'], '0')
        self.assertGreater(int(summary['retained_call_samples']), 0)

    def test_native_pointer_null_class_cannot_replace_address_word(self):
        self.alter('native-observed', 'input-classes.csv', lambda rows: rows[0].update(pointer_mask='1'))
        self.report(False)


if __name__ == '__main__':
    unittest.main()
