#!/usr/bin/env python3
"""Counterexamples against the real four-boot pilot's timing readback."""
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
RAW = ROOT/'results/u-overhead-scale-20261019/pilot-v2'


class ScaleReadback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='scale-readback-', dir=ROOT/'.build/u-overhead-scale-20261019')
        self.directory = Path(self.tmp.name)
        self.raw = self.directory/'raw'
        self.raw.mkdir()
        (self.raw/'inputs.zip').symlink_to((RAW/'inputs.zip').resolve())
        (self.raw/'method.json.gz').symlink_to((RAW/'method.json.gz').resolve())
        for source in RAW.glob('repeat-*/*/*.gz'):
            target = self.raw/source.relative_to(RAW)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source.resolve())

    def tearDown(self):
        self.tmp.cleanup()

    def replace(self, relative, value):
        path = self.raw/relative
        path.unlink()
        path.write_bytes(gzip.compress(value))

    def alter(self, arm, name, callback):
        relative = f'repeat-00/{arm}/{name}.gz'
        text = gzip.decompress((self.raw/relative).read_bytes()).decode()
        reader = csv.DictReader(io.StringIO(text)); fields = reader.fieldnames; rows = list(reader)
        callback(rows)
        out = io.StringIO(); writer = csv.DictWriter(out, fields); writer.writeheader(); writer.writerows(rows)
        self.replace(relative, out.getvalue().encode())

    def report(self, succeeds=True):
        result = subprocess.run([sys.executable, HERE/'scale_report.py', '--raw', self.raw,
                                 '--out', self.directory/'report'], capture_output=True)
        self.assertEqual(result.returncode == 0, succeeds, (result.stdout+result.stderr).decode())
        return self.directory/'report'

    def test_real_pilot(self):
        out = self.report()
        summary = next(csv.DictReader((out/'scale-summary.csv').read_text().splitlines()))
        self.assertEqual((summary['KVM_guests'], summary['retained_call_samples'], summary['input_matched_functions']), ('4','667','3'))

    def test_changed_clock(self):
        self.replace('repeat-00/native-plain/clock-after.gz', b'jiffies\n')
        self.report(False)

    def test_missing_sample(self):
        self.alter('compiled-observed', 'call-samples.csv', lambda r: r.pop())
        self.report(False)

    def test_bad_restore(self):
        self.alter('compiled-plain', 'entry-bytes.csv', lambda r: r[-1].update(matched='0'))
        self.report(False)

    def test_changed_checked_output(self):
        self.replace('repeat-00/compiled-plain/job-1.log.gz', b'incorrect file contents\n')
        self.report(False)

    def test_failed_job(self):
        self.alter('compiled-plain', 'workload.csv', lambda r: r[0].update(rc='1'))
        self.report(False)

    def test_changed_type_width(self):
        self.alter('compiled-observed', 'input-classes.csv', lambda r: r[0].update(arg0_mask='255'))
        self.report(False)

    def test_child_time_cannot_exceed_parent(self):
        relative = 'repeat-00/compiled-observed/call-samples.csv.gz'
        reader = csv.DictReader(io.StringIO(gzip.decompress((self.raw/relative).read_bytes()).decode()))
        fields = reader.fieldnames + ['child_calls','child_ns']; values = list(reader)
        for r in values: r.update(child_calls='0', child_ns='0')
        values[0].update(child_calls='1', child_ns=str(int(values[0]['ns'])+1))
        out = io.StringIO(); writer = csv.DictWriter(out, fields); writer.writeheader(); writer.writerows(values)
        self.replace(relative, out.getvalue().encode())
        self.report(False)

    def test_zero_samples_never_means_zero_cost(self):
        self.alter('compiled-observed', 'call-samples.csv', lambda r: r.clear())
        self.alter('compiled-observed', 'sample-counts.csv', lambda r: [x.update(retained='0') for x in r])
        out = self.report()
        summary = next(csv.DictReader((out/'scale-summary.csv').read_text().splitlines()))
        self.assertEqual(summary['input_matched_functions'], '0')
        self.assertTrue(all(r['ratio'] == '' for r in csv.DictReader((out/'scale-functions.csv').read_text().splitlines())))


if __name__ == '__main__':
    unittest.main()
