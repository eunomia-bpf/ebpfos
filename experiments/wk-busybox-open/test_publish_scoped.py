"""Saved-diagnostic and publication-order controls for scoped results."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('scoped_publisher',
    Path(__file__).with_name('publish_scoped.py'))
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class DiagnosticRefreshTests(unittest.TestCase):
    def test_metadata_only_dependencies_remain_unchecked_without_compilation(self):
        metadata = dict(function='beyond_failed_body', compiled=False, admitted=False,
                        closure_complete=False, compilation_attempted=False,
                        own_body_verdict='not_checked')
        measured = dict(function='measured', compiled=True, admitted=False, closure_complete=False)
        with patch.object(publisher, 'refresh_failure_diagnostics') as refresh:
            publisher.refresh_verifier_causes(Path('/saved'), [metadata, measured])
        refresh.assert_called_once_with(Path('/saved'), [measured])
        self.assertEqual(metadata['own_body_verdict'], 'not_checked')

    def test_parser_refresh_cannot_silently_change_measured_admission(self):
        row = dict(function='measured', compiled=True, admitted=True, closure_complete=True)
        def drift(raw, rows):
            rows[0]['admitted'] = False
        with patch.object(publisher, 'refresh_failure_diagnostics', side_effect=drift):
            with self.assertRaisesRegex(ValueError, 'changed measured admission'):
                publisher.refresh_verifier_causes(Path('/saved'), [row])


class CohortComparisonTests(unittest.TestCase):
    def test_equal_net_keeps_both_named_admission_and_closure_movements(self):
        previous = [dict(function='gain', compiled=False, admitted=False, closure_complete=False),
                    dict(function='loss', compiled=True, admitted=True, closure_complete=True)]
        current = [dict(function='gain', compiled=True, admitted=True, closure_complete=True),
                   dict(function='loss', compiled=True, admitted=False, closure_complete=False)]
        details = [dict(function='gain', cause='', owner='', closure_obligation=''),
                   dict(function='loss', cause='pointer_provenance: scalar', owner='V', closure_obligation='')]
        counts, changes = publisher.cohort_comparison(previous, current, details)
        self.assertEqual(counts[0], dict(gradient='compiled', previous=1, current=2, gained=1, lost=0, net=1))
        for row in counts[1:]:
            self.assertEqual((row['gained'], row['lost'], row['net']), (1, 1, 0))
        self.assertEqual({(r['function'], r['change']) for r in changes
                          if r['gradient'] == 'closure_complete'}, {('gain', 'gained'), ('loss', 'lost')})
        self.assertTrue(all(r['owner'] == 'V' for r in changes if r['function'] == 'loss'))

    def test_equal_counts_with_different_roots_are_not_a_cohort_delta(self):
        before = [dict(function='old')]
        with self.assertRaisesRegex(ValueError, 'same named roots'):
            publisher.cohort_comparison(before, [dict(function='new')], [])
        with self.assertRaisesRegex(ValueError, 'same named roots'):
            publisher.cohort_comparison(before + before, before, [])


class UncompiledBlockerTests(unittest.TestCase):
    def test_rank_body_failures_without_confusing_unchecked_bodies_or_source_edges(self):
        blockers = [dict(callee='exchange', functions=5, state='indirect source edge'),
                    dict(callee='beyond_failure', functions=9, state='not compiled'),
                    dict(callee='unchecked', functions=380, state='not_checked'),
                    dict(callee='native', functions=20, state='not compiled'),
                    dict(callee='unavailable', functions=188, state='unavailable body or binding')]
        rows = dict(exchange=dict(compiled=False,
                    compiler_cause='assembly: pointer exchange requires source alignment and typed pointer storage'),
                    beyond_failure=dict(compiled=False, dependency_status='dependency not compiled'),
                    unchecked=dict(compiled=True, admitted=False, own_body_verdict='not_checked'),
                    native=dict(compiled=False, native_entry=True))
        ranked = publisher.uncompiled_blockers(blockers, rows)
        self.assertEqual([row['callee'] for row in ranked], ['beyond_failure', 'exchange'])
        self.assertEqual(ranked[0]['cause'], 'dependency not compiled')
        self.assertEqual(ranked[0]['owner'], 'P/U/V/SC (callees)')
        self.assertEqual(ranked[1]['owner'], 'V')
        self.assertEqual(ranked[1]['source_edge_state'], 'indirect source edge')
        self.assertIn('pointer exchange', ranked[1]['cause'])


class RetirementTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.raw = self.base / 'raw'
        self.build = self.base / 'build'
        self.raw.mkdir()
        self.build.mkdir()
        for name in ('result.json.gz', 'audit.json.gz', 'per-function.jsonl.gz',
                     'compiler-log.gz'):
            (self.raw / name).write_bytes(b'retained evidence')
        self.generated = [self.raw / name for name in ('units', 'objects', 'load-objects')]
        self.generated += [self.build / name for name in
                           ('source-units', 'loads', 'native-subsets', 'prepared')]
        for path in self.generated:
            path.mkdir()
            (path / 'generated').write_bytes(b'generated intermediate')
        for name in ('assembly.bc', 'bindings.bc', 'native.bc'):
            path = self.build / name
            path.write_bytes(b'derived image bitcode')
            self.generated.append(path)
        (self.build / 'units').write_bytes(b'compiler executable')
        self.evidence = {'analysis.md': 'exact-analysis', 'counts.csv': 'exact-extract'}

    def test_queued_or_mismatching_publication_preserves_all_intermediates(self):
        with patch.object(publisher, 'published', return_value=False) as readback:
            self.assertFalse(publisher.retire_intermediates(self.raw, self.evidence, self.build))
        readback.assert_called_once_with(publisher.ROOT, self.evidence)
        self.assertTrue(all(path.exists() for path in self.generated))
        self.assertFalse((self.raw / 'intermediate-retirement.json.gz').exists())

    def test_wait_retains_units_until_exact_evidence_then_preserves_raw_and_tools(self):
        def check_before_wait(seconds):
            self.assertEqual(seconds, 30)
            self.assertTrue(all(path.exists() for path in self.generated))
        with patch.object(publisher, 'published', side_effect=[False, True]), \
             patch.object(publisher.time, 'sleep', side_effect=check_before_wait):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence, self.build, wait=True))
        self.assertTrue(all(not path.exists() for path in self.generated))
        self.assertEqual((self.build / 'units').read_bytes(), b'compiler executable')
        self.assertEqual((self.raw / 'compiler-log.gz').read_bytes(), b'retained evidence')
        receipt = publisher.read(self.raw / 'intermediate-retirement.json.gz')
        self.assertEqual(receipt['pushed_evidence'], self.evidence)
        self.assertEqual(receipt['compiler_calls'], 0)
        self.assertEqual(receipt['kvm_calls'], 0)
        self.assertEqual(len(receipt['removed']), len(self.generated))

    def test_shared_cache_backing_is_not_deleted(self):
        cache = self.base / 'shared-cache'
        cache.mkdir()
        (cache / 'blob.gz').write_bytes(b'shared cache')
        link = self.raw / 'units'
        publisher.shutil.rmtree(link)
        link.symlink_to(cache, target_is_directory=True)
        with patch.object(publisher, 'published', return_value=True):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence))
        self.assertEqual((cache / 'blob.gz').read_bytes(), b'shared cache')
        self.assertFalse(link.is_symlink())
        self.assertTrue((self.build / 'source-units').exists())

    def test_unjoined_result_never_retires_units(self):
        (self.raw / 'audit.json.gz').unlink()
        with patch.object(publisher, 'published', return_value=True) as readback:
            self.assertFalse(publisher.retire_intermediates(self.raw, self.evidence, self.build))
        readback.assert_not_called()
        self.assertTrue(all(path.exists() for path in self.generated))


if __name__ == '__main__':
    unittest.main()
