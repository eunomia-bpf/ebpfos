import unittest

from scope_compile_failures import failure_class, summarize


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


if __name__ == '__main__':
    unittest.main()
