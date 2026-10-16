"""Saved-diagnostic and publication-order controls for scoped results."""
import importlib.util
import csv
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('scoped_publisher',
    Path(__file__).with_name('publish_scoped.py'))
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class ReporterRefreshTests(unittest.TestCase):
    def test_waiting_observer_does_not_keep_obsolete_failure_owners(self):
        with patch.object(publisher, 'cause_owner', lambda cause, idioms: 'V'):
            publisher.refresh_reporter()
            self.assertEqual(publisher.cause_owner(
                'native-reconcile: LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR', []), 'WK')
            self.assertEqual(publisher.cause_owner(
                'kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage', []), 'U')
            self.assertEqual(publisher.cause_owner(
                "pointer_provenance: # invalid mem access 'scalar'", []), 'V')

    def test_compiled_extern_does_not_hide_its_uncompiled_transitive_body(self):
        rows = [dict(function='root', compiled=True, admitted=False,
                     own_body_verdict='not_checked', verification='libbpf_failure',
                     verifier_class='unresolved_symbol', verifier_message="resolve extern 'bridge'"),
                dict(function='bridge', compiled=True, admitted=False),
                dict(function='missing', compiled=False, admitted=False)]
        graph = {name: dict(callees=callees, native_callees='', indirect='0')
                 for name, callees in [('root', 'bridge'), ('bridge', 'missing'), ('missing', '')]}
        roots = [dict(rows[0])]
        publisher.refresh_root_causes(rows, graph, roots)
        self.assertEqual(roots[0]['normalized_cause'], 'dependency not compiled')
        self.assertEqual(rows[0]['blocking_dependencies'], ['missing'])
        self.assertEqual(rows[0]['own_body_verdict'], 'not_checked')
        self.assertEqual(rows[0]['verification'], 'libbpf_failure')


class SchedulerAdmissionKindsTests(unittest.TestCase):
    def test_tracepoint_stubs_and_iterators_stay_out_of_scheduler_logic(self):
        names = ['__probestub_sched_switch', '__traceiter_sched_switch',
                 '__do_trace_sched_switch', '__do_trace_pelt_cfs_tp.4967',
                 'perf_trace_sched_switch', 'trace_event_raw_event_sched_switch',
                 'trace_raw_output_sched_switch', 'update_curr']
        before = [dict(function=n, own_body_verdict='not_checked', closure_complete=False)
                  for n in names]
        after = [dict(function=n, own_body_verdict='admitted', closure_complete=True)
                 for n in names]
        result = {row['kind']: row for row in publisher.scheduler_admission_kinds(
            before, after, set(names))}
        self.assertEqual(result['tracepoint/perf instrumentation']['own_body_gains'], 7)
        self.assertEqual(result['scheduler logic and initialization']['own_body_gains'], 1)
        self.assertEqual(sum(row['own_body_gains'] for row in result.values()), len(names))
        self.assertTrue(all(row['new_real_entry_credit'] == 0 for row in result.values()))

    def test_scope_and_own_body_evidence_separate_wrappers_from_logic(self):
        names = ['__bpf_trace_sched', '__initstub__sched', 'scheduler_body',
                 'scheduler_unchecked', '__bpf_trace_other_module']
        before = [dict(function=n, own_body_verdict='not_checked', closure_complete=False) for n in names]
        after = [dict(function=n, own_body_verdict='admitted', closure_complete=False) for n in names]
        before[2]['own_body_verdict'] = 'admitted'
        after[2]['own_body_verdict'] = 'rejected'
        after[3].update(own_body_verdict='not_checked', compiled=True, admitted=True)
        after[1]['closure_complete'] = True
        result = {r['kind']: r for r in publisher.scheduler_admission_kinds(
            before, after, set(names[:-1]))}
        self.assertEqual(result['trace-forwarding wrappers']['functions'], 1)
        self.assertEqual(result['trace-forwarding wrappers']['own_body_gains'], 1)
        self.assertEqual(result['boot initstub wrappers']['closure_gains'], 1)
        logic = result['scheduler logic and initialization']
        self.assertEqual((logic['own_body_gains'], logic['own_body_losses']), (0, 1))
        self.assertTrue(all(r['new_real_entry_credit'] == 0 for r in result.values()))


class RootCompileCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.raw = self.base / 'raw'
        self.raw.mkdir()
        self.names = {'root_a', 'root_b'}
        self.roots = [dict(function='root_a', compiled=True, admitted=False),
                      dict(function='root_b', compiled=False, admitted=False,
                           compiler_cause='codegen: unsupported argument ABI')]

    def write_rows(self, rows):
        with gzip.open(self.raw / 'per-function.jsonl.gz', 'wt') as stream:
            for row in rows:
                stream.write(json.dumps(row) + '\n')

    def test_incomplete_named_cohort_cannot_publish_a_root_checkpoint(self):
        self.write_rows(self.roots[:1])
        self.assertIsNone(publisher.root_compile_rows(self.raw, self.names))
        self.assertFalse((self.raw / 'root-compile-checkpoint.json.gz').exists())

    def test_unfinished_gzip_output_is_retried_after_the_writer_finishes(self):
        self.write_rows(self.roots)
        path = self.raw / 'per-function.jsonl.gz'
        path.write_bytes(path.read_bytes()[:-8])
        self.assertIsNone(publisher.root_compile_rows(self.raw, self.names))
        self.assertFalse((self.raw / 'root-compile-checkpoint.json.gz').exists())
        self.write_rows(self.roots)
        self.assertEqual(publisher.root_compile_rows(self.raw, self.names), self.roots)

    def test_joined_roots_stay_frozen_when_the_parent_table_changes(self):
        self.write_rows(self.roots + [dict(function='real_callee', compiled=False)])
        self.assertEqual(publisher.root_compile_rows(self.raw, self.names), self.roots)
        self.write_rows([dict(function='root_a', compiled=False), dict(function='root_b', compiled=True)])
        self.assertEqual(publisher.root_compile_rows(self.raw, self.names), self.roots)
        with self.assertRaisesRegex(ValueError, 'snapshot differs'):
            publisher.root_compile_rows(self.raw, {'different_root'})

    def test_unchecked_root_flags_are_compile_feedback_not_admission_losses(self):
        self.write_rows(self.roots)
        (self.raw / 'identity.json.gz').write_bytes(gzip.compress(json.dumps(
            dict(git='compiler fixture', input=dict(image='initial phase image'))).encode()))
        previous = self.base / 'previous'
        previous.mkdir()
        (previous / 'result.json.gz').write_bytes(gzip.compress(json.dumps(dict(root_rows=[
            dict(function=name, compiled=True, admitted=True, closure_complete=True)
            for name in sorted(self.names)])).encode()))
        output = self.base / 'extract'
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'trace_names', return_value=self.names), \
             patch.object(publisher, 'enrich_compiler_failures'):
            self.assertTrue(publisher.publish_root_compile(self.raw, output, previous,
                                                          update_status=False))
        with (output / 'counts.csv').open() as stream:
            counts = {r['metric']: r['value'] for r in csv.DictReader(stream)}
        self.assertEqual(counts['compiled'], '1')
        self.assertEqual((counts['gained'], counts['lost']), ('0', '1'))
        self.assertEqual(counts['own_body_admission'], 'pending')
        self.assertEqual(counts['closure_complete'], 'pending')
        with (output / 'losses.csv').open() as stream:
            losses = list(csv.DictReader(stream))
        self.assertEqual([(r['function'], r['owner']) for r in losses], [('root_b', 'V')])
        with (output / 'root-causes.csv').open() as stream:
            causes = list(csv.DictReader(stream))
        self.assertEqual(sum(int(r['functions']) for r in causes if r['scope']=='compiler first stop'), 1)
        self.assertEqual({r['cause'] for r in causes if r['functions'] == '0'},
                         {'assembly: inline asm',
                          'codegen: unimplemented opcode'})
        dependency=next(r for r in causes if r['cause']=='dependency not compiled')
        self.assertEqual((dependency['functions'],dependency['scope']),('pending','load/closure not measured'))
        self.assertEqual([dependency[o] for o in ('SC','V','P','U','other')],['']*5)
        self.assertIn('initial phase image', (output / 'analysis.md').read_text())

    def test_active_status_receives_root_counts_and_preserves_other_measurements(self):
        self.write_rows(self.roots)
        (self.raw / 'identity.json.gz').write_bytes(gzip.compress(json.dumps(
            dict(git='compiler fixture', input=dict(image='phase image'))).encode()))
        status = self.base / 'experiments/wk-whole-kernel/STATUS.md'
        status.parent.mkdir(parents=True)
        status.write_text('# Batch\nScoped open boundary BusyBox: preceding measured result.\n'
                          'Active BusyBox `raw`: compilation/own-body/closure pending; '
                          'Serial queue: existing frozen plans.\n')
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'trace_names', return_value=self.names), \
             patch.object(publisher, 'enrich_compiler_failures'), \
             patch.object(publisher, 'refresh_status_page', side_effect=lambda text: text), \
             patch.object(publisher, 'submit') as submit:
            self.assertTrue(publisher.publish_root_compile(
                self.raw, self.base / 'extract', publish_git=True))
        text = status.read_text()
        self.assertIn('Root compilation: **1/2**', text)
        self.assertNotIn('compilation/own-body/closure pending', text)
        self.assertIn('own-body/closure pending', text)
        self.assertIn('Serial queue: existing frozen plans.', text)
        self.assertIn('Scoped open boundary BusyBox: preceding measured result.', text)
        self.assertIn('experiments/wk-whole-kernel/STATUS.md', submit.call_args.args[1])


