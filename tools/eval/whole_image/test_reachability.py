import unittest
import copy

from reachability import Reachability
from run import reachable
from report import dependency_rank


class SourceReachability(unittest.TestCase):
    def compare(self, graph):
        reach = Reachability(graph)
        for root in [*graph, 'unavailable']:
            with self.subTest(root=root):
                self.assertEqual(reach(root), reachable(root, graph))
        return reach

    def test_recursive_components_preserve_external_and_indirect_edges(self):
        graph = {name: dict(callees=edges, indirect=indirect)
                 for name, edges, indirect in [
                     ('entry', 'left,leaf', '0'),
                     ('left', 'right,external', '0'),
                     ('right', 'left,next', '1'),
                     ('next', 'last', '0'),
                     ('last', 'next,leaf,other_external', '0'),
                     ('leaf', '', '0'),
                     ('self', 'self', '0')]}
        reach = self.compare(graph)
        self.assertIs(reach('left'), reach('right'))
        self.assertIs(reach('next'), reach('last'))
        self.assertEqual(sorted(reach.recursive_components), [2, 2])

    def test_deep_graph_does_not_depend_on_python_recursion_limit(self):
        graph = {str(n): dict(callees=str(n+1) if n < 2500 else '2499,absent',
                             indirect=str(int(n == 2500)))
                 for n in range(2501)}
        reach = Reachability(graph)
        for root in ('0', '2498', '2499', '2500', 'absent'):
            self.assertEqual(reach(root), reachable(root, graph))

    def test_resumed_report_preserves_recorded_overlapping_blockers(self):
        graph = {name: dict(callees=edges, indirect='0') for name, edges in [
            ('entry', 'left'), ('left', 'right'),
            ('right', 'left,failed,external'), ('failed', '')]}
        rows = [dict(function=name, compiled=name != 'failed', admitted=False,
                     own_body_verdict='not_checked', verifier_class='unresolved_symbol')
                for name in graph]
        recorded = copy.deepcopy(rows)
        for row in recorded:
            members, external, _ = reachable(row['function'], graph)
            row['blocking_callees'] = sorted(members & {'failed'}) + sorted(external)
        expected = dependency_rank(recorded, graph, root_names={'entry', 'left'})
        actual = dependency_rank(rows, graph, root_names={'entry', 'left'})
        self.assertEqual(actual, expected)
        self.assertEqual([(r['callee'], r['functions']) for r in actual],
                         [('external', 2), ('failed', 2)])
        self.assertEqual([r for r in rows if r['function'] in {'entry', 'left'}],
                         [r for r in recorded if r['function'] in {'entry', 'left'}])


if __name__ == '__main__':
    unittest.main()
