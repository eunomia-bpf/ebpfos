import unittest

from native_dependencies import native_rows, available_compiled_members
from reachability import Reachability
from report import complete_functions, dependency_rank, cause
from run import reachable


class NativeDependencies(unittest.TestCase):
    def test_open_graph_links_available_bodies_without_claiming_closure(self):
        graph = {
            'root': dict(id='1', callees='callee,failed,native,external', native_callees='native', indirect='0'),
            'callee': dict(id='2', callees='root', indirect='0'),
            'failed': dict(id='3', callees='unrelated', indirect='0'),
            'unrelated': dict(id='4', callees='', indirect='0'),
            'native': dict(id='5', callees='', native_entry='original', indirect='0')}
        rows = {int(r['id']): dict(function=n, compiled=n!='failed', admitted=True,
                                  native_entry=r.get('native_entry', '')) for n,r in graph.items()}
        self.assertEqual(available_compiled_members('root',graph,rows), {'root','callee'})
        self.assertEqual(available_compiled_members('failed',graph,rows), set())
        self.assertEqual(available_compiled_members('external',graph,rows), set())
        self.assertNotIn('root', complete_functions(list(rows.values()),graph))
        # Source exception edges can disappear from the lowered body. Do not
        # make an unrelated compiled handler another verification dependency.
        rows[3]['compiled'] = True
        actual = {'root': {'callee'}, 'callee': set()}
        self.assertEqual(available_compiled_members('root',graph,rows,actual.__getitem__), {'root','callee'})

    def test_only_the_lowered_call_edge_is_satisfied(self):
        graph = {
            'lowered': dict(callees='native', native_callees='native', indirect='0'),
            'ordinary': dict(callees='native', indirect='0'),
            'native': dict(callees='unavailable', indirect='0', native_entry='native')}
        rows = [dict(function=n, compiled=n!='native', admitted=n!='native') for n in graph]
        self.assertEqual(complete_functions(rows, graph), {'lowered'})
        reach = Reachability(graph)
        self.assertEqual(reach('lowered'), (frozenset({'lowered'}), frozenset(), False))
        self.assertIn('native', reach('ordinary')[0])
        for name in graph:
            self.assertEqual(reach(name), reachable(name, graph))
        self.assertFalse(next(r for r in rows if r['function']=='native')['admitted'])

    def test_rejected_caller_indirect_and_ordinary_callee_still_block(self):
        graph = {'good': dict(callees='native', native_callees='native', indirect='0'),
                 'bad': dict(callees='native', native_callees='native', indirect='0'),
                 'indirect': dict(callees='native', native_callees='native', indirect='1'),
                 'parent': dict(callees='bad', indirect='0')}
        rows = [dict(function=n, admitted=n!='bad') for n in graph]
        self.assertEqual(complete_functions(rows, graph), {'good'})

    def test_recursive_component_with_native_boundary(self):
        graph = {'a': dict(callees='b,native', native_callees='native', indirect='0'),
                 'b': dict(callees='a', indirect='0')}
        rows = [dict(function=n, admitted=True) for n in graph]
        self.assertEqual(complete_functions(rows, graph), {'a','b'})
        reach = Reachability(graph)
        self.assertIs(reach('a'), reach('b'))
        rows[1]['admitted'] = False
        self.assertEqual(complete_functions(rows, graph), set())

    def test_saved_uncompiled_native_blocker_does_not_survive_real_lowering(self):
        graph = {'caller': dict(callees='native,missing', native_callees='native', indirect='0')}
        row = dict(function='caller', compiled=True, admitted=False,
                   blocking_callees=['native','missing'], own_body_verdict='not_checked',
                   verifier_class='unresolved_symbol')
        ranked = dependency_rank([row], graph)
        self.assertEqual([r['callee'] for r in ranked], ['missing'])
        self.assertFalse(row['admitted'])

    def test_native_source_rows_never_claim_compilation_or_admission(self):
        inventory = [dict(id='7', function='source_alias', native_entry='actual_native'),
                     dict(id='8', function='ebpf', native_entry='')]
        rows = native_rows(inventory)
        self.assertEqual(set(rows), {7})
        row = rows[7]
        self.assertFalse(row['compiled'])
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'native')
        self.assertEqual(cause(row), 'native_entry: original native body; kfunc call boundary')

    def test_named_admission_keeps_uncompiled_closure_blockers_ranked(self):
        graph = {
            'admitted': dict(callees='missing,native', native_callees='native', indirect='0'),
            'unchecked': dict(callees='missing', indirect='0'),
            'closed': dict(callees='native', native_callees='native', indirect='0'),
            'missing': dict(callees='', indirect='0'),
            'native': dict(callees='missing', native_entry='native', indirect='0')}
        rows = [dict(function=name, compiled=name not in {'missing','native'},
                     admitted=name in {'admitted','closed'},
                     own_body_verdict='admitted' if name in {'admitted','closed'} else 'not_checked')
                for name in graph]
        ranked = dependency_rank(rows, graph)
        self.assertEqual([(r['callee'],r['functions'],r['examples']) for r in ranked],
                         [('missing',2,['admitted','unchecked'])])
        admitted = rows[0]
        self.assertTrue(admitted['admitted'])
        self.assertEqual(admitted['own_body_verdict'],'admitted')
        self.assertNotIn('dependency_status',admitted)
        self.assertEqual(admitted['blocking_dependencies'],['missing'])
        self.assertEqual(complete_functions(rows,graph),{'closed'})


if __name__ == '__main__':
    unittest.main()
