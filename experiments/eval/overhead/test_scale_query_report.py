#!/usr/bin/env python3
"""Read the real query pilot and catch a missing fixture's warmup calls."""
import csv
import gzip
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = ROOT/'results/u-overhead-queries-20261019/fixed-pilot'


class QueryReadback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='query-readback-', dir=ROOT/'.build/u-overhead-queries-20261019')
        self.directory = Path(self.tmp.name)
        self.raw = self.directory/'raw'
        self.raw.mkdir()
        for name in ['inputs.zip', 'method.json.gz']:
            (self.raw/name).symlink_to((RAW/name).resolve())
        for source in RAW.glob('repeat-*/*/*.gz'):
            target = self.raw/source.relative_to(RAW)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source.resolve())

    def tearDown(self):
        self.tmp.cleanup()

    def report(self):
        return subprocess.run([sys.executable, HERE/'scale_report.py', '--raw', self.raw,
                               '--scope', HERE/'scale-current-scope.csv',
                               '--out', self.directory/'report'], capture_output=True, text=True)

    def test_actual_query_pilot(self):
        result = self.report()
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        rows = list(csv.DictReader((self.directory/'report/scale-syscall-costs.csv').read_text().splitlines()))
        self.assertEqual(len({r['function'] for r in rows}), 5)
        self.assertEqual(len({(r['function'], r['fixture']) for r in rows}), 7)

    def test_each_fixture_requires_its_own_warmups(self):
        path = self.raw/'repeat-00/compiled-observed/sample-counts.csv.gz'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        row = next(r for r in rows if r['job']=='taskcalls' and r['function']=='__x64_sys_getresuid' and int(r['entries']))
        # Leave the retained samples intact and omit just the second fixture's
        # 64 warmups from the counters. The old function-only sum accepted it.
        for field in ['entries', 'exits', 'selected', 'completed', 'omitted']:
            row[field] = str(int(row[field])-64)
        text = io.StringIO()
        writer = csv.DictWriter(text, rows[0]); writer.writeheader(); writer.writerows(rows)
        path.unlink(); path.write_bytes(gzip.compress(text.getvalue().encode()))
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('compiled entry observations do not cover requested calls', result.stderr)


if __name__ == '__main__':
    unittest.main()
