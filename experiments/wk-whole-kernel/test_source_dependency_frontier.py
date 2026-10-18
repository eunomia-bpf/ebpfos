import unittest

from source_dependency_frontier import project


class SourceDependencies(unittest.TestCase):
    def test_transitive_callers_deduplicate_cycles_without_changing_verdicts(self):
        rows = [dict(id=str(i), function=name, internal_callees=edges,
                     indirect_calls=str(indirect), donor_calls='0', asm_sites='0')
                for i, (name, edges, indirect) in enumerate([
                    ('root', '1,2', 0), ('left', '2', 0),
                    ('failed', '1', 1), ('leaf', '', 0)])]
        verdicts = {r['function']: dict(after_compiled=str(int(r['function'] != 'failed')),
                    after_own='admitted', after_cause='compile stop') for r in rows}
        before = repr(verdicts)
        _, ranking, roots = project(rows, verdicts, {'root'}, {'root'}, {'left'})
        self.assertEqual(repr(verdicts), before)
        self.assertEqual(len(ranking), 1)
        self.assertEqual(ranking[0]['callee'], 'failed')
        self.assertEqual(ranking[0]['compiled_roots'], 2)
        self.assertEqual(ranking[0]['direct_compiled_callers'], 2)
        self.assertEqual(ranking[0]['original_roots'], 2)
        self.assertEqual(ranking[0]['linked_roots'], 1)
        self.assertEqual(ranking[0]['busybox_compiled_roots'], 1)
        self.assertEqual(ranking[0]['scheduler_compiled_roots'], 1)
        by_name = {r['function']: r for r in roots}
        self.assertEqual(by_name['failed']['source_internal_callees_uncompiled'], 0)
        self.assertEqual(by_name['root']['source_internal_callees_uncompiled'], 1)
        self.assertEqual(by_name['root']['reaches_source_indirect_call'], 1)
        self.assertEqual(by_name['leaf']['reaches_source_indirect_call'], 0)

    def test_population_mismatch_and_unknown_internal_identity_refuse(self):
        row = dict(id='0', function='root', internal_callees='', indirect_calls='0',
                   donor_calls='0', asm_sites='0')
        with self.assertRaisesRegex(ValueError, 'populations differ'):
            project([row], {}, set(), set(), set())
        row['internal_callees'] = '1'
        with self.assertRaises(KeyError):
            project([row], {}, set(), set(), set())


if __name__ == '__main__':
    unittest.main()
