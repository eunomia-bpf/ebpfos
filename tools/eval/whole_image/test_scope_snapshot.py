"""Finite scope snapshots keep compiler stops, unknown loads and actual losses."""
import unittest

from scope_snapshot import admitted, before_rows, delta, extend


def row(index, name, own='not_checked', load='pending', compiled=True, **extra):
    return dict(id=index, function=name, compiled=compiled,
                own_body_verdict=own, load_verification=load, **extra)


class Snapshot(unittest.TestCase):
    def test_preparation_refusal_is_known_without_a_verifier_attempt(self):
        receipt = dict(id=7, function='f', callees=['missing'], object_sha256='saved')
        before = before_rows({}, [receipt], [])
        self.assertEqual(before['f']['own_body_verdict'], 'not_checked')
        self.assertFalse(before['f']['stock_verifier_attempted'])
        self.assertEqual(before['f']['object_sha256'], 'saved')
        self.assertEqual(before['f']['emitted_uncompiled_callees'], ['missing'])
        result = delta([row(7, 'f', 'admitted', 'verifier_failure')], before)
        self.assertEqual((result['known_compiler_stops'], result['known_preparation_stops'],
                          result['pending_before'], result['own_gain'], result['load_gain']),
                         (0, 1, 0, 1, 0))

    def test_later_load_supersedes_preparation_without_changing_its_verdict(self):
        receipt = dict(id=7, function='f', callees=['missing'])
        load = row(7, 'f', 'admitted', 'admitted')
        before = before_rows({}, [receipt], [load])
        self.assertIs(before['f'], load)
        result = delta([row(7, 'f', 'admitted', 'verifier_failure')], before)
        self.assertEqual((result['known_preparation_stops'], result['own_gain'],
                          result['load_loss']), (0, 0, 1))

    def test_compiler_stop_is_known_before_and_missing_load_is_pending(self):
        before = {'compiler_stop': row(1, 'compiler_stop', compiled=False)}
        after = [row(1, 'compiler_stop', 'admitted', 'verifier_failure'),
                 row(2, 'not_loaded', 'admitted', 'admitted')]
        result = delta(after, before)
        self.assertEqual((result['known_before'], result['known_compiler_stops'],
                          result['pending_before'], result['own_gain'], result['load_gain']),
                         (1, 1, 1, 1, 0))

    def test_zero_return_without_root_proof_cannot_become_admission(self):
        value = row(1, 'f', load='root_unproved', rc=0)
        self.assertFalse(admitted(value, 'own'))
        self.assertFalse(admitted(value, 'load'))

    def test_own_gain_and_complete_load_loss_remain_separate(self):
        result = delta([row(1, 'f', 'admitted', 'verifier_failure')],
                       {'f': row(1, 'f', 'not_checked', 'admitted')})
        self.assertEqual((result['own_gain'], result['own_loss'],
                          result['load_gain'], result['load_loss']), (1, 0, 0, 1))

    def test_completed_additions_cannot_replace_an_existing_outcome(self):
        prior = [row(1, 'f', 'admitted', 'admitted')]
        with self.assertRaises(ValueError): extend(prior, [row(1, 'f')])
        with self.assertRaises(ValueError): extend(prior, [row(1, 'other')])
        result = extend(prior, [row(2, 'helper')])
        self.assertEqual(result[0], prior[0])
        self.assertEqual(len(result), 2)


if __name__ == '__main__':
    unittest.main()
