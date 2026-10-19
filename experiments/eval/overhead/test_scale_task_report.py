#!/usr/bin/env python3
"""Readback controls reuse actual KVM pilot output; no guests are launched."""
import csv
from pathlib import Path
import tempfile
import unittest
from test_scale_report import HERE, ROOT, ScaleReadback

RAW = ROOT/'results/u-overhead-task-20261019/pilot-fixed-v2'


class TaskReadback(unittest.TestCase):
    replace = ScaleReadback.replace
    alter = ScaleReadback.alter
    report = ScaleReadback.report
    tearDown = ScaleReadback.tearDown

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='task-readback-',dir=ROOT/'.build/u-overhead-task-20261019')
        self.directory = Path(self.tmp.name)
        self.raw = self.directory/'raw'
        self.raw.mkdir()
        for name in ['inputs.zip','method.json.gz']:
            (self.raw/name).symlink_to((RAW/name).resolve())
        for source in RAW.glob('repeat-*/*/*.gz'):
            target = self.raw/source.relative_to(RAW)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.symlink_to(source.resolve())

    def test_actual_task_pilot(self):
        out = self.report()
        costs = list(csv.DictReader((out/'scale-syscall-costs.csv').read_text().splitlines()))
        self.assertEqual(len({r['function'] for r in costs}),21)
        self.assertNotIn('__x64_sys_settimeofday',{r['function'] for r in costs})
        windows = list(csv.DictReader((out/'scale-syscall-windows-00.csv').read_text().splitlines()))
        self.assertEqual(sum(r['eligible']=='0' for r in windows),32)

    def test_task_restore_must_restore_native(self):
        self.alter('compiled-plain','task-selection.csv',lambda r:r[-1].update(descriptor='9'))
        self.report(False)

    def test_changed_actual_syscall_argument(self):
        self.alter('compiled-plain','syscall-windows.csv',lambda r:r[0].update(arg0='999'))
        self.report(False)

    def test_missing_syscall_window(self):
        self.alter('compiled-plain','syscall-windows.csv',lambda r:r.pop())
        self.report(False)

    def test_compiled_requests_require_real_entry_counts(self):
        self.alter('compiled-observed','sample-counts.csv',lambda rows:[r.update(entries='0') for r in rows if r['job']=='taskcalls'])
        self.report(False)


if __name__ == '__main__': unittest.main()
