import gzip
import json
from pathlib import Path
import tempfile
import unittest

from scope_interval import before_state, load_baseline, load_completed_baseline


class IntervalTests(unittest.TestCase):
    def test_completed_preparation_failure_is_not_a_body_rejection(self):
        actual = before_state(1, {1: dict(compiled=True)}, {}, {}, {},
            {1: dict(compiled=True, admitted=False, verification='link_failure',
                     verifier_message='nonnull ABI cannot establish an object')})
        self.assertTrue(actual['own_known'])
        self.assertTrue(actual['load_known'])
        self.assertFalse(actual['own'])
        self.assertFalse(actual['complete'])
        self.assertIsNone(actual['rc'])
        self.assertEqual(actual['state'], 'completed_link_failure')

    def test_completed_census_uses_independent_body_proof_and_actual_load(self):
        actual = before_state(1, {1: dict(compiled=True)},
            {1: dict(rc=-13, own_body_verdict='not_checked')}, {}, {},
            {1: dict(compiled=True, admitted=True, rc=-13,
                     own_body_evidence=dict(load_id=2),
                     load_verifier_message='entry refused')})
        self.assertTrue(actual['own'])
        self.assertFalse(actual['complete'])
        self.assertEqual(actual['rc'], -13)
        self.assertEqual(actual['state'], 'loaded_with_other_body_proof')

    def test_completed_census_requires_finished_matching_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)
            def packed(name, value):
                (source/name).write_bytes(gzip.compress(json.dumps(value).encode()))
            packed('summary.json.gz', dict(measured=1, denominator=2))
            with self.assertRaisesRegex(ValueError, 'finished census'):
                load_completed_baseline(source, {})
            packed('summary.json.gz', dict(measured=1, denominator=1))
            row = dict(id=1, function='original', compiled=True, admitted=False)
            (source/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            (source/'auxiliary-functions.jsonl.gz').write_bytes(gzip.compress(b''))
            self.assertEqual(load_completed_baseline(source, {1: row})[1]['function'], 'original')
            with self.assertRaisesRegex(ValueError, 'compiled inventory'):
                load_completed_baseline(source, {1: dict(row, function='another')})

    def test_rejected_root_is_separate_from_other_load_success(self):
        compiled = {1: dict(compiled=True)}
        loaded = {1: dict(rc=-13, own_body_verdict='rejected')}
        proofs = {1: dict(own_body_verdict='admitted')}
        actual = before_state(1, compiled, loaded, {}, proofs)
        self.assertTrue(actual['own_known'])
        self.assertTrue(actual['load_known'])
        self.assertFalse(actual['own'])
        self.assertFalse(actual['complete'])
        self.assertEqual(actual['rc'], -13)

    def test_other_load_success_is_no_complete_load_outcome(self):
        actual = before_state(1, {1: dict(compiled=True)}, {}, {},
                              {1: dict(own_body_verdict='admitted')})
        self.assertTrue(actual['own'])
        self.assertFalse(actual['load_known'])
        self.assertIsNone(actual['complete'])

    def test_preparation_refusal_is_known_without_verifier_rejection(self):
        actual = before_state(1, {1: dict(compiled=True)}, {},
                              {1: dict(callees=['callback_provider'])}, {1: {}})
        self.assertTrue(actual['own_known'])
        self.assertTrue(actual['load_known'])
        self.assertFalse(actual['own'])
        self.assertIsNone(actual['rc'])
        self.assertEqual(actual['state'], 'dependency_not_compiled')

    def test_uncompiled_and_missing_are_different(self):
        actual = before_state(1, {1: dict(compiled=False)}, {}, {}, {1: {}})
        pending = before_state(1, {1: dict(compiled=True)}, {}, {}, {1: {}})
        self.assertTrue(actual['own_known'])
        self.assertFalse(pending['own_known'])
        self.assertIsNone(pending['own'])

    def test_body_success_in_failed_load_is_retained(self):
        actual = before_state(1, {1: dict(compiled=True)},
            {1: dict(rc=-22, own_body_verdict='admitted')}, {}, {})
        self.assertTrue(actual['own'])
        self.assertFalse(actual['complete'])

    def test_duplicate_transport_metadata_and_conflicting_verdict(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp)/str(n) for n in range(2)]
            row = dict(id=1, function='example', rc=0, own_body_verdict='admitted', admitted=True)
            for path, cached in zip(paths, [False, True]):
                path.write_bytes(gzip.compress((json.dumps(dict(row, verdict_cached=cached))+'\n').encode()))
            actual, duplicates = load_baseline(paths)
            self.assertEqual(duplicates, 1)
            self.assertEqual(list(actual), [1])
            paths[1].write_bytes(gzip.compress((json.dumps(dict(row, rc=-13))+'\n').encode()))
            with self.assertRaisesRegex(ValueError, 'different baseline outcomes'):
                load_baseline(paths)


if __name__ == '__main__':
    unittest.main()
