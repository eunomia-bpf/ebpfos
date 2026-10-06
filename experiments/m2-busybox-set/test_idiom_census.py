#!/usr/bin/env python3
"""Check coverage accounting and the boundary of verifier-log comparisons."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('idiom_census', Path(__file__).with_name('idiom-census.py'))
census = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census)


def root(name, ids, stage='load'):
    return {'function': name, 'idioms': ids,
            'outcome': {'first_failure_stage': stage},
            'crosscheck': {'status': 'agreement'}}


class Coverage(unittest.TestCase):
    def test_whole_sets_no_double_count_and_no_build_failures(self):
        records = [root('pair1', ['lock', 'write']), root('pair2', ['lock', 'write']),
                   root('ref', ['reference']), root('combined', ['lock', 'write', 'reference']),
                   root('build_failure', ['lock', 'write'], 'entry'),
                   root('unmeasured', ['reference'], None), root('no_evidence', [])]
        steps = census.greedy(records)
        handled, covered = set(), set()
        self.assertEqual(sum(step['more_functions'] for step in steps), 4)
        for step in steps:
            handled.update(step['added'])
            for name in step['functions']:
                record = next(r for r in records if r['function'] == name)
                self.assertTrue(set(record['idioms']) <= handled)
                self.assertNotIn(name, covered)
            covered.update(step['functions'])
            self.assertEqual(step['covered'], len(covered))
        self.assertEqual(covered, {'pair1', 'pair2', 'ref', 'combined'})

    def test_bundle_can_advance_when_no_single_idiom_covers_a_root(self):
        steps = census.greedy([root('pair', ['lock', 'write'])])
        self.assertEqual(steps[0]['added'], ['lock', 'write'])
        self.assertEqual(steps[0]['more_functions'], 1)

    def test_pilot_coverage_does_not_handle_whole_family(self):
        records = [root('pilot', ['list']), root('different_list', ['list']),
                   root('partly_proven', ['list', 'write'])]
        designs = {'designs': [{'functions': ['pilot', 'partly_proven'], 'idioms': ['list']}]}
        covered, _, complete, prior_loads = census.design_coverage(records, designs)
        self.assertEqual(complete, ['pilot'])
        self.assertEqual(prior_loads, ['pilot'])
        steps = census.greedy(records, covered)
        self.assertEqual(sum(step['more_functions'] for step in steps), 2)
        self.assertEqual(steps[-1]['covered'], 3)
        self.assertNotIn('pilot', {name for step in steps for name in step['functions']})

    def test_permission_requires_exact_native_callee(self):
        outcome = {'first_failure_stage': 'load', 'first_failure': 'native_kfunc_permission',
                   'detail': 'calling kernel function mutex_lock is not allowed'}
        record = {'idioms': ['lock_acquire'], 'native_calls': []}
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'disagreement')
        record['native_calls'] = [{'callee': 'mutex_lock', 'effects': ['lock_acquire']}]
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'agreement')

    def test_scalar_rejection_does_not_establish_a_unique_idiom(self):
        outcome = {'first_failure_stage': 'load', 'first_failure': 'scalar_dereference',
                   'detail': 'R0 invalid mem access scalar'}
        record = {'idioms': ['allocation', 'list_or_tree'], 'native_calls': []}
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'unclassified')


if __name__ == '__main__':
    unittest.main()
