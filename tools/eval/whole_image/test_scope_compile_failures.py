import unittest

from scope_compile_failures import apply_compiler_pairs, failure_class, summarize


class CompileFailures(unittest.TestCase):
    def test_generated_helpers_do_not_inflate_original_classes(self):
        rows = [dict(function='original', compiled=False, compiler_stage='types'),
                dict(function='helper', compiled=False, compiler_stage='types'),
                dict(function='ready', compiled=True)]
        ranked, projection, compiled = summarize(rows, {'original', 'ready'},
            {'original': dict(typed=True, unresolved=True)}, {'original': True})
        self.assertEqual(ranked[0]['functions'], 1)
        self.assertEqual(ranked[0]['source_E_candidates'], 1)
        self.assertEqual(ranked[0]['source_written_type_functions'], 1)
        self.assertEqual(ranked[0]['source_unresolved_writer_functions'], 1)
        self.assertEqual(compiled, {'ready'})
        self.assertEqual(sum(row['functions'] for row in projection), 2)

    def test_telemetry_does_not_split_a_cause_by_function(self):
        rows = [dict(function=name, compiled=False, compiler_stage='codegen',
                     compiler_cause='codegen: only small returns supported\n\nbpf_natural_spills '+name+' slots=#')
                for name in ['a', 'b']]
        ranked, _, _ = summarize(rows, {'a', 'b'}, {}, {})
        self.assertEqual(len(ranked), 1)
        self.assertEqual(ranked[0]['functions'], 2)
        self.assertEqual(failure_class(rows[0]), 'codegen: only small returns supported')

    def test_failed_pair_exposes_new_cause_without_compiler_gain(self):
        rows = [dict(function='changed', compiled=False, compiler_stage='types',
                     compiler_cause='types: unresolved indirect call target',
                     input_ir_hash='old-input', instructions=7),
                dict(function='unchanged', compiled=True),
                dict(function='helper', compiled=False, compiler_stage='types')]
        pairs = [dict(id='18', function='changed', before_compiled='False',
                      C_compiled='False', C_stage='assembly-requirements')]
        selected = []
        def load(pair):
            selected.append(pair['id'])
            return dict(compiled=False, stage='assembly-requirements',
                diagnostic='error: unlowered x86 assembly: segmented opcode=MOV64rm; '
                           'typed CPU/context storage binding required in changed\n')
        after = apply_compiler_pairs(rows, pairs, 'C', load)
        ranked, _, compiled = summarize(after, {'changed', 'unchanged'}, {}, {})
        self.assertEqual(ranked[0]['failure_class'],
                         'assembly: typed CPU/context storage binding required')
        self.assertEqual(ranked[0]['functions'], 1)
        self.assertEqual(compiled, {'unchanged'})
        self.assertEqual(selected, ['18'])
        self.assertEqual(after[1:], rows[1:])
        self.assertNotIn('input_ir_hash', after[0])
        self.assertNotIn('instructions', after[0])
        self.assertEqual(rows[0]['compiler_stage'], 'types')

    def test_successful_pair_discards_old_failure_without_loading_diagnostic(self):
        rows = [dict(function='f', compiled=False, compiler_stage='types',
                     compiler_cause='old failure', compiler_message='old message')]
        pairs = [dict(function='f', before_compiled='False', C_compiled='True',
                      C_stage='compiled')]
        def unexpected(pair):
            self.fail('compiled outcome does not need a failure diagnostic')
        after = apply_compiler_pairs(rows, pairs, 'C', unexpected)
        self.assertTrue(after[0]['compiled'])
        self.assertNotIn('compiler_cause', after[0])
        self.assertEqual(after[0]['compiler_message'], '')

    def test_pairs_must_match_the_baseline_and_saved_outcome(self):
        rows = [dict(function='f', compiled=True)]
        pair = dict(function='f', before_compiled='False', A_compiled='False',
                    A_stage='codegen')
        with self.assertRaisesRegex(ValueError, 'before outcome differs'):
            apply_compiler_pairs(rows, [pair], 'A', lambda pair: {})
        pair['before_compiled'] = 'True'
        with self.assertRaisesRegex(ValueError, 'saved compiler outcome differs'):
            apply_compiler_pairs(rows, [pair], 'A', lambda pair:
                                 dict(compiled=False, stage='types'))
        pair['function'] = 'outside'
        with self.assertRaisesRegex(ValueError, 'unknown or duplicate'):
            apply_compiler_pairs(rows, [pair], 'A', lambda pair: {})

    def test_empty_cached_diagnostic_reuses_only_the_same_input_cause(self):
        rows = [dict(function='f', compiled=False, compiler_stage='types',
                     compiler_cause='types: original cause',
                     compiler_message='original diagnostic', input_ir_hash='input')]
        pairs = [dict(function='f', before_compiled='False', B_compiled='False',
                      B_stage='types')]
        def outcome(digest):
            return dict(compiled=False, stage='types', diagnostic='',
                        reused_from='saved-pair', input_SHA256=digest)
        same = apply_compiler_pairs(rows, pairs, 'B', lambda pair: outcome('input'))
        self.assertEqual(same[0]['compiler_cause'], 'types: original cause')
        self.assertEqual(same[0]['compiler_message'], 'original diagnostic')
        changed = apply_compiler_pairs(rows, pairs, 'B', lambda pair: outcome('changed'))
        self.assertNotEqual(changed[0].get('compiler_cause'), 'types: original cause')
        self.assertEqual(changed[0]['compiler_message'], '')


if __name__ == '__main__':
    unittest.main()
