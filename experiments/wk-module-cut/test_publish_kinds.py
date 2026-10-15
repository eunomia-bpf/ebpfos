import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('publish_kinds',
    Path(__file__).with_name('publish_kinds.py'))
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)


class KindRefresh(unittest.TestCase):
    def write(self, output, names):
        output.mkdir()
        with (output/'functions-01.csv').open('w') as stream:
            writer = csv.writer(stream)
            writer.writerow(['module', 'function', 'compiled', 'own_body_admitted',
                             'closure_complete'])
            for name, admitted in names:
                writer.writerow(['kernel/sched', name, True, admitted, admitted])
        (output/'analysis.md').write_text('# Result\n\n'
            '[Own-body gains/losses by function kind](admission-gains-by-kind.csv): old.\n')

    def test_refresh_preserves_verdicts_and_moves_probe_gain_out_of_logic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before, after = root/'before', root/'after'
            self.write(before, [('__probestub_sched', False), ('update_curr', False)])
            self.write(after, [('__probestub_sched', True), ('update_curr', True)])
            status = root/'experiments/wk-whole-kernel/STATUS.md'
            status.parent.mkdir(parents=True)
            status.write_text('# Batch\n')
            source = (after/'functions-01.csv').read_bytes()
            with patch.object(reporter, 'ROOT', root):
                reporter.refresh(after, before)
            self.assertEqual((after/'functions-01.csv').read_bytes(), source)
            with (after/'admission-gains-by-kind.csv').open() as stream:
                rows = {r['kind']: r for r in csv.DictReader(stream)}
            self.assertEqual(rows['tracepoint/perf instrumentation']['admitted_gains'], '1')
            self.assertEqual(rows['scheduler logic and initialization']['admitted_gains'], '1')
            self.assertTrue(all(r['new_real_entry_credit'] == '0' for r in rows.values()))

    def test_incomplete_cohort_does_not_replace_published_breakdown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before, after = root/'before', root/'after'
            self.write(before, [('__probestub_sched', True), ('update_curr', True)])
            self.write(after, [('update_curr', True)])
            target = after/'admission-gains-by-kind.csv'
            target.write_text('previous complete result\n')
            with self.assertRaisesRegex(ValueError, 'cohorts differ'):
                reporter.refresh(after, before)
            self.assertEqual(target.read_text(), 'previous complete result\n')
