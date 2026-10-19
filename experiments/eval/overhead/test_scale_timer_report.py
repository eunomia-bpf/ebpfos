#!/usr/bin/env python3
"""Reject mismatched timer inputs and false wakeup claims in real KVM receipts."""
from pathlib import Path
import tempfile
import unittest
from test_scale_report import HERE, ROOT, ScaleReadback

RAW = ROOT/'results/u-overhead-timers-20261019/pilot'


class TimerReadback(unittest.TestCase):
    replace = ScaleReadback.replace
    alter = ScaleReadback.alter
    report = ScaleReadback.report
    tearDown = ScaleReadback.tearDown

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='timer-readback-', dir=ROOT/'.build/u-overhead-timers-20261019')
        self.directory = Path(self.tmp.name)
        self.raw = self.directory/'raw'
        self.raw.mkdir()
        for name in ['inputs.zip','method.json.gz']:
            (self.raw/name).symlink_to((RAW/name).resolve())
        for source in RAW.glob('repeat-*/*/*.gz'):
            target = self.raw/source.relative_to(RAW)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.symlink_to(source.resolve())

    def test_actual_timer_pilot(self):
        self.report()

    def test_changed_deadline(self):
        self.alter('compiled-plain','timer-requests.csv',lambda r:r[0].update(deadline_ns=str(int(r[0]['deadline_ns'])-1)))
        self.report(False)

    def test_missing_request(self):
        self.alter('compiled-plain','timer-requests.csv',lambda r:r.pop())
        self.report(False)

    def test_early_wake(self):
        self.alter('compiled-plain','timer-requests.csv',lambda r:r[0].update(wake_ns=str(int(r[0]['deadline_ns'])-1)))
        self.report(False)


if __name__ == '__main__':
    unittest.main()