class CurrentHeadlineTests(unittest.TestCase):
    def test_existing_observer_adopts_renderer_changed_after_import(self):
        import importlib
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'hub_board.py'
            source.write_text("def preserve(text): return text+' stale transport cap'\n")
            existing = sys.modules.pop('hub_board', None)
            try:
                with patch.object(sys, 'path', [directory] + sys.path):
                    stale = importlib.import_module('hub_board')
                    self.assertIn('stale transport cap', stale.preserve('Admission counts'))
                    source.write_text("def preserve(text): return text+' current per-CPU rebinding frontier'\n")
                    actual = publisher.refresh_status_page('Admission counts')
                    self.assertIn('current per-CPU rebinding frontier', actual)
                    self.assertNotIn('stale transport cap', actual)
            finally:
                sys.modules.pop('hub_board', None)
                if existing is not None:
                    sys.modules['hub_board'] = existing


class CompleteCauseCountsTests(unittest.TestCase):
    def test_required_categories_do_not_hide_observed_causes_or_duplicate_assembly(self):
        counts = {'dependency not compiled': 11, 'assembly: typed CPU/context storage binding required': 2,
                  'pointer_provenance: invalid memory access': 20}
        rows = publisher.complete_cause_counts(counts)
        self.assertEqual([(r['cause'], r['functions']) for r in rows],
                         [('pointer_provenance: invalid memory access', 20),
                          ('dependency not compiled', 11),
                          ('assembly: typed CPU/context storage binding required', 2),
                          ('codegen: unimplemented opcode', 0)])
        self.assertEqual(sum(r['functions'] for r in rows), sum(counts.values()))

    def test_empty_or_long_rankings_keep_all_observed_causes(self):
        empty = publisher.complete_cause_counts({})
        self.assertEqual(len(empty), 3)
        self.assertTrue(all(r['functions'] == 0 for r in empty))
        counts = {f'cause {index}': index + 1 for index in range(40)}
        rows = publisher.complete_cause_counts(counts)
        self.assertEqual(len(rows), len(counts) + 3)
        self.assertEqual({r['cause']: r['functions'] for r in rows if r['functions']}, counts)


class PhysicalObjectReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.temporary.name)
        source = cls.directory / 'root.c'
        source.write_text('static __attribute__((noinline)) int callee(volatile int *p) { return *p; }\n'
                          '__attribute__((section("syscall"))) int root(void) { int x = 0; return callee(&x); }\n')
        obj = cls.directory / 'root.o'
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c', str(source), '-o', str(obj)], check=True)
        cls.obj = obj.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        from cache import content, key
        from verdict_protocol import VerdictProtocols
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.raw = Path(self.temporary.name)
        (self.raw / 'load-objects').mkdir()
        self.object_path = self.raw / 'load-objects/7.o.gz'
        self.object_path.write_bytes(gzip.compress(self.obj))
        self.field_path = self.raw / 'field-authority.tsv.gz'
        self.field_path.write_bytes(gzip.compress(b'root\t1\t0\t4\ncallee\t2\t0\t4\n'))
        full = dict(guest_cpus=4, guest_memory_mb=4096)
        protocols = VerdictProtocols(self.raw, full)
        protocol = protocols.for_object(self.obj)
        self.inputs = dict(objects={'7': content(self.obj)}, image='image', btf='btf', loader='loader',
                           protocol=protocols.full, object_protocols={'7': protocol})
        self.save('verdict-cache-inputs.json.gz', self.inputs)
        receipt = key(dict(object=content(self.obj), image='image', btf='btf', loader='loader', protocol=protocol))
        self.rows = [dict(id=7, function='root', verdict_cache_key=receipt, verdict_cached=True)]

    def save(self, name, value):
        (self.raw / name).write_bytes(gzip.compress(json.dumps(value).encode()))

    def test_actual_elf_and_callee_authority_match_the_saved_receipt(self):
        checked = publisher.physical_object_readback(self.raw, self.rows)
        self.assertEqual(len(checked), 1)
        self.assertEqual(checked[0]['object_sha256'], self.inputs['objects']['7'])
        self.assertEqual(checked[0]['verdict_cache_key'], self.rows[0]['verdict_cache_key'])
        self.assertTrue(checked[0]['verdict_cached'])

    def test_changed_elf_cannot_keep_the_original_receipt(self):
        self.object_path.write_bytes(gzip.compress(self.obj + b'changed'))
        with self.assertRaisesRegex(ValueError, 'physical load object differs'):
            publisher.physical_object_readback(self.raw, self.rows)

    def test_changed_real_callee_authority_cannot_keep_the_original_protocol(self):
        self.field_path.write_bytes(gzip.compress(b'root\t1\t0\t4\ncallee\t2\t4\t4\n'))
        with self.assertRaisesRegex(ValueError, 'authority protocol differs'):
            publisher.physical_object_readback(self.raw, self.rows)

    def test_changed_named_receipt_is_not_a_physical_object_match(self):
        self.rows[0]['verdict_cache_key'] = 'other receipt'
        with self.assertRaisesRegex(ValueError, 'verdict key differs'):
            publisher.physical_object_readback(self.raw, self.rows)

    def test_retired_result_reuses_the_readback_saved_before_deletion(self):
        checked = publisher.physical_object_readback(self.raw, self.rows)
        self.save('physical-object-audit.json.gz', dict(objects=checked))
        publisher.shutil.rmtree(self.raw / 'load-objects')
        self.assertEqual(publisher.physical_object_readback(self.raw, self.rows), checked)
        self.inputs['image'] = 'other image'
        self.save('verdict-cache-inputs.json.gz', self.inputs)
        with self.assertRaisesRegex(ValueError, 'retained physical readback differs'):
            publisher.physical_object_readback(self.raw, self.rows)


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
        (self.build / 'controller.log').write_bytes(b'completed controller output')
        self.evidence = {'analysis.md': 'exact-analysis', 'counts.csv': 'exact-extract'}

    def test_queued_or_mismatching_publication_preserves_all_intermediates(self):
        with patch.object(publisher, 'published', return_value=False) as readback, \
             patch.object(publisher, 'queue_guest_refresh') as refresh:
            self.assertFalse(publisher.retire_intermediates(self.raw, self.evidence, self.build,
                                                           refresh_guest=True))
            refresh.assert_not_called()
        readback.assert_called_once_with(publisher.ROOT, self.evidence)
        self.assertTrue(all(path.exists() for path in self.generated))
        self.assertFalse((self.raw / 'intermediate-retirement.json.gz').exists())

    def test_wait_retains_build_until_exact_evidence_then_preserves_compressed_logs(self):
        def check_before_wait(seconds):
            self.assertEqual(seconds, 30)
            self.assertTrue(all(path.exists() for path in self.generated))
        with patch.object(publisher, 'published', side_effect=[False, True]), \
             patch.object(publisher.time, 'sleep', side_effect=check_before_wait):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence, self.build, wait=True))
        self.assertTrue(all(not path.exists() for path in self.generated))
        self.assertFalse(self.build.exists())
        self.assertEqual(gzip.decompress((self.raw / 'build-logs/controller.log.gz').read_bytes()),
                         b'completed controller output')
        self.assertEqual((self.raw / 'compiler-log.gz').read_bytes(), b'retained evidence')
        receipt = publisher.read(self.raw / 'intermediate-retirement.json.gz')
        self.assertEqual(receipt['pushed_evidence'], self.evidence)
        self.assertEqual(receipt['compiler_calls'], 0)
        self.assertEqual(receipt['kvm_calls'], 0)
        self.assertEqual(set(receipt['removed']),
                         {str(self.raw / name) for name in ('units', 'objects', 'load-objects')}
                         | {str(self.build)})
        with patch.object(publisher, 'published', return_value=True):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence, self.build))
        self.assertEqual(publisher.read(self.raw / 'intermediate-retirement.json.gz'), receipt)

    def test_enriched_report_retires_only_against_current_pushed_tables(self):
        report = self.base / 'report'
        report.mkdir()
        analysis = report / 'analysis.md'
        analysis.write_text('initial analysis')
        evidence = {'report/analysis.md': publisher.digest(analysis.read_bytes())}
        analysis.write_text('independently enriched analysis')
        extract = report / 'completion.csv'
        extract.write_text('metric,value\nchecked,1\n')
        pushed = {'report/analysis.md': publisher.digest(analysis.read_bytes())}
        def matching(_, current):
            return all(pushed.get(name) == digest for name, digest in current.items())
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'published', side_effect=matching):
            self.assertFalse(publisher.retire_intermediates(
                self.raw, evidence, self.build, analysis_dir=report))
            self.assertTrue(all(path.exists() for path in self.generated))
            pushed['report/completion.csv'] = publisher.digest(extract.read_bytes())
            self.assertTrue(publisher.retire_intermediates(
                self.raw, evidence, self.build, analysis_dir=Path('report')))
        receipt = publisher.read(self.raw / 'intermediate-retirement.json.gz')
        self.assertEqual(receipt['pushed_evidence'], pushed)
        self.assertTrue(all(not path.exists() for path in self.generated))

    def test_wait_rechecks_report_bytes_and_new_extracts_after_enrichment(self):
        report = self.base / 'report'
        report.mkdir()
        analysis = report / 'analysis.md'
        analysis.write_text('initial analysis')
        evidence = {'report/analysis.md': publisher.digest(analysis.read_bytes())}
        observed = []
        def published_after_wait(_, current):
            observed.append(current)
            return len(observed) == 2
        def enrich(_):
            self.assertTrue(all(path.exists() for path in self.generated))
            analysis.write_text('final reviewed analysis')
            (report / 'completion.csv').write_text('metric,value\nchecked,1\n')
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'published', side_effect=published_after_wait), \
             patch.object(publisher.time, 'sleep', side_effect=enrich):
            self.assertTrue(publisher.retire_intermediates(
                self.raw, evidence, self.build, wait=True, analysis_dir=report))
        self.assertEqual(observed[0], evidence)
        self.assertEqual(set(observed[1]), {'report/analysis.md', 'report/completion.csv'})
        self.assertNotEqual(observed[1]['report/analysis.md'], evidence['report/analysis.md'])

    def test_missing_original_extract_cannot_retire_after_report_refresh(self):
        report = self.base / 'report'
        report.mkdir()
        (report / 'analysis.md').write_text('analysis')
        evidence = {'report/analysis.md': 'old hash', 'report/counts.csv': 'missing extract'}
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'published', return_value=True) as readback:
            self.assertFalse(publisher.retire_intermediates(
                self.raw, evidence, self.build, analysis_dir=report))
        readback.assert_not_called()
        self.assertTrue(all(path.exists() for path in self.generated))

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

    def test_complete_build_retirement_preserves_linked_external_inputs(self):
        shared = self.base / 'shared-input'
        shared.mkdir()
        (shared / 'reader').write_bytes(b'queued inventory reader')
        (self.build / 'inventory-reader').symlink_to(shared, target_is_directory=True)
        with patch.object(publisher, 'published', return_value=True):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence, self.build))
        self.assertFalse(self.build.exists())
        self.assertEqual((shared / 'reader').read_bytes(), b'queued inventory reader')

    def test_published_result_queues_matching_boundary_after_retirement(self):
        identity = dict(kernel_build=str(self.base/'registered-image'),
                        native_set=str(self.base/'registered.def'),
                        input={'image.bzImage': 'actual image digest', 'vmlinux.btf': 'actual BTF digest'})
        (self.raw/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
        preparation = b'NATIVE_FUNCTION(native_callee, native_callee, 0)\n'
        (self.raw/'preparation-native.def.gz').write_bytes(gzip.compress(preparation))
        candidate = self.raw/'candidate-definition.json.gz'
        candidate.write_bytes(gzip.compress(b'{"entries":[]}'))
        with patch.object(publisher, 'ROOT', self.base), \
             patch.object(publisher, 'published', return_value=True):
            self.assertTrue(publisher.retire_intermediates(self.raw, self.evidence, self.build,
                                                         refresh_guest=True))
        request = json.loads((self.base/'.build/wk-whole-kernel/guest-refresh.json').read_text())
        self.assertEqual(request['native_support'], str(self.raw))
        self.assertEqual(request['native_boundary_data'], str(candidate))
        self.assertEqual(Path(request['native_preparation_set']).read_bytes(), preparation)
        self.assertEqual(request['native_set'], identity['native_set'])
        self.assertEqual(request['kernel_build'], identity['kernel_build'])
        self.assertEqual(request['image_sha256'], identity['input']['image.bzImage'])
        self.assertEqual(request['btf_sha256'], identity['input']['vmlinux.btf'])
        self.assertEqual(publisher.read(self.raw/'whole-image-refresh-request.json.gz'), request)
        self.assertTrue(all(not path.exists() for path in self.generated))
        self.assertTrue((self.raw/'intermediate-retirement.json.gz').exists())
        self.assertTrue(candidate.exists())
        self.assertTrue((self.raw/'per-function.jsonl.gz').exists())


if __name__ == '__main__':
    unittest.main()
