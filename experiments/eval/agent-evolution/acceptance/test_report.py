#!/usr/bin/env python3
"""Host controls for observed cost/scope mistakes; no guest execution."""
import copy
import tempfile
import unittest
from pathlib import Path

import report


class AcceptanceReadback(unittest.TestCase):
    def run_reader(self, mutation=None):
        def load(study, table):
            rows = copy.deepcopy(report.read(study, table))
            if mutation:
                mutation(study, table, rows)
            return rows
        with tempfile.TemporaryDirectory(prefix='wk-acceptance-') as path:
            return report.reconcile(Path(path), load)

    def test_retains_losses_and_distinct_measurement_scopes(self):
        actual = self.run_reader()
        self.assertEqual(actual, dict(new_kvm_calls=0, studies=4,
                                     episode_comparisons=24, call_contrasts=144,
                                     switching_cells=4, kept_nonpositive_episodes=1))

    def test_missing_profile_charge_refuses(self):
        def change(study, table, rows):
            if study == 'task-agent-preflight' and table == 'cost-components':
                rows[0]['charged_ns'] = '0'
        with self.assertRaisesRegex(AssertionError, 'missing/double charge'):
            self.run_reader(change)

    def test_changed_useful_job_refuses(self):
        def change(study, table, rows):
            if study == 'task-agent-cold-horizon' and table == 'native-work-matches':
                rows[0]['units'] = str(int(rows[0]['units']) - 1)
        with self.assertRaisesRegex(AssertionError, 'different useful work'):
            self.run_reader(change)

    def test_native_sham_cannot_become_compiled_call(self):
        def change(study, table, rows):
            if study == 'task-component-cost' and table == 'pooled':
                row = next(r for r in rows if r['arm'].startswith('sham-') and r['label_version'] == '0')
                row['actual_version'] = '0'
        with self.assertRaisesRegex(AssertionError, 'native sham mislabeled'):
            self.run_reader(change)

    def test_completion_cannot_become_complete_pair(self):
        def change(study, table, rows):
            if study == 'task-switch-matrix' and table == 'arm-summary':
                rows[0]['windows_with_complete_pairs'] = rows[0]['windows_with_completions']
        with self.assertRaises(AssertionError):
            self.run_reader(change)

    def test_abstention_cannot_receive_admission_credit(self):
        def change(study, table, rows):
            if study == 'task-agent-preflight' and table == 'arm-counts':
                row = next(r for r in rows if not report.yes(r['proposed']))
                row['loaded_graphs'] = row['released_graphs'] = '12'
        with self.assertRaises(AssertionError):
            self.run_reader(change)

    def test_changed_clock_cannot_enter_matched_timing(self):
        def change(study, table, rows):
            if study == 'task-agent-preflight' and table == 'attempts':
                rows[0]['actual_before'] = 'tsc-early'
        with self.assertRaisesRegex(AssertionError, 'clock changed'):
            self.run_reader(change)


if __name__ == '__main__':
    unittest.main()
