import copy
from pathlib import Path
import tempfile
import unittest

from scope_audit import proof_join, witnesses


def row(index, name, admitted=False, rc=-13, checks=()):
    return dict(id=index, function=name, compiled=True, admitted=admitted,
                verification='admitted' if admitted else 'not_checked', rc=rc,
                subprogram_verdicts=list(checks))


def safe(name):
    return dict(function=name, verdict='admitted')


class ScopeAuditTests(unittest.TestCase):
    def test_zero_root_return_is_no_body_proof(self):
        before = {1: row(1, 'f', rc=0)}
        self.assertEqual(proof_join(before, copy.deepcopy(before)), [])

    def test_admission_requires_named_success(self):
        before = {1: row(1, 'f')}
        after = {1: row(1, 'f', admitted=True, rc=0)}
        with self.assertRaisesRegex(ValueError, 'union'):
            proof_join(before, after)

    def test_helper_and_other_load_proof_are_included(self):
        before = {1: row(1, 'f'), 2: row(2, 'helper')}
        after = {1: row(1, 'f', checks=[safe('helper')]),
                 2: row(2, 'helper', admitted=True)}
        changes = proof_join(before, after)
        self.assertEqual([(r['function'], r['admitted']) for r in changes], [('helper', True)])

    def test_changed_inventory_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'inventory'):
            proof_join({1: row(1, 'f')}, {1: row(1, 'another')})

    def test_collected_proof_keeps_actual_root_outcome(self):
        before = {1: row(1, 'f'), 2: row(2, 'g')}
        after = {1: row(1, 'f', admitted=True),
                 2: row(2, 'g', checks=[safe('f')])}
        after[1]['own_body_evidence'] = dict(load_id=2, verdict='admitted')
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory/'load-objects').mkdir()
            for index in after:
                (directory/'load-objects'/f'{index}.o.gz').touch()
            records = witnesses(after, proof_join(before, after), directory)
        self.assertEqual([r['id'] for r in records], [1, 2])
        self.assertEqual(records[0]['own_body_verdict'], 'not_checked')
        self.assertEqual(records[0]['rc'], -13)


if __name__ == '__main__':
    unittest.main()
