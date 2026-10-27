"""Compiler orchestration controls; these do not claim kernel admission."""
import gzip
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from tools.componentizer.scope.prepare import prepare_c, stage_native_module, validate_options, mark_native_interfaces, direct_stages, context_records


class SourcePreparation(unittest.TestCase):
    def test_no_change_cannot_reuse_previous_native_interfaces(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            out = Path(directory)
            source = out/'source.bc'
            source.write_bytes(b'original')
            for name in ('C-source.bc', 'C-native.bc', 'C-native.bc.def', 'C.json'):
                (out/name).write_bytes(b'stale')
            def command(label, argv):
                self.assertEqual(argv[1:3], [source, Path('source.btf')])
                self.assertFalse((out/'C-native.bc').exists())
                Path(argv[5]).write_text(json.dumps(dict(changed_calls=0)))
            result = prepare_c(source, Path('source.btf'), Path('image.btf'),
                               Path('scope-open-fields'), out, command)
            self.assertEqual(result['source'], source)
            self.assertIsNone(result['native'])
            self.assertIsNone(result['registrations'])
            self.assertEqual(source.read_bytes(), b'original')

    def test_compiler_failure_is_not_a_successful_no_change(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            def command(label, argv):
                raise RuntimeError('compiler failed')
            with self.assertRaisesRegex(RuntimeError, 'compiler failed'):
                prepare_c('source.bc', 'source.btf', 'image.btf', 'tool', directory, command)

    def test_module_load_precedes_verification_and_failure_stops_guest(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            root = Path(directory)
            fs = root/'fs'
            fs.mkdir()
            self.assertEqual(stage_native_module(root, fs), '')
            (root/'scope-native.ko.gz').write_bytes(gzip.compress(b'actual module'))
            script = stage_native_module(root, fs)
            self.assertEqual((fs/'scope-native.ko').read_bytes(), b'actual module')
            self.assertIn('insmod /scope-native.ko', script)
            self.assertIn('WK_SCOPE_NATIVE_MODULE_FAILED', script)
            self.assertIn('exit 1', script)

    def test_only_actual_generated_imports_leave_compiled_call_graph(self):
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            path = Path(directory)/'functions.tsv'
            path.write_text('function\tcallees\tnative_callees\n'
                            'caller\tgenerated,ordinary,similar_name\texisting\n'
                            'other\tordinary\t\n')
            mark_native_interfaces(path, {'generated'})
            import csv
            with path.open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(rows[0]['native_callees'], 'existing,generated')
            self.assertEqual(rows[0]['callees'], 'generated,ordinary,similar_name')
            self.assertEqual(rows[1]['native_callees'], '')

    def test_saved_recipes_cannot_reenable_retired_checks(self):
        result = direct_stages([
            ('check-scope', ['null-checks'], 'ebpfos-check-scope<old>,verify'),
            ('types', ['types', 'null-checks'], 'types,ebpfos-checked-null-uses,verify'),
            ('loops', ['loop-counts'], 'ebpfos-checked-loop-backedges,verify')])
        self.assertEqual(result[0][2], 'ebpfos-check-scope<>,verify')
        self.assertEqual(sum(s[0] == 'check-scope' for s in result), 1)
        self.assertEqual(result[1][2], 'types,verify')
        self.assertEqual(result[2][2], 'verify')

    def test_context_records_keep_missing_metadata_and_verdicts_explicit(self):
        rows = {1: dict(function='one', compiled=True, admitted=True),
                2: dict(function='two', compiled=True, admitted=False)}
        def record(index, name, options, context):
            return dict(id=index, function=name, D_candidate=context,
                        D_context_sources=['bpf_get_current_task_btf'] if context else [],
                        preparation_scope_record=dict(verifier_scope_options=options,
                            scope_record_status='absent' if options is None else 'recorded'))
        context_records([record(1, 'one', None, True), record(2, 'two', ['C'], True)], rows)
        self.assertIsNone(rows[1]['scope_preparation_options'])
        self.assertEqual(rows[1]['verifier_tier'], 'D')
        self.assertEqual(rows[2]['verifier_tier'], 'C+D')
        self.assertFalse(rows[1]['verifier_tier_complete'])
        self.assertTrue(rows[1]['admitted'])
        self.assertFalse(rows[2]['admitted'])
        with self.assertRaisesRegex(ValueError, 'omitted compiled functions'):
            context_records([record(1, 'one', None, True)], rows)
        with self.assertRaisesRegex(ValueError, 'does not match'):
            context_records([record(1, 'wrong', None, True)], rows)

    def test_complete_scope_needs_a_positive_body_observation(self):
        row = dict(function='scalar', compiled=True, admitted=False)
        preparation = dict(scope_record_status='absent', verifier_scope_options=None,
                           scope_body_without_narrowing=True)
        record = dict(id=1, function='scalar', D_candidate=False, D_context_sources=[],
                      preparation_scope_record=preparation)
        context_records([record], {1: row})
        self.assertIsNone(row['scope_preparation_options'])
        self.assertEqual(row['verifier_scope_options'], [])
        self.assertEqual(row['verifier_tier'], 'no_scope_options')
        self.assertTrue(row['verifier_tier_complete'])
        self.assertFalse(row['admitted'])
        stale = dict(row)
        weakened = dict(record, preparation_scope_record=dict(preparation,
                       scope_body_without_narrowing=False))
        context_records([weakened], {1: stale})
        self.assertIsNone(stale['verifier_scope_options'])
        self.assertFalse(stale['verifier_tier_complete'])
        for change in ('invalid', 'context', 'known_option'):
            candidate = dict(record, preparation_scope_record=dict(preparation))
            if change == 'invalid':
                candidate['preparation_scope_record']['scope_record_status'] = 'invalid'
            elif change == 'context':
                candidate.update(D_candidate=True, D_context_sources=['bpf_this_cpu_ptr'])
            else:
                candidate['preparation_scope_record'].update(scope_record_status='recorded',
                                                            verifier_scope_options=['C'])
            result = dict(function='scalar', compiled=True, admitted=False)
            context_records([candidate], {1: result})
            self.assertFalse(result['verifier_tier_complete'])

    def test_closed_scalar_observation_completes_only_its_known_scope(self):
        preparation = dict(scope_record_status='absent', verifier_scope_options=None,
                           scope_body_without_narrowing=False,
                           scope_closed_scalar_candidate=True, scope_closed_scalar_stop='')
        record = dict(id=1, function='caller', D_candidate=False, D_context_sources=[],
                      preparation_scope_record=preparation)
        row = dict(function='caller', compiled=True, admitted=True)
        context_records([record], {1: row})
        self.assertEqual(row['verifier_scope_options'], [])
        self.assertEqual(row['scope_derived_basis'], 'closed_scalar_body')
        self.assertIsNone(row['scope_preparation_options'])
        self.assertTrue(row['verifier_tier_complete'])
        for change in ('unsupported_callee', 'invalid', 'known_option', 'context'):
            updated = dict(record, preparation_scope_record=dict(preparation))
            if change == 'unsupported_callee':
                updated['preparation_scope_record'].update(scope_closed_scalar_candidate=False,
                    scope_closed_scalar_stop='unsupported_defined_callee')
            elif change == 'invalid':
                updated['preparation_scope_record']['scope_record_status'] = 'invalid'
            elif change == 'known_option':
                updated['preparation_scope_record'].update(scope_record_status='recorded',
                    verifier_scope_options=['C'])
            else:
                updated.update(D_candidate=True, D_context_sources=['bpf_this_cpu_ptr'])
            stale = dict(row)
            context_records([updated], {1: stale})
            self.assertFalse(stale['verifier_tier_complete'])
            self.assertIsNone(stale['verifier_scope_options'])
            self.assertIsNone(stale['scope_derived_basis'])
            self.assertTrue(stale['admitted'])

    def test_observed_argument_contracts_add_only_partial_options(self):
        preparation = dict(scope_record_status='recorded', verifier_scope_options=['C'],
            scope_argument_contracts=dict(status='observed', options=['A', 'B'],
                arguments=[dict(argument=0, option='A')]))
        record = dict(id=1, function='caller', D_candidate=True,
            D_context_sources=['bpf_this_cpu_ptr'], preparation_scope_record=preparation)
        row = dict(function='caller', compiled=True, admitted=False)
        context_records([record], {1: row})
        self.assertEqual(row['verifier_tier'], 'A+B+C+D')
        self.assertEqual(row['scope_preparation_options'], ['C'])
        self.assertEqual(row['scope_argument_options'], ['A', 'B'])
        self.assertFalse(row['verifier_tier_complete'])
        self.assertIsNone(row['verifier_scope_options'])
        self.assertFalse(row['admitted'])
        for observed in (None, dict(status='observed', options=[], arguments=[]),
                         dict(status='physical_signature_mismatch', options=None, arguments=[])):
            updated = dict(preparation)
            if observed is None:
                del updated['scope_argument_contracts']
            else:
                updated['scope_argument_contracts'] = observed
            context_records([dict(record, preparation_scope_record=updated)], {1: row})
            self.assertEqual(row['verifier_tier'], 'C+D')
            self.assertEqual(row['scope_argument_options'], None if observed is None else observed['options'])
            self.assertFalse(row['verifier_tier_complete'])

    def test_observed_nonempty_contract_clears_stale_empty_tier(self):
        row = dict(function='caller', compiled=True, admitted=True,
                   verifier_scope_options=[], verifier_tier_complete=True)
        preparation = dict(scope_record_status='absent', verifier_scope_options=None,
            scope_body_without_narrowing=True,
            scope_argument_contracts=dict(status='observed', options=['A'], arguments=[]))
        record = dict(id=1, function='caller', D_candidate=False, D_context_sources=[],
                      preparation_scope_record=preparation)
        context_records([record], {1: row})
        self.assertEqual(row['verifier_tier'], 'A')
        self.assertIsNone(row['scope_preparation_options'])
        self.assertIsNone(row['verifier_scope_options'])
        self.assertIsNone(row['scope_derived_basis'])
        self.assertFalse(row['verifier_tier_complete'])
        self.assertTrue(row['admitted'])

    def test_native_imports_require_a_registered_image_and_module(self):
        for option in ('A', 'B', 'D'):
            validate_options(SimpleNamespace(verifier_scope=[option], scope_native_module=None))
        with tempfile.TemporaryDirectory(dir='/var/tmp') as directory:
            module = Path(directory)/'module.ko'
            module.write_bytes(b'module')
            args = SimpleNamespace(verifier_scope=['C'], scope_native_module=module,
                                   kernel_build=Path(directory), prepared_snapshot=Path('saved'))
            validate_options(args)
            args.compiler_snapshot = Path('historical')
            with self.assertRaisesRegex(ValueError, 'native scalar return ABI'):
                validate_options(args)
            args.compiler_snapshot = None
            args.kernel_build = None
            with self.assertRaisesRegex(ValueError, 'kernel-build'):
                validate_options(args)
            args.kernel_build = Path(directory)
            args.scope_native_module = None
            with self.assertRaisesRegex(ValueError, 'scope-native-module'):
                validate_options(args)


if __name__ == '__main__':
    unittest.main()
